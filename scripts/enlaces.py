# SPDX-License-Identifier: AGPL-3.0-or-later
"""Los enlaces del repositorio que dejan de abrirse (ADR 0080).

La pasada de cada noche del semáforo (ADR 0053) ya abre todas las aplicaciones. Aquí se cuenta cuántas noches
seguidas lleva cada enlace sin abrirse:

- a las NOCHES noches, se avisa a su autor y a Juanjo;
- si DIAS días después del aviso sigue igual, el bot lo retira y se lo dice después a Juanjo, con un botón para
  restaurarlo (Juanjo, 29-12-2026: «no me preguntes. Primero lo retiras y luego me informas»). Lo que él restaura no se
  vuelve a avisar ni a retirar mientras siga con el mismo fallo.

Dos clases de fallo:

- «roto»: la página no existe (404 o 410), el servidor da un error suyo o no responde;
- «rechazo»: el servidor contesta, pero no deja entrar (403, 429…). Puede ser que solo rechace a los programas: se
  le dice a Juanjo y a nadie más, una vez, y no se propone retirarlo.

Lo que falla en el navegador se vuelve a pedir aquí de forma sencilla, y si así se abre no cuenta: una página que
tarda demasiado en el navegador, o que lo rechaza, no es un enlace roto.

Lo compartido en Gemini es un caso aparte: responde bien aunque ya no exista, y solo se nota porque el navegador acaba
en la portada. Lo mira el semáforo (semaforo_auditar.gemini_caidos) y aquí llega ya sabido.

datos/semaforo/enlaces.json: {"ultima": fecha de la última noche contada, "fallos": {enlace normalizado: {"url",
"titulo", "autor", "clase", "detalle", "desde", "noches", "visto", "avisado"}}}. Lo escribe solo el contenedor
del semáforo; el bot lo lee para retirar. Un enlace que vuelve a abrirse sale de la lista y, si falla
otra vez, empieza de cero.

Solo usa la biblioteca estándar: lo importan el semáforo y el bot, que corren con imágenes distintas.
"""
from __future__ import annotations

import hashlib
import json
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlparse

import semaforo_auditar as sa

ESTADO = Path(__file__).resolve().parent.parent / "datos" / "semaforo" / "enlaces.json"
RETIRADOS = ESTADO.parent.parent / "retirados.json"   # del bot (plazos.py): lo retirado y lo que Juanjo ha restaurado
NOCHES = 7
DIAS = 30
HORA = 9 * 60           # los avisos salen por la mañana, no a las 3:30
DEMASIADOS = 0.1        # si falla más de esta parte del repositorio, el problema está en el NAS o en su conexión
AGENTE = "Mozilla/5.0 (compatible; IAEducativaBot/1.0; +https://t.me/IAEducativa_bot)"


