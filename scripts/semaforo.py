#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
Semáforo de privacidad del Repositorio de Vibe Coding Educativo (ADR 0053).

Corre en su propio contenedor del NAS («semaforo»), con la imagen del boletín semanal, que
trae Chromium. Hace tres cosas:

  servir    escucha en el puerto 8002 de la red de los bots:
              POST /evaluar {"url"} → {"semaforo", "motivo", "fecha"}: el bot lo pide al preparar
                la ficha de un recurso, para enseñar el color;
              POST /campus → hace las capturas que el campus tiene pendientes (ADR 0067): el bot lo pide al
                colocar un recurso;
              GET /salud;
            y cada noche, desde las 3:30, hace la pasada y pone al día el campus. A las 9:00 avisa de los enlaces
            que llevan una semana sin abrirse (enlaces.py, ADR 0080).
  pasada    abre todas las aplicaciones del repositorio, escribe en el catálogo (datos/recursos.json
            de app_edu, ADR 0063) las que cambian de color y avisa a sus autores de las que pasan a rojo o dejan de serlo.
  probar    evalúa un enlace y lo enseña, sin escribir nada.

Los avisos a los autores salen según AVISOS_SEMAFORO: «autores» los manda; «juanjo» se los
manda solo a Juanjo, para verlos; vacío, solo los apunta en el registro. Los de los enlaces que no se abren tienen su
propio ajuste, AVISOS_ENLACES, con los mismos valores.

    python3 scripts/semaforo.py servir
    python3 scripts/semaforo.py pasada [--sin-escribir]
    python3 scripts/semaforo.py probar URL
    python3 scripts/semaforo.py campus
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import campus  # noqa: E402
import catalogo_datos  # noqa: E402
import enlaces  # noqa: E402
import textos  # noqa: E402
from semaforo_auditar import auditar, cargar_catalogo, es_gemini, gemini_caidos, normalizar_url, url_publica  # noqa: E402
from semaforo_reglas import resumen  # noqa: E402

BASE = Path(__file__).resolve().parent.parent
DATOS = BASE / "datos"
SEM = DATOS / "semaforo"
AUDITORIA = SEM / "auditoria.json"     # lo último que se vio de cada aplicación
AVISADOS = SEM / "avisados.json"       # {enlace normalizado: "ROJO" | "BIEN"}: el último aviso a su autor
PASADAS = SEM / "pasadas"              # AAAA-MM-DD.hecho / .intentos / .log
DUENOS = DATOS / "catalogo.json"       # del bot: qué cuenta de Telegram dio de alta cada recurso (ADR 0004)
REVISIONES = DATOS / "revisiones.json" # del bot: los rechazos revisados a mano (ADR 0004)
BOT_CRED = Path(os.environ.get("BOT_CRED", Path.home() / ".config/credenciales/bot-chatgpt-ia-edu.json"))
JUANJO = int(os.environ.get("JUANJO", "0") or 0)
AVISOS = os.environ.get("AVISOS_SEMAFORO", "").strip()
AVISOS_ENLACES = os.environ.get("AVISOS_ENLACES", "").strip()
COLS = ("Semáforo de privacidad", "Motivo del semáforo", "Fecha del semáforo")
ADMITIDA = "Admitida tras revisión manual. "
HORA_PASADA = 3 * 60 + 30
REPOSITORIO = "https://vibe-coding-educativo.github.io/app_edu/"
CERROJO = threading.Lock()  # un navegador a la vez: la pasada y una evaluación del bot no se pisan


def registrar(texto: str) -> None:
    print(f"{datetime.now():%Y-%m-%d %H:%M:%S} {texto}", flush=True)


def leer(ruta: Path, por_defecto):
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return por_defecto


def escribir(ruta: Path, datos) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(".tmp")
    tmp.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(ruta)


