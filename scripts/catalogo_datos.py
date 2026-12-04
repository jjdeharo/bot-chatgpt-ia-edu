# SPDX-License-Identifier: AGPL-3.0-or-later
"""Los datos del Repositorio de recursos de Vibe Coding Educativo (ADR 0063).

Desde el 04-12-2026 el repositorio vive en `datos/recursos.json` de Vibe-Coding-Educativo/app_edu, en GitHub, y no
en una hoja de cálculo de Google. Lo leen la web, sus estadísticas, el bot y el semáforo de privacidad; lo escriben
el bot (altas, cambios y bajas) y el semáforo (el color de cada noche), siempre con este módulo y con la API de
contenidos de GitHub. Cada cambio es un commit, con lo que queda su historial. Si otro ha escrito entretanto
(GitHub responde 409), se vuelve a leer y el cambio se aplica otra vez sobre lo nuevo.

Hacia fuera, cada recurso es una «fila» con los nombres de columna de la antigua hoja, tal como la daba la API de
Apps Script: así el resto del bot no cambia. En el JSON van con nombres cortos y las listas como listas.

Los correos de quienes usaron el antiguo formulario no van al JSON, que es público: están en el bot, en
`datos/correos_formulario.json` ({enlace normalizado: correo}), y se añaden a cada fila al leer. Los correos se
mandan con la cuenta de Juanjo a través de Apps Script (`gas/api.js` de app_edu, acción «correo»), que solo
escribe a las direcciones de ese formulario.

Solo usa la biblioteca estándar: lo importan también el semáforo, que corre con otra imagen.
"""
from __future__ import annotations

import base64
import json
import os
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = "Vibe-Coding-Educativo/app_edu"
RUTA = "datos/recursos.json"
RAMA = os.environ.get("CATALOGO_RAMA", "main")   # otra rama, para probar sin tocar el repositorio publicado
CRED = Path(os.environ.get("CATALOGO_CRED", Path.home() / ".config/credenciales/catalogo-vce.json"))
CORREOS = Path(os.environ.get("CATALOGO_CORREOS",
                              Path(__file__).resolve().parent.parent / "datos" / "correos_formulario.json"))
API = "https://api.github.com"
AGENTE = "IAEducativaBot/1.0 (+https://t.me/IAEducativa_bot)"

# La clave de cada campo en el JSON y su columna en la antigua hoja, en el orden en que se guardan.
CAMPOS = {
    "fecha": "Marca temporal",
    "autor": "Tu nombre (Autor/a de la aplicación)",
    "titulo": "Título de la aplicación",
    "url": "Enlace (URL) a la aplicación",
    "descripcion": "Descripción breve",
    "plataforma": "Plataforma de creación",
    "tipo": "Tipo de recurso",
    "niveles": "Nivel o niveles educativos",
    "areas": "Área o áreas de conocimiento",
    "idiomas": "Idiomas de la aplicación",
    "palabras_clave": "Palabras clave (opcional)",
    "licencia": "Licencia de uso",
    "semaforo": "Semáforo de privacidad",
    "motivo_semaforo": "Motivo del semáforo",
    "fecha_semaforo": "Fecha del semáforo",
}
LISTAS = ("tipo", "niveles", "areas", "idiomas", "palabras_clave")
SEMAFORO = ("semaforo", "motivo_semaforo", "fecha_semaforo")
COL_CORREO = "Dirección de correo electrónico"
COL_URL = CAMPOS["url"]
COL_FECHA = CAMPOS["fecha"]
DE_COLUMNA = {c: k for k, c in CAMPOS.items()}


def normalizar(url: str) -> str:
    """Como la antigua API: sin espacios, en minúsculas y sin la barra final."""
    return str(url or "").strip().lower().rstrip("/")


def ahora() -> str:
    """La fecha de alta, como la escribía la hoja: en UTC y con milésimas («2026-11-29T14:49:40.476Z»)."""
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


# --- de un formato a otro ------------------------------------------------------------------------------------------
def a_lista(v) -> list[str]:
    if isinstance(v, list):
        return [str(x).strip() for x in v if str(x).strip()]
    return [x.strip() for x in str(v or "").split(",") if x.strip()]


def recurso_vacio() -> dict:
    return {k: ([] if k in LISTAS else "") for k in CAMPOS}


def de_fila(fila: dict) -> dict:
    """Los campos que trae una fila (con los nombres de la hoja), con los nombres del JSON. Solo los que trae."""
    r = {}
    for col, v in fila.items():
        k = DE_COLUMNA.get(col)
        if k:
            r[k] = a_lista(v) if k in LISTAS else str(v if v is not None else "").strip()
    return r


def a_fila(r: dict, correos: dict | None = None) -> dict:
    """Un recurso como una fila de la antigua hoja, con el correo del formulario si lo tiene."""
    fila = {c: (", ".join(a_lista(r.get(k))) if k in LISTAS else str(r.get(k) or "")) for k, c in CAMPOS.items()}
    fila[COL_CORREO] = (correos or {}).get(normalizar(r.get("url")), "")
    return fila