def leer() -> dict:
    try:
        d = json.loads(ESTADO.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    return {"ultima": d.get("ultima", ""), "fallos": d.get("fallos", {})}


def guardar(d: dict) -> None:
    ESTADO.parent.mkdir(parents=True, exist_ok=True)
    tmp = ESTADO.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(ESTADO)


# --- ¿se abre? -----------------------------------------------------------------------------------------------------

def de_codigo(http: int) -> tuple[str, str] | None:
    """(clase, detalle) de un código de respuesta; None si la página se abre."""
    if http in (404, 410):
        return "roto", f"la página no existe, error {http}"
    if 400 <= http < 500:
        return "rechazo", f"el servidor no deja entrar, error {http}"
    if http >= 500:
        return "roto", f"el servidor da un error, {http}"
    return None


def en_la_pasada(r: dict) -> bool:
    """¿Ha fallado en el navegador? Una descarga no es un fallo, ni una página que se abre sin poder leerse entera."""
    if r.get("descarga"):
        return False
    http = r.get("http_status") or 0
    return bool(r.get("error")) or http == 0 or http >= 400


class _SoloPublicas(urllib.request.HTTPRedirectHandler):
    """Una redirección tampoco puede llevar a la red de casa."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not publica(newurl):
            raise urllib.error.URLError("dirección no pública")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def publica(url: str) -> bool:
    """Sin la memoria del navegador (semaforo_auditar.host_publico): lo que no se resolvió anoche puede resolverse hoy."""
    u = urlparse(url)
    return u.scheme in ("http", "https") and bool(u.hostname) and sa.resuelve_publico(u.hostname)


def mirar(url: str) -> tuple[str, str] | None:
    """Pide la página de forma sencilla. (clase, detalle) si no se abre; None si se abre."""
    if not publica(url):
        return "roto", "el servidor no responde"
    pet = urllib.request.Request(url, headers={"User-Agent": AGENTE, "Accept": "text/html,*/*;q=0.8"})
    try:
        with urllib.request.build_opener(_SoloPublicas).open(pet, timeout=25) as r:
            r.read(1)
        return None
    except urllib.error.HTTPError as e:
        return de_codigo(e.code)
    except Exception:  # noqa: BLE001 — sin conexión, tiempo agotado, certificado caducado…
        return "roto", "el servidor no responde"


def sigue_sin_abrirse(f: dict) -> bool:
    """Para no avisar ni retirar por algo ya arreglado. Lo de Gemini solo se sabe con el navegador: vale lo que se vio
    en la última pasada."""
    return sa.es_gemini(f["url"]) or bool(mirar(f["url"]))


# --- la cuenta de cada noche ---------------------------------------------------------------------------------------

GEMINI = ("roto", "Gemini ya no lo encuentra: se ha borrado o ha dejado de compartirse")


def anotar(apps: list[dict], vistas: list[dict], hoy: date, mirar=mirar, registrar=print,
           gemini: dict[str, bool | None] | None = None) -> dict:
    """Suma una noche a lo que sigue fallando y olvida lo que ya se abre o ya no está en el repositorio. «gemini» es
    lo que devuelve gemini_caidos. Lo que esta noche no se ha podido saber se queda como estaba: ni suma ni se borra."""
    d = leer()
    if d["ultima"] == hoy.isoformat():   # una segunda pasada el mismo día no cuenta como otra noche
        return d
    dudosas = [a for a, r in zip(apps, vistas) if en_la_pasada(r) and not sa.es_gemini(a["url"])]
    with ThreadPoolExecutor(8) as hilos:
        fallan = [(a, f) for a, f in zip(dudosas, hilos.map(lambda a: mirar(a["url"]), dudosas)) if f]
    if len(fallan) > len(apps) * DEMASIADOS:
        registrar(f"enlaces: fallan {len(fallan)} de {len(apps)}; parece cosa de la conexión y esta noche no cuenta")
        return d
    de_gemini = {a["url"]: (gemini or {}).get(a["url"]) for a in apps if sa.es_gemini(a["url"])}
    fallan += [(a, GEMINI) for a in apps if de_gemini.get(a["url"])]
    dudas = {sa.normalizar_url(u) for u, r in de_gemini.items() if r is None}
    if dudas:
        registrar(f"enlaces: {len(dudas)} de {len(de_gemini)} de Gemini sin poder comprobar; se quedan como estaban")
    fallos = {n: f for n, f in d["fallos"].items() if n in dudas}
    for a, (clase, detalle) in fallan:
        n = sa.normalizar_url(a["url"])
        antes = d["fallos"].get(n)
        if not antes or antes["clase"] != clase:
            antes = {"desde": hoy.isoformat(), "noches": 0}
        fallos[n] = {**antes, "url": a["url"], "titulo": a["titulo"], "autor": a.get("autor", ""), "clase": clase,
                     "detalle": detalle, "noches": antes["noches"] + 1, "visto": hoy.isoformat()}
    for n, f in d["fallos"].items():
        if n not in fallos:
            registrar(f"enlaces: ya no falla o ya no está: {f['titulo']}")
    d = {"ultima": hoy.isoformat(), "fallos": fallos}
    guardar(d)
    registrar(f"enlaces: {len(fallos)} sin abrirse" + "".join(
        f"\n  {f['noches']} noches, {f['detalle']}: {f['titulo']} · {f['url']}" for f in fallos.values()))
    return d


def leer_retirados() -> dict:
    try:
        return json.loads(RETIRADOS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def restaurado(n: str, f: dict, retirados: dict) -> bool:
    """¿Lo devolvió Juanjo sabiendo que estaba así? El fallo es el mismo si empezó a contarse a los pocos días de
    restaurarlo; si se abrió y ha vuelto a caer más tarde, es otro."""
    cuando = retirados.get(n, {}).get("restaurado")
    return bool(cuando) and date.fromisoformat(f["desde"]) <= date.fromisoformat(cuando[:10]) + timedelta(days=7)


def por_avisar(d: dict) -> list[str]:
    r = leer_retirados()
    return [n for n, f in d["fallos"].items() if f["noches"] >= NOCHES and not f.get("avisado") and not restaurado(n, f, r)]


def por_retirar(d: dict, hoy: date) -> list[str]:
    """Rotos, con el aviso mandado hace DIAS o más, y vistos caídos esta misma noche o la anterior: con datos viejos
    (la pasada parada, Gemini en duda) no se retira nada."""
    r = leer_retirados()
    return [n for n, f in d["fallos"].items() if f["clase"] == "roto" and f.get("avisado")
            and date.fromisoformat(f["avisado"]) + timedelta(days=DIAS) <= hoy
            and date.fromisoformat(f.get("visto", "2000-01-01")) >= hoy - timedelta(days=1) and not restaurado(n, f, r)]


# --- el botón de Juanjo --------------------------------------------------------------------------------------------

def clave(n: str) -> str:
    """Un resumen del enlace, que cabe en los 64 bytes de un botón (como en los avisos del ADR 0013)."""
    return hashlib.sha1(n.encode()).hexdigest()[:12]


def botones(retirados: list[tuple[str, str]]) -> dict:
    """[(enlace normalizado, título)]: un botón para devolver cada uno."""
    return {"inline_keyboard": [[{"text": f"Restaurar «{titulo[:40]}»", "callback_data": f"er:{clave(n)}"}]
                                for n, titulo in retirados]}