def telegram(chat: int, texto: str, botones: dict | None = None) -> bool:
    token = json.loads(BOT_CRED.read_text())["token"]
    campos = {"chat_id": chat, "text": texto, "link_preview_options": '{"is_disabled": true}'}
    if botones:  # los atiende el bot, que es el mismo de Telegram
        campos["reply_markup"] = json.dumps(botones)
    datos = urllib.parse.urlencode(campos)
    try:
        with urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", datos.encode(), timeout=30) as r:
            return json.load(r).get("ok", False)
    except Exception as error:  # noqa: BLE001 — un aviso que no sale no para la pasada
        registrar(f"Telegram no ha aceptado el mensaje: {type(error).__name__}: {error}")
        return False


def admitida(url: str) -> bool:
    """Juanjo la revisó a mano y dijo que cumple (el «Pedir una revisión» del bot)."""
    return leer(REVISIONES, {}).get(normalizar_url(url), {}).get("estado") == "aprobado"


def evaluar(apps: list[dict], concurrencia: int = 3) -> list[dict]:
    with CERROJO:
        return asyncio.run(auditar(apps, concurrencia, avisar=lambda _: None))


def color(r: dict) -> dict:
    x = resumen(r)
    if x["semaforo"] == "ROJO" and admitida(r["url"]):
        x["motivo"] = (ADMITIDA + x["motivo"])[:300]
    return x


def no_respondio(r: dict) -> bool:
    """No se ha podido revisar entera (no contesta, error del servidor, o su contenido no se ha podido leer a
    tiempo). Entonces no se le pone color: se queda el que tenía, o gris si no tenía (Juanjo, 24-11-2026: «el
    color no debe inventarse»). Un 404 o un enlace a código sí es definitivo: «sin evaluar»."""
    if r.get("descarga"):  # descarga un programa: definitivo, no es que no responda
        return False
    return (bool(r.get("error")) or r.get("dom_sin_leer", False)
            or r.get("http_status", 0) == 0 or r.get("http_status", 0) >= 500)


def es_roja(x: dict) -> bool:
    return x["semaforo"] == "ROJO" and not x["motivo"].startswith(ADMITIDA)


# --- Lo que pide el bot ----------------------------------------------------------------------------

def evaluar_uno(url: str) -> dict:
    if not url_publica(url):
        return {"semaforo": "SIN EVALUAR", "motivo": "El enlace no lleva a una dirección pública.",
                "fecha": datetime.now().date().isoformat()}
    r = evaluar([{"url": url, "titulo": url}], 1)[0]
    if no_respondio(r) and not (r.get("http_status", 0) >= 400 and r.get("http_status", 0) < 500):
        registrar(f"evaluada para el bot: no se ha podido revisar entera · {url}")
        return {"semaforo": "PENDIENTE", "motivo": "No se ha podido revisar entera: se volverá a intentar esta noche.",
                "fecha": datetime.now().date().isoformat()}
    x = color(r)
    cache = leer(AUDITORIA, {})
    cache[normalizar_url(url)] = r
    escribir(AUDITORIA, cache)
    registrar(f"evaluada para el bot: {x['semaforo']} · {url}")
    return x


def campus_al_dia() -> dict:
    """Las capturas que el campus tiene pendientes y la limpieza de lo que ya no está en el repositorio (ADR 0067).
    El navegador es el mismo de las evaluaciones: de uno en uno."""
    def capturar(pares):
        with CERROJO:
            return asyncio.run(campus.capturas(pares, registrar=registrar))

    return campus.poner_al_dia(capturar, lambda t: registrar(t if t.startswith("campus") else f"campus: {t}"))