def ordenar(r: dict) -> dict:
    """El recurso con todos sus campos y en el orden de CAMPOS: el JSON queda regular y los cambios, limpios."""
    base = recurso_vacio()
    base.update({k: v for k, v in r.items() if k in CAMPOS})
    return base


def a_texto(doc: dict) -> str:
    return json.dumps(doc, ensure_ascii=False, indent=1) + "\n"


# --- GitHub --------------------------------------------------------------------------------------------------------
def _cred() -> dict:
    try:
        return json.loads(CRED.read_text())
    except (OSError, ValueError):
        return {}


def _pedir(metodo: str, ruta: str, cuerpo: dict | None = None, cabeceras: dict | None = None):
    token = _cred().get("github")
    if not token:
        raise RuntimeError(f"catálogo: falta la clave «github» en {CRED}")
    c = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
         "X-GitHub-Api-Version": "2022-11-28", "User-Agent": AGENTE, **(cabeceras or {})}
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    if datos:
        c["Content-Type"] = "application/json"
    pet = urllib.request.Request(API + ruta, datos, c, method=metodo)
    with urllib.request.urlopen(pet, timeout=60) as r:
        return r.status, dict(r.headers), r.read()


class Conflicto(RuntimeError):
    """Otro ha escrito en el catálogo entre la lectura y la escritura."""


_cache: dict = {"etag": None, "sha": None, "doc": None}


def leer() -> tuple[dict, str]:
    """El catálogo entero y su sha (la versión del archivo), recién leídos de GitHub. Con ETag: si no ha cambiado,
    GitHub responde 304, que no gasta del cupo de peticiones, y se usa lo que ya había."""
    ruta = f"/repos/{REPO}/contents/{RUTA}?ref={RAMA}"
    cab = {"If-None-Match": _cache["etag"]} if _cache["etag"] and _cache["doc"] is not None else {}
    try:
        _, h, cuerpo = _pedir("GET", ruta, cabeceras=cab)
    except urllib.error.HTTPError as e:
        if e.code == 304:
            return _cache["doc"], _cache["sha"]
        raise
    info = json.loads(cuerpo)
    if info.get("content"):
        texto = base64.b64decode(info["content"]).decode("utf-8")
    else:  # más de 1 MB: la API de contenidos no lo da entero; el blob, sí
        _, _, b = _pedir("GET", f"/repos/{REPO}/git/blobs/{info['sha']}")
        texto = base64.b64decode(json.loads(b)["content"]).decode("utf-8")
    doc = json.loads(texto)
    _cache.update(etag=h.get("ETag") or h.get("Etag"), sha=info["sha"], doc=doc)
    return doc, info["sha"]


def escribir(doc: dict, sha: str, mensaje: str) -> str:
    cuerpo = {"message": mensaje, "content": base64.b64encode(a_texto(doc).encode()).decode(), "sha": sha,
              "branch": RAMA}
    try:
        _, _, r = _pedir("PUT", f"/repos/{REPO}/contents/{RUTA}", cuerpo)
    except urllib.error.HTTPError as e:
        if e.code in (409, 422):  # el sha ya no es el último
            raise Conflicto(e.read().decode(errors="ignore")[:200]) from e
        raise
    nuevo = json.loads(r)["content"]["sha"]
    _cache.update(etag=None, sha=None, doc=None)
    return nuevo


def cambiar(aplicar, intentos: int = 4):
    """Lee, aplica y guarda. «aplicar(recursos)» cambia la lista en su sitio y devuelve (mensaje del commit,
    resultado); con mensaje None no hay nada que guardar. Si otro ha escrito entretanto, vuelve a empezar."""
    for n in range(intentos):
        doc, sha = leer()
        doc = json.loads(json.dumps(doc))  # una copia: un intento fallido no deja la caché a medias
        mensaje, resultado = aplicar(doc.setdefault("recursos", []))
        if mensaje is None:
            return resultado
        doc["recursos"] = [ordenar(r) for r in doc["recursos"]]
        try:
            escribir(doc, sha, mensaje)
            return resultado
        except Conflicto:
            _cache.update(etag=None, sha=None, doc=None)
            time.sleep(1 + n)
    raise RuntimeError("catálogo: no se ha podido guardar, otro escribía a la vez")


# --- los correos del antiguo formulario, en privado ----------------------------------------------------------------
def leer_correos() -> dict:
    try:
        return json.loads(CORREOS.read_text())
    except (OSError, ValueError):
        return {}


def guardar_correos(d: dict) -> None:
    CORREOS.parent.mkdir(parents=True, exist_ok=True)
    tmp = CORREOS.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1, sort_keys=True))
    tmp.replace(CORREOS)


def correo_de(url: str) -> str:
    return leer_correos().get(normalizar(url), "")


def poner_correo(url: str, correo: str) -> None:
    d = leer_correos()
    d[normalizar(url)] = correo.strip().lower()
    guardar_correos(d)


