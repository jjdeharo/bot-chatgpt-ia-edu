# SPDX-License-Identifier: AGPL-3.0-or-later
"""Sube a la web de la Biblioteca digital lo que deja preparado biblioteca_web.py (ADR 0068).

Corre en su propio contenedor (biblioteca-web, nas/Dockerfile.biblioteca), que trae git, node y Pillow, y
trabaja en clones de la web del grupo y de los almacenes de PDF (/trabajo). En cada vuelta, lo pendiente que
lleva más de ESPERA horas publicado en el grupo (las que tiene quien lo aporta para quitarlo):
  1. si se puede guardar, el PDF va al almacén abierto (biblioteca-pdf, -2…) y a su catalogo.json;
  2. su entrada va a biblioteca/fuente/documentos.json y herramientas/construir.py rehace la web;
  3. commit y push del almacén y después de la web, con el token del grupo (solo contenido);
  4. la copia de Hugging Face recibe el PDF.
Avisa a Juanjo por Telegram, una vez, si algo falla, si el almacén se acerca al tope o si el token caduca pronto.

Uso: biblioteca_publicar.py [--una-vez] [--sin-subir]
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from datetime import UTC, datetime, timedelta
from pathlib import Path

PROYECTO = Path(os.environ.get("PROYECTO", "/proyecto"))
CARPETA = PROYECTO / "datos/chatgpt/biblioteca-web"
PENDIENTES, HECHOS = CARPETA / "pendientes", CARPETA / "hechos"
TRABAJO = Path(os.environ.get("TRABAJO", "/trabajo"))
WEB = TRABAJO / "ChatGPT-IA-edu.github.io"
ORG = "ChatGPT-IA-edu"
TOKEN = Path(os.environ.get("GITHUB_TOKEN_FILE", "/credenciales/github-biblioteca.txt"))
HF_TOKEN = Path(os.environ.get("HF_TOKEN_FILE", "/credenciales/hf-biblioteca.txt"))
HF_REPO = "ChatGPT-IA-edu/biblioteca"
BOT_CRED = Path(os.environ.get("BOT_CRED", "/credenciales/bot-chatgpt-ia-edu.json"))
JUANJO = os.environ.get("JUANJO", "")
ESPERA = timedelta(hours=48)
TOPE_MB, AVISO_MB = 800, 720          # GitHub Pages no publica sitios de más de 1 GB (ADR 2 de la biblioteca)
VUELTA = 900                          # segundos entre vueltas
AVISOS = CARPETA / "avisos.json"      # qué se ha avisado ya, para no repetirlo
AUTOR = ("Bot de IA Educativa", "biblioteca@chatgpt-ia-edu.github.io")


def registrar(texto: str) -> None:
    print(f"{datetime.now():%F %T} {texto}", flush=True)


def avisar(clave: str, texto: str) -> None:
    """Un aviso por clave y día por Telegram, del Bot de IA Educativa a Juanjo."""
    hoy = datetime.now().strftime("%F")
    try:
        hechos = json.loads(AVISOS.read_text())
    except (OSError, ValueError):
        hechos = {}
    if hechos.get(clave) == hoy or not JUANJO:
        return
    try:
        token = json.loads(BOT_CRED.read_text())["token"]
        datos = urllib.parse.urlencode({"chat_id": JUANJO, "text": f"📚 Biblioteca digital (web): {texto}"}).encode()
        urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", datos, timeout=30)
        hechos[clave] = hoy
        AVISOS.write_text(json.dumps(hechos))
    except (OSError, ValueError, KeyError) as e:
        registrar(f"no se ha podido avisar a Juanjo: {e}")


def git(*args: str, cwd: Path) -> str:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=False)
    if r.returncode:
        raise RuntimeError(f"git {' '.join(args[:2])}: {r.stderr.strip()[-400:]}")
    return r.stdout


def preparar_git() -> None:
    """El token se lee del archivo en cada uso: nunca va en las direcciones ni en la configuración."""
    ayudante = f"!f() {{ echo username=x-access-token; echo password=$(cat {TOKEN}); }}; f"
    for clave, valor in (("credential.helper", ayudante), ("user.name", AUTOR[0]), ("user.email", AUTOR[1])):
        subprocess.run(["git", "config", "--global", clave, valor], check=True)


def clon(nombre: str) -> Path:
    destino = TRABAJO / nombre
    if not (destino / ".git").exists():
        git("clone", "--quiet", f"https://github.com/{ORG}/{nombre}.git", str(destino), cwd=TRABAJO)
    else:
        git("pull", "--quiet", "--ff-only", cwd=destino)
    return destino


def almacenes() -> list[str]:
    """Los almacenes que nombra la web, por orden: el último es el abierto."""
    docs = json.loads((WEB / "biblioteca/fuente/documentos.json").read_text())
    nombres = sorted({d["almacen"] for d in docs if d.get("almacen")}, key=lambda n: (len(n), n))
    return nombres or ["biblioteca-pdf"]


def peso_mb(carpeta: Path) -> float:
    return sum(f.stat().st_size for f in carpeta.glob("*.pdf")) / 1048576


def caducidad_token() -> None:
    """GitHub dice en cada respuesta cuándo caduca el token: se avisa con un mes de margen."""
    try:
        pedido = urllib.request.Request(f"https://api.github.com/repos/{ORG}/biblioteca-pdf",
                                        headers={"Authorization": f"Bearer {TOKEN.read_text().strip()}"})
        with urllib.request.urlopen(pedido, timeout=30) as r:
            fecha = r.headers.get("github-authentication-token-expiration", "")
    except OSError as e:
        avisar("token", f"el token de GitHub no funciona ({e}). Hay que crear otro (ADR 0068 del bot).")
        return
    if fecha:
        caduca = datetime.strptime(fecha[:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=UTC)
        if caduca - datetime.now(UTC) < timedelta(days=30):
            avisar("token", f"el token de GitHub caduca el {caduca:%d-%m-%Y}. Hay que crear otro (ADR 0068 del bot).")


def subir_hf(pdfs: list[Path], catalogo: Path) -> None:
    if not HF_TOKEN.exists():
        return
    try:
        from huggingface_hub import CommitOperationAdd, HfApi
        ops = [CommitOperationAdd(f"pdf/{p.name}", str(p)) for p in pdfs]
        ops.append(CommitOperationAdd("catalogo.json", str(catalogo)))
        HfApi(token=HF_TOKEN.read_text().strip()).create_commit(
            HF_REPO, repo_type="dataset", operations=ops, commit_message=f"{len(pdfs)} documento(s) nuevo(s)")
    except Exception as e:  # noqa: BLE001 — la copia de Hugging Face no para la web
        registrar(f"Hugging Face: {e}")
        avisar("hf", f"no se ha podido poner al día la copia de Hugging Face ({type(e).__name__}).")


def vuelta(subir: bool) -> None:
    ahora = datetime.now(UTC)
    listos = []
    for f in sorted(PENDIENTES.glob("*.json")):
        d = json.loads(f.read_text())
        if ahora - datetime.fromisoformat(d["publicado"]) >= ESPERA:
            listos.append(d)
    if not listos:
        return
    clon("ChatGPT-IA-edu.github.io")
    fuente = WEB / "biblioteca/fuente/documentos.json"
    docs = json.loads(fuente.read_text())
    ya = {d["id"] for d in docs}
    nombre = almacenes()[-1]
    almacen = clon(nombre)
    catalogo = json.loads((almacen / "catalogo.json").read_text())
    nuevos_pdf, titulos = [], []
    for d in listos:
        tiene_pdf = d.pop("pdf", False)
        d.pop("publicado", None)
        pdf = PENDIENTES / f"{d['id']}.pdf"
        if d["id"] in ya:   # ya lo subió alguien a mano: no se toca
            for ext in ("json", "pdf"):
                if (PENDIENTES / f"{d['id']}.{ext}").exists():
                    shutil.move(PENDIENTES / f"{d['id']}.{ext}", HECHOS / f"{d['id']}.{ext}")
            continue
        if d["veredicto"] == "guardar" and tiene_pdf and pdf.exists():
            mb = peso_mb(almacen) + pdf.stat().st_size / 1048576
            if mb > TOPE_MB:
                avisar("tope", f"el almacén {nombre} está lleno ({mb:.0f} MB). Hay que abrir el siguiente "
                       f"(AGENTS.md del almacén); mientras, lo nuevo espera.")
                return
            if mb > AVISO_MB:
                avisar("casi", f"el almacén {nombre} va por {mb:.0f} MB de {TOPE_MB}: pronto habrá que abrir el siguiente.")
            shutil.copy(pdf, almacen / f"{d['id']}.pdf")
            catalogo = [c for c in catalogo if c["id"] != d["id"]]   # por si una vuelta anterior se quedó a medias
            catalogo.append({"id": d["id"], "titulo": d["titulo"], "autor": d["autor"], "anyo": d.get("anyo"),
                             "tema": d["tema"], "procedencia": d.get("procedencia", []), "licencia": d["licencia"],
                             "fuente": d.get("url_oficial"), "telegram": f"https://t.me/ChatGPTedu/21753/{d['id']}",
                             "archivo": f"{d['id']}.pdf"})
            d["almacen"] = nombre
            nuevos_pdf.append(almacen / f"{d['id']}.pdf")
        elif d["veredicto"] == "guardar":   # la licencia deja, pero no hay PDF: se enlaza y la ficha lo explica
            d["veredicto"], d["no_descargable"] = "solo_enlace", True
        docs.append(d)
        titulos.append(f"{d['corto']} ({d['id']})")
    if not titulos:
        return
    docs.sort(key=lambda x: -x["id"])
    fuente.write_text(json.dumps(docs, ensure_ascii=False, indent=1))
    if nuevos_pdf:
        (almacen / "catalogo.json").write_text(json.dumps(catalogo, ensure_ascii=False, indent=1))
    herramientas = WEB / "biblioteca/herramientas"
    if not (herramientas / "node_modules").exists():
        subprocess.run(["npm", "ci", "--silent"], cwd=herramientas, check=True)
    r = subprocess.run([sys.executable, str(herramientas / "construir.py"), "--pdfs", str(PENDIENTES)],
                       capture_output=True, text=True, check=False)
    registrar(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "construir.py sin salida")
    if r.returncode:
        raise RuntimeError(f"construir.py: {r.stderr.strip()[-400:]}")
    mensaje = "Biblioteca: " + "; ".join(titulos) + " (ficha hecha por el bot con Claude Haiku)"
    for repo in ([almacen] if nuevos_pdf else []) + [WEB]:
        git("add", "-A", cwd=repo)
        if git("status", "--porcelain", cwd=repo).strip():   # el almacén ya puede estar subido de una vuelta a medias
            git("commit", "--quiet", "-m", mensaje, cwd=repo)
    if not subir:
        registrar("sin subir (--sin-subir): " + mensaje)
        return
    if nuevos_pdf:
        git("push", "--quiet", cwd=almacen)   # primero el PDF, para que la web no apunte a algo que no está
    git("push", "--quiet", cwd=WEB)
    registrar("publicado: " + mensaje)
    for d in listos:
        for ext in ("json", "pdf"):
            origen = PENDIENTES / f"{d['id']}.{ext}"
            if origen.exists():
                shutil.move(origen, HECHOS / origen.name)
    if nuevos_pdf:
        subir_hf(nuevos_pdf, almacen / "catalogo.json")


def principal(una_vez: bool, subir: bool) -> None:
    PENDIENTES.mkdir(parents=True, exist_ok=True)
    HECHOS.mkdir(parents=True, exist_ok=True)
    TRABAJO.mkdir(parents=True, exist_ok=True)
    Path(os.environ.get("HOME", TRABAJO / ".home")).mkdir(parents=True, exist_ok=True)
    preparar_git()
    while True:
        try:
            if datetime.now().hour == 9:
                caducidad_token()
            vuelta(subir)
        except Exception as e:  # noqa: BLE001 — se avisa y se reintenta en la siguiente vuelta
            registrar(f"error: {e}")
            avisar("error", f"no se ha podido publicar lo nuevo ({str(e)[:300]}). Se reintenta cada 15 minutos.")
            for repo in TRABAJO.iterdir():   # lo que quedó a medias no se arrastra a la siguiente vuelta
                if (repo / ".git").exists():
                    subprocess.run(["git", "reset", "--quiet", "--hard", "@{u}"], cwd=repo, check=False)
                    subprocess.run(["git", "clean", "-fdq", "-e", "node_modules"], cwd=repo, check=False)
        if una_vez:
            return
        time.sleep(VUELTA - time.time() % VUELTA)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--una-vez", action="store_true", help="una vuelta y sale")
    p.add_argument("--sin-subir", action="store_true", help="hace los commits pero no los sube")
    a = p.parse_args()
    principal(a.una_vez, not a.sin_subir)