class Peticiones(BaseHTTPRequestHandler):
    def _responder(self, codigo: int, datos: dict) -> None:
        cuerpo = json.dumps(datos, ensure_ascii=False).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_GET(self):  # noqa: N802
        self._responder(200 if self.path == "/salud" else 404, {"ok": self.path == "/salud"})

    def do_POST(self):  # noqa: N802
        if self.path == "/campus":
            try:
                return self._responder(200, campus_al_dia())
            except Exception as error:  # noqa: BLE001
                registrar(f"campus: {type(error).__name__}: {error}")
                return self._responder(500, {"error": str(error)})
        if self.path != "/evaluar":
            return self._responder(404, {"error": "no existe"})
        try:
            datos = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0)) or 0) or b"{}")
            self._responder(200, evaluar_uno(str(datos.get("url", "")).strip()))
        except Exception as error:  # noqa: BLE001
            registrar(f"error al evaluar: {type(error).__name__}: {error}")
            self._responder(500, {"error": str(error)})

    def log_message(self, *args):  # el registro lo lleva registrar()
        pass


# --- La pasada de cada noche -----------------------------------------------------------------------

def dueno_y_correo(url: str, filas_api: list[dict] | None) -> tuple[int | None, bool]:
    """La cuenta de Telegram del autor (si el recurso es del bot o ligó su correo) y si hay correo del formulario."""
    d = leer(DUENOS, {})
    n = normalizar_url(url)
    uid = d.get("recursos", {}).get(n)
    fila = next((f for f in filas_api or [] if normalizar_url(f.get("Enlace (URL) a la aplicación", "")) == n), {})
    correo = str(fila.get("Dirección de correo electrónico", "")).strip().lower()
    if uid is None and correo:  # correos: {cuenta de Telegram: [correos que ha ligado con su código]}
        uid = next((u for u, lista in d.get("correos", {}).items()
                    if correo in [str(x).strip().lower() for x in lista]), None)
    return (int(uid) if uid else None), bool(correo)


def avisar(app: dict, x: dict, tipo: str, filas_api: list[dict] | None) -> bool:
    """tipo «rojo» (pasa a rojo) o «bien» (deja de serlo). El enlace sigue activo en los dos casos (09-12-2026)."""
    datos = {"titulo": app["titulo"], "motivo": x["motivo"].rstrip("."), "url": app["url"], "repositorio": REPOSITORIO}
    texto = textos.texto("es", f"semaforo_aviso_{tipo}", **datos)
    asunto = textos.texto("es", f"semaforo_asunto_{tipo}", **datos)
    uid, hay_correo = dueno_y_correo(app["url"], filas_api)
    via = "Telegram" if uid else ("correo" if hay_correo else "ninguna")
    if AVISOS != "autores":
        registrar(f"aviso «{tipo}» sin mandar ({AVISOS or 'solo registro'}), iría por {via}: {app['titulo']}")
        if AVISOS == "juanjo" and JUANJO:
            telegram(JUANJO, f"[Prueba: iría por {via} a su autor]\n\n{texto}")
        return False
    if uid:
        hecho = telegram(uid, texto)
    elif hay_correo:
        hecho = catalogo_datos.enviar_correo(catalogo_datos.correo_de(app["url"]), asunto, texto)
    else:
        hecho = False
    if JUANJO:
        telegram(JUANJO, textos.texto("es", f"semaforo_a_juanjo_{tipo}", via=via if hecho else "nadie: no hay forma",
                                      **datos))
    registrar(f"aviso «{tipo}» {'mandado' if hecho else 'NO mandado'} por {via}: {app['titulo']}")
    return hecho