def enviar_correo(correo: str, asunto: str, texto: str) -> bool:
    """Un correo desde la cuenta de Juanjo, con Apps Script. Solo llega a las direcciones del antiguo formulario."""
    c = _cred()
    pet = urllib.request.Request(c["url"], json.dumps({"clave": c["clave"], "accion": "correo", "correo": correo,
                                                       "asunto": asunto, "texto": texto}).encode(),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(pet, timeout=60) as r:
        res = json.load(r)
    if res.get("error"):
        raise RuntimeError(f"correo: {res['error']}")
    return res.get("enviados", 0) > 0


# --- lo que hacía la antigua API, con las mismas reglas --------------------------------------------------------------
def filas() -> list[dict]:
    doc, _ = leer()
    correos = leer_correos()
    return [a_fila(r, correos) for r in doc.get("recursos", [])]


def alta(fila: dict) -> dict:
    """Añade un recurso al final, con la fecha de ahora. Si la fila trae el correo del formulario (un recurso
    retirado que vuelve), va al almacén privado, no al JSON."""
    r = de_fila(fila)
    if not r.get("url"):
        raise RuntimeError("catálogo: Falta la URL")

    def aplicar(recursos):
        if any(normalizar(x.get("url")) == normalizar(r["url"]) for x in recursos):
            raise RuntimeError("catálogo: Ya hay una aplicación con esa URL")
        recursos.append(ordenar({**r, "fecha": ahora()}))
        return f"Alta: {r.get('titulo') or r['url']}", {"ok": True}

    res = cambiar(aplicar)
    correo = (fila.get(COL_CORREO) or "").strip()
    if correo:
        poner_correo(r["url"], correo)
    return res


def modificar(url: str, fila: dict) -> dict:
    """Cambia los campos que trae la fila, también el enlace si no es el de otro recurso; conserva la fecha de alta.
    Con un enlace nuevo, el semáforo del antiguo ya no vale: el que traiga la fila o «pendiente» (ADR 0053)."""
    cambios = {k: v for k, v in de_fila(fila).items() if k != "fecha"}
    nueva = cambios.get("url")
    mudanza = nueva is not None and normalizar(nueva) != normalizar(url)
    if mudanza and not nueva:
        raise RuntimeError("catálogo: Falta la URL")

    def aplicar(recursos):
        mios = [i for i, x in enumerate(recursos) if normalizar(x.get("url")) == normalizar(url)]
        if not mios:
            raise RuntimeError("catálogo: No hay ninguna aplicación con esa URL")
        if mudanza and any(normalizar(x.get("url")) == normalizar(nueva) for x in recursos):
            raise RuntimeError("catálogo: Ya hay una aplicación con esa URL")
        r = recursos[mios[-1]]
        antes = dict(r)
        r.update(cambios)
        if mudanza:
            for k in SEMAFORO:
                if k not in cambios:
                    r[k] = ""
        for i in reversed(mios[:-1]):  # si hubiera repetidos, sobran
            del recursos[i]
        if ordenar(r) == ordenar(antes) and len(mios) == 1:
            return None, {"ok": True}
        return f"Cambio: {r.get('titulo') or r['url']}", {"ok": True}

    res = cambiar(aplicar)
    if mudanza:  # el correo del antiguo formulario sigue a su recurso
        d = leer_correos()
        if normalizar(url) in d:
            d[normalizar(nueva)] = d.pop(normalizar(url))
            guardar_correos(d)
    return res


def borrar(url: str) -> dict:
    def aplicar(recursos):
        quitar = [x for x in recursos if normalizar(x.get("url")) == normalizar(url)]
        if not quitar:
            return None, {"ok": True, "borradas": 0}
        recursos[:] = [x for x in recursos if normalizar(x.get("url")) != normalizar(url)]
        return f"Baja: {quitar[0].get('titulo') or url}", {"ok": True, "borradas": len(quitar)}

    res = cambiar(aplicar)
    d = leer_correos()
    if d.pop(normalizar(url), None) is not None:
        guardar_correos(d)
    return res


def semaforos(lista: list[dict]) -> dict:
    """Escribe de una vez el semáforo de privacidad de varios recursos: [{url, semaforo, motivo, fecha}]."""
    def aplicar(recursos):
        por_url = {}
        for x in recursos:
            por_url.setdefault(normalizar(x.get("url")), []).append(x)
        cambiadas, sin_fila = 0, []
        for f in lista:
            hallados = por_url.get(normalizar(f.get("url")))
            if not hallados:
                sin_fila.append(f.get("url"))
                continue
            nuevos = {"semaforo": str(f.get("semaforo") or ""), "motivo_semaforo": str(f.get("motivo") or ""),
                      "fecha_semaforo": str(f.get("fecha") or "")}
            for x in hallados:
                if any(str(x.get(k) or "") != v for k, v in nuevos.items()):
                    x.update(nuevos)
                    cambiadas += 1
        res = {"ok": True, "cambiadas": cambiadas, "sin_fila": sin_fila}
        return (f"Semáforo de privacidad: {cambiadas} recursos" if cambiadas else None), res

    return cambiar(aplicar)