def pasada(sin_escribir: bool = False) -> dict:
    apps = cargar_catalogo()
    if len(apps) < 100:  # un catálogo vacío o a medias no puede borrar colores ni mandar avisos
        raise RuntimeError(f"el catálogo solo trae {len(apps)} aplicaciones")
    registrar(f"pasada: {len(apps)} aplicaciones")
    # A trozos: entre uno y otro se suelta el navegador, y una evaluación que pide el bot no espera a la pasada entera.
    vistas = []
    for i in range(0, len(apps), 12):
        vistas += evaluar(apps[i:i + 12], 3)
        if (i // 12) % 4 == 3:
            registrar(f"  pasada: {len(vistas)}/{len(apps)}")
    # Las que no han respondido (no un error 404: eso es que no existe), otra vez al final, de una en una.
    otra_vez = [k for k, r in enumerate(vistas) if no_respondio(r)]
    if otra_vez:
        for k, r in zip(otra_vez, evaluar([apps[k] for k in otra_vez], 1)):
            vistas[k] = r
        registrar(f"  segundo intento: {len(otra_vez)}; siguen sin responder {sum(no_respondio(vistas[k]) for k in otra_vez)}")
    cache = {normalizar_url(r["url"]): r for r in vistas}
    escribir(AUDITORIA, cache)
    if not sin_escribir:
        try:
            with CERROJO:
                caidos = asyncio.run(gemini_caidos([a["url"] for a in apps if es_gemini(a["url"])]))
            enlaces.anotar(apps, vistas, datetime.now().date(), registrar=registrar, gemini=caidos)
        except Exception as error:  # noqa: BLE001 — la cuenta de los enlaces no puede parar los colores
            registrar(f"enlaces: {type(error).__name__}: {error}")

    filas, cambios, avisos_rojo, avisos_bien = [], [], [], []
    avisados = leer(AVISADOS, {})
    for app, r in zip(apps, vistas):
        x = color(r)
        actual = tuple((app["hoja"].get(c) or "").strip() for c in COLS)
        if no_respondio(r):
            continue  # sin revisarla entera no se le pone color: se queda el que tenía, o gris; mañana, otra vez
        if actual != (x["semaforo"], x["motivo"], x["fecha"]):
            filas.append({"url": app["url"], **x})
        if actual[0] and actual[0] != x["semaforo"]:
            cambios.append(f"{actual[0]} → {x['semaforo']}: {app['titulo']}")
        n = normalizar_url(app["url"])
        if es_roja(x) and avisados.get(n) != "ROJO":
            avisos_rojo.append((app, x))
        elif not es_roja(x) and avisados.get(n) == "ROJO" and x["semaforo"] != "SIN EVALUAR":
            avisos_bien.append((app, x))

    if filas and not sin_escribir:
        res = catalogo_datos.semaforos(filas)
        registrar(f"catálogo: {res.get('cambiadas', 0)} recursos cambiados")
    filas_api = catalogo_datos.filas() if (avisos_rojo or avisos_bien) else None
    for tipo, lista in (("rojo", avisos_rojo), ("bien", avisos_bien)):
        for app, x in lista:
            if avisar(app, x, tipo, filas_api):
                avisados[normalizar_url(app["url"])] = "ROJO" if tipo == "rojo" else "BIEN"
    escribir(AVISADOS, avisados)
    for c in cambios:
        registrar(f"cambio de color: {c}")
    return {"apps": len(apps), "filas": len(filas), "cambios": cambios,
            "rojo": len(avisos_rojo), "bien": len(avisos_bien)}


def avisar_rechazo(f: dict) -> bool:
    """El servidor no deja entrar: puede que solo a los programas. Lo sabe Juanjo y nadie más."""
    if AVISOS_ENLACES in ("autores", "juanjo") and JUANJO:
        return telegram(JUANJO, textos.texto("es", "enlace_a_juanjo_rechazo", titulo=f["titulo"], url=f["url"],
                                             autor=f.get("autor") or "sin nombre", noches=f["noches"], detalle=f["detalle"]))
    registrar(f"enlaces: rechazo sin contar a Juanjo ({AVISOS_ENLACES or 'solo registro'}): {f['titulo']}")
    return False


def avisar_rotos(rotos: list[dict], uid: int | None, correo: str) -> bool:
    """Los enlaces rotos de una persona, en un solo mensaje, y otro a Juanjo. True si queda avisado."""
    uno, titulos = rotos[0], ", ".join(f"«{f['titulo']}»" for f in rotos)
    if len(rotos) == 1:
        datos = {"titulo": uno["titulo"], "url": uno["url"], "noches": uno["noches"], "detalle": uno["detalle"]}
        texto = textos.texto("es", "enlace_aviso_roto", repositorio=REPOSITORIO, **datos)
        asunto = textos.texto("es", "enlace_asunto_roto", titulo=uno["titulo"])
    else:
        lista = "\n\n".join(f"• «{f['titulo']}» ({f['detalle']}):\n{f['url']}" for f in rotos)
        texto = textos.texto("es", "enlace_aviso_rotos", repositorio=REPOSITORIO, n=len(rotos), lista=lista,
                             noches=min(f["noches"] for f in rotos))
        asunto = textos.texto("es", "enlace_asunto_rotos", n=len(rotos))
    if AVISOS_ENLACES != "autores":
        via = "Telegram" if uid else ("correo" if correo else "ninguna vía")
        registrar(f"enlaces: aviso sin mandar ({AVISOS_ENLACES or 'solo registro'}), iría por {via}: {titulos}")
        if AVISOS_ENLACES == "juanjo" and JUANJO and not all(f.get("probado") for f in rotos):
            hecho = telegram(JUANJO, f"[Prueba: iría por {via} a su autor]\n\n{texto}")
            for f in rotos:
                f["probado"] = hecho
        return False
    via = "Telegram" if uid and telegram(uid, texto) else ""
    if not via and correo:
        try:
            via = "correo" if catalogo_datos.enviar_correo(correo, asunto, texto) else ""
        except Exception as error:  # noqa: BLE001 — sin correo, lo sabe Juanjo
            registrar(f"enlaces: el correo no ha salido: {type(error).__name__}: {error}")
    registrar(f"enlaces: aviso a su autor por {via or 'ninguna vía'}: {titulos}")
    autor, via_dicha = uno.get("autor") or "sin nombre", via or "nadie, no hay forma"
    if len(rotos) == 1:
        contar = textos.texto("es", "enlace_a_juanjo_roto", via=via_dicha, autor=autor, **datos)
    else:
        contar = textos.texto("es", "enlace_a_juanjo_rotos", via=via_dicha, autor=autor, n=len(rotos), lista=lista)
    return bool(JUANJO and telegram(JUANJO, contar)) or bool(via)


def avisos_de_enlaces() -> dict:
    """Por la mañana: los avisos de la semana y, un mes después, la pregunta a Juanjo. Antes de cada uno se vuelve a
    mirar el enlace: si ya se abre, no se manda nada y la pasada de la noche lo quita de la lista."""
    d, hoy = enlaces.leer(), datetime.now().date()
    avisados = preguntados = 0
    grupos: dict = {}   # una persona, un mensaje: la cuenta de Telegram, su correo o, sin ninguno, el recurso
    pendientes = [d["fallos"][n] for n in enlaces.por_avisar(d)]
    filas_api = catalogo_datos.filas() if pendientes else None
    for f in pendientes:
        if not enlaces.sigue_sin_abrirse(f):
            continue
        if f["clase"] == "rechazo":
            grupos[("rechazo", f["url"])] = (None, "", [f])
            continue
        uid, hay_correo = dueno_y_correo(f["url"], filas_api)
        correo = catalogo_datos.correo_de(f["url"]).strip().lower() if hay_correo else ""
        grupos.setdefault((uid or correo or f["url"],), (uid, correo, []))[2].append(f)
    for quien, (uid, correo, suyos) in grupos.items():
        if avisar_rechazo(suyos[0]) if quien[0] == "rechazo" else avisar_rotos(suyos, uid, correo):
            for f in suyos:
                f["avisado"] = hoy.isoformat()
            avisados += len(suyos)
        enlaces.guardar(d)  # uno a uno: si algo falla a medias, lo ya mandado no se repite
    for n in enlaces.por_preguntar(d, hoy):
        f = d["fallos"][n]
        if enlaces.sigue_sin_abrirse(f) and JUANJO and telegram(JUANJO, textos.texto(
                "es", "enlace_pregunta", titulo=f["titulo"], autor=f.get("autor") or "sin nombre", url=f["url"],
                noches=f["noches"], detalle=f["detalle"], avisado=f"{datetime.fromisoformat(f['avisado']):%d/%m/%Y}"),
                enlaces.botones(n)):
            f["preguntado"] = hoy.isoformat()
            preguntados += 1
            enlaces.guardar(d)
    return {"avisados": avisados, "preguntados": preguntados}


def reloj() -> None:
    """Desde las 3:30, una pasada al día. Tres intentos; si fallan los tres, aviso a Juanjo."""
    PASADAS.mkdir(parents=True, exist_ok=True)
    while True:
        ahora = datetime.now()
        hoy = ahora.date().isoformat()
        hecho, intentos = PASADAS / f"{hoy}.hecho", PASADAS / f"{hoy}.intentos"
        n = int(intentos.read_text() or 0) if intentos.exists() else 0
        if ahora.hour * 60 + ahora.minute >= HORA_PASADA and not hecho.exists() and n < 3:
            intentos.write_text(str(n + 1))
            try:
                r = pasada()
                hecho.write_text(json.dumps(r, ensure_ascii=False))
            except Exception as error:  # noqa: BLE001
                registrar(f"la pasada ha fallado: {type(error).__name__}: {error}")
                if n + 1 >= 3 and JUANJO:
                    telegram(JUANJO, f"Semáforo de privacidad: la pasada de hoy ha fallado tres veces ({error}).")
        # El campus, una vez al día, después de la pasada: si falla, el bot lo pedirá con el alta siguiente.
        del_campus = PASADAS / f"{hoy}.campus"
        if ahora.hour * 60 + ahora.minute >= HORA_PASADA and (hecho.exists() or n >= 3) and not del_campus.exists():
            del_campus.write_text("")
            try:
                del_campus.write_text(json.dumps(campus_al_dia(), ensure_ascii=False))
            except Exception as error:  # noqa: BLE001
                registrar(f"campus: {type(error).__name__}: {error}")
        # Los enlaces que no se abren, una vez al día, por la mañana (ADR 0080).
        de_enlaces = PASADAS / f"{hoy}.enlaces"
        if ahora.hour * 60 + ahora.minute >= enlaces.HORA and not de_enlaces.exists():
            de_enlaces.write_text("")
            try:
                de_enlaces.write_text(json.dumps(avisos_de_enlaces(), ensure_ascii=False))
            except Exception as error:  # noqa: BLE001 — mañana, otra vez
                registrar(f"enlaces: {type(error).__name__}: {error}")
        for viejo in PASADAS.glob("*"):
            if viejo.stat().st_mtime < time.time() - 30 * 86400:
                viejo.unlink(missing_ok=True)
        time.sleep(300)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="orden", required=True)
    sub.add_parser("servir")
    p = sub.add_parser("pasada")
    p.add_argument("--sin-escribir", action="store_true", help="evalúa sin guardar los colores en el catálogo")
    p = sub.add_parser("probar")
    p.add_argument("url")
    sub.add_parser("campus")
    args = ap.parse_args()
    if args.orden == "probar":
        print(json.dumps(evaluar_uno(args.url), ensure_ascii=False, indent=1))
    elif args.orden == "campus":
        print(json.dumps(campus_al_dia(), ensure_ascii=False, indent=1))
    elif args.orden == "pasada":
        print(json.dumps(pasada(args.sin_escribir), ensure_ascii=False, indent=1))
    else:
        threading.Thread(target=reloj, daemon=True).start()
        registrar("semáforo de privacidad: escuchando en el puerto 8002")
        ThreadingHTTPServer(("0.0.0.0", 8002), Peticiones).serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
