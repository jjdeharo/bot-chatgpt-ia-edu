# SPDX-License-Identifier: AGPL-3.0-or-later
"""El sitio de cada recurso en el campus de Vibe Coding Educativo (ADR 0067).

El campus (`campus/` de Vibe-Coding-Educativo/app_edu) enseña el repositorio como una calle con un edificio por tema,
y en cada edificio, aulas con paredes de las que cuelgan los recursos. Qué cuelga en cada pared lo dice
`campus/clasificacion.json`:

    {"edificios": [{"id", "nombre", "zona", "color", "frase",
                    "aulas": [{"id", "nombre", "paredes": [{"rotulo", "apps": ["<clave>", …]}]}]}],
     "nombres": {"<clave>": "el nombre corto del cuadro, si no vale el que sale del título"},
     "sin_captura": {"<clave>": "pendiente" | "cuenta" | "revisada"}}

La clave de un recurso son las cifras de su fecha de alta, que no cambia nunca. Su captura es
`campus/capturas/<clave>.webp`, de 640 × 400; la tiene todo recurso colocado que no esté en «sin_captura».

Aquí hay dos trabajos, que hacen dos contenedores:

  colocar()        el bot, al dar de alta un recurso: Claude (el modelo de las fichas) elige su pared y su nombre
                   corto, y queda con la captura «pendiente». Coloca todo lo que encuentre sin colocar, también lo de un alta anterior
                   que fallara o lo que se añadiera a mano.
  poner_al_dia()   el semáforo de privacidad, que es quien tiene navegador: hace las capturas pendientes, cuando
                   el bot se lo pide y cada noche, y quita de la clasificación y de las capturas lo que ya no
                   está en el repositorio. Todo en un solo commit.

Si el campus no está publicado (no existe la clasificación), ninguno de los dos hace nada. Lo que no se llega a
colocar no se pierde: el campus lo enseña en un edificio de «Novedades» hasta que tenga sitio.

Solo usa la biblioteca estándar, salvo las capturas, que piden Playwright al hacerse.
"""
from __future__ import annotations

import asyncio
import base64
import json
import re
import time
import unicodedata
import urllib.error
import urllib.request
from urllib.parse import urlparse

import catalogo_datos as cd

RUTA = "campus/clasificacion.json"
CAPTURAS = "campus/capturas"
PENDIENTE, CUENTA = "pendiente", "cuenta"
TOPE_COLOCAR = 15      # más recursos sin colocar que estos no es un alta: algo se ha roto, y se mira a mano
MIN_CATALOGO = 100     # un catálogo vacío o a medias no puede borrar nada
ANCHO, ALTO = 640, 400
TOPE_S = 75            # segundos como mucho por captura
# Donde la aplicación solo se ve con una cuenta, la captura sería la de la puerta: se queda sin ella.
CON_CUENTA = ("accounts.google.com", "gemini.google.com", "aistudio.google.com", "ai.studio",
              "login.microsoftonline.com", "auth.openai.com")
AGENTE_NAVEGADOR = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/128.0.0.0 Safari/537.36")


def clave(fecha) -> str:
    return re.sub(r"\D", "", str(fecha or ""))


def llano(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", str(t or "")) if unicodedata.category(c) != "Mn").lower()


def nombre_corto(titulo: str) -> str:
    """El nombre que el campus saca del título cuando no hay otro (la misma regla que campus.js)."""
    t = re.sub(r"\s+", " ", str(titulo or "")).strip()
    for sep in (": ", " - ", " – ", " — ", " · ", " | ", " (", ". "):
        if t.find(sep) >= 4:
            t = t[:t.find(sep)]
            break
    return t if len(t) <= 46 else re.sub(r"\s+\S*$", "", t[:44]) + "…"


def a_texto(doc: dict) -> str:
    """Una línea por pared y por nombre, para que cada cambio se vea limpio en el historial."""
    j = lambda v: json.dumps(v, ensure_ascii=False)  # noqa: E731
    lineas = ["{", ' "edificios": [']
    edificios = doc.get("edificios", [])
    for i, e in enumerate(edificios):
        aulas = e.get("aulas", [])
        lineas.append("  {" + ", ".join(f"{j(k)}: {j(v)}" for k, v in e.items() if k != "aulas") + ', "aulas": [')
        for n, a in enumerate(aulas):
            lineas.append("   {" + ", ".join(f"{j(k)}: {j(v)}" for k, v in a.items() if k != "paredes")
                          + ', "paredes": [')
            lineas.append(",\n".join("    " + j(p) for p in a.get("paredes", [])))
            lineas.append("   ]}" + ("," if n < len(aulas) - 1 else ""))
        lineas.append("  ]}" + ("," if i < len(edificios) - 1 else ""))
    lineas.append(" ],")
    for k in ("nombres", "sin_captura"):
        d = doc.get(k) or {}
        lineas.append(f" {j(k)}: {{")
        if d:
            lineas.append(",\n".join(f"  {j(a)}: {j(b)}" for a, b in sorted(d.items())))
        lineas.append(" }" + ("," if k == "nombres" else ""))
    lineas.append("}")
    return "\n".join(lineas) + "\n"


# --- la clasificación, en GitHub ------------------------------------------------------------------------------------
def leer(ref: str | None = None) -> tuple[dict | None, str | None]:
    """La clasificación y su sha; (None, None) si el campus no está publicado."""
    try:
        _, _, cuerpo = cd._pedir("GET", f"/repos/{cd.REPO}/contents/{RUTA}?ref={ref or cd.RAMA}")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None, None
        raise
    info = json.loads(cuerpo)
    return json.loads(base64.b64decode(info["content"]).decode("utf-8")), info["sha"]


def cambiar(aplicar, intentos: int = 4):
    """Lee, aplica y guarda, como catalogo_datos.cambiar. «aplicar(doc)» devuelve (mensaje del commit, resultado);
    con mensaje None no hay nada que guardar. Sin campus publicado, devuelve None."""
    for n in range(intentos):
        doc, sha = leer()
        if doc is None:
            return None
        mensaje, resultado = aplicar(doc)
        if mensaje is None:
            return resultado
        cuerpo = {"message": mensaje, "content": base64.b64encode(a_texto(doc).encode()).decode(), "sha": sha,
                  "branch": cd.RAMA}
        try:
            cd._pedir("PUT", f"/repos/{cd.REPO}/contents/{RUTA}", cuerpo)
            return resultado
        except urllib.error.HTTPError as e:
            if e.code not in (409, 422):
                raise
            time.sleep(1 + n)
    raise RuntimeError("campus: no se ha podido guardar, otro escribía a la vez")


def paredes(doc: dict) -> dict[str, dict]:
    """Cada pared por su camino: «Edificio › Aula › Rótulo»."""
    return {f"{e['nombre']} › {a['nombre']} › {p['rotulo']}": p
            for e in doc.get("edificios", []) for a in e.get("aulas", []) for p in a.get("paredes", [])}


def colocados(doc: dict) -> set[str]:
    return {k for p in paredes(doc).values() for k in p.get("apps", [])}


def vivos() -> dict[str, dict]:
    """Los recursos del repositorio, por su clave."""
    doc, _ = cd.leer()
    return {clave(r.get("fecha")): r for r in doc.get("recursos", []) if clave(r.get("fecha")) and r.get("url")}


# --- la dirección de cada recurso en el campus, para el anuncio del bot -------------------------------------------------
WEB_LISTA = "https://vibe-coding-educativo.github.io/app_edu/"
WEB_CALLE = WEB_LISTA + "calle/"
PUBLICADOS = "https://vibe-coding-educativo.github.io/app_edu/datos/recursos.json"   # lo que ya sirve la web


def clave_de(url: str) -> str:
    """La clave del recurso del repositorio con ese enlace; vacía si no está."""
    n = cd.normalizar(url)
    return next((k for k, r in vivos().items() if cd.normalizar(r.get("url")) == n), "")


def base36(k: str) -> str:
    n, s = int(k), ""
    while n:
        n, r = divmod(n, 36)
        s = "0123456789abcdefghijklmnopqrstuvwxyz"[r] + s
    return s


def enlace_calle(k: str = "") -> str:
    """El recurso en la calle del campus: abre su ficha esté donde esté, también sin colocar. Sin clave, la calle."""
    return f"{WEB_CALLE}#{k}" if k else WEB_CALLE


def enlace_lista(k: str = "") -> str:
    """El recurso, solo, en el catálogo del repositorio (app_edu, ADR 0009: «solo», con las claves en base 36)."""
    return f"{WEB_LISTA}?solo={base36(k)}" if k else f"{WEB_LISTA}?vista=catalogo"


def publicados() -> set[str]:
    """Las claves de lo que la web ya sirve. Con ellas, los enlaces enseñan el recurso: la calle y la lista leen ese mismo
    archivo, y una alta se publica en uno o dos minutos (medido en diciembre de 2026: de 35 a 61 s)."""
    with urllib.request.urlopen(f"{PUBLICADOS}?t={int(time.time())}", timeout=15) as r:
        doc = json.load(r)
    return {clave(x.get("fecha")) for x in doc.get("recursos", [])} - {""}


# --- colocar: lo hace el bot, con Claude ------------------------------------------------------------------------------
SISTEMA = """\
Colocas un recurso educativo en el campus de Vibe Coding Educativo, que enseña un repositorio de aplicaciones \
hechas por docentes como una calle de edificios (los temas), con aulas (los apartados) y paredes (grupos de \
aplicaciones parecidas). Eliges la pared donde un docente esperaría encontrarlo.

Manda para qué sirve y la materia que trabaja, antes que su forma: un juego de fracciones va con las fracciones, \
no con los juegos, y un asistente de IA para repasar historia, con la historia. A los edificios generales (los de \
organizar la clase, jugar, crear materiales o inteligencia artificial) va lo que sirve para cualquier materia. \
Mira los ejemplos de cada pared para ver qué cuelga ya en ella.

«lugar» es una de las paredes de la lista, copiada tal cual.

«nombre» es el rótulo de su cuadro: cómo lo llamaría un docente al buscarlo, en el idioma del recurso y con 40 \
caracteres como mucho. Si el título tiene un nombre propio (FoQa, EdiCuaTeX, Bingo Mates), es ese, escrito como en \
el título y sin el subtítulo. Si el título es una descripción, se acorta a lo que trata, quitando la fórmula \
general del principio («Práctica interactiva de», «Simulador de», «Generador de», «Tutor IA:», «Explorador \
interactivo de»): «Práctica Interactiva: Monotonía de Funciones Exponenciales» es «Monotonía de funciones \
exponenciales». Con mayúscula solo en la primera palabra y en los nombres propios. No traduzcas ni añadas nada que \
no esté en el título o en la descripción."""


def plano(doc: dict, recursos: dict[str, dict]) -> str:
    lineas = []
    for e in doc.get("edificios", []):
        lineas.append(f"\nEdificio «{e['nombre']}»: {e.get('frase', '')}")
        for a in e.get("aulas", []):
            for p in a.get("paredes", []):
                ejemplos = [nombre_corto(recursos[k].get("titulo")) for k in p.get("apps", []) if k in recursos][:4]
                lineas.append(f"- {e['nombre']} › {a['nombre']} › {p['rotulo']}"
                              + (f" (cuelgan, entre otros: {'; '.join(ejemplos)})" if ejemplos else ""))
    return "\n".join(lineas).strip()


def esquema(doc: dict) -> dict:
    return {"type": "object", "additionalProperties": False, "required": ["lugar", "nombre"],
            "properties": {"lugar": {"type": "string", "enum": list(paredes(doc))}, "nombre": {"type": "string"}}}


def nombre_valido(nombre: str, titulo: str) -> str:
    """El nombre que propone Claude, si cabe en el cuadro; si no, cadena vacía y vale el que sale del título."""
    nombre = re.sub(r"\s+", " ", str(nombre or "")).strip().rstrip(".")
    if not 2 <= len(nombre) <= 46:
        return ""
    return "" if nombre == nombre_corto(titulo) else nombre


def elegir(pedir, r: dict, doc: dict, recursos: dict[str, dict]) -> tuple[str | None, str, float]:
    """La pared y el nombre corto de un recurso. «pedir(esquema, sistema, contenido)» devuelve (datos, coste)."""
    ficha = {k: r.get(k) for k in ("titulo", "descripcion", "tipo", "niveles", "areas", "palabras_clave", "plataforma")}
    contenido = (f"Las paredes del campus:\n{plano(doc, recursos)}\n\n"
                 f"El recurso que hay que colocar:\n{json.dumps(ficha, ensure_ascii=False)}")
    datos, usd = pedir(esquema(doc), SISTEMA, contenido)
    lugar = datos.get("lugar")
    return (lugar if lugar in paredes(doc) else None), nombre_valido(datos.get("nombre"), r.get("titulo")), usd


def colocar(pedir, registrar=print) -> tuple[list[str], float]:
    """Pone en su pared todo recurso del repositorio que no tenga sitio. Devuelve sus títulos y lo gastado."""
    doc, _ = leer()
    if doc is None:
        return [], 0.0
    recursos = vivos()
    faltan = [k for k in recursos if k not in colocados(doc)]
    if not faltan:
        return [], 0.0
    if len(faltan) > TOPE_COLOCAR:
        registrar(f"campus: {len(faltan)} recursos sin colocar son demasiados para un alta; no se toca nada")
        return [], 0.0
    elegidos, gasto = {}, 0.0
    for k in faltan:
        try:
            lugar, nombre, usd = elegir(pedir, recursos[k], doc, recursos)
        except Exception as error:  # noqa: BLE001 — se queda en «Novedades» y se intenta con el alta siguiente
            registrar(f"campus: no se ha podido colocar «{recursos[k].get('titulo')}»: {type(error).__name__}: {error}")
            continue
        gasto += usd
        if lugar:
            elegidos[k] = (lugar, nombre)
        else:
            registrar(f"campus: Claude no ha dado una pared válida para «{recursos[k].get('titulo')}»")
    if not elegidos:
        return [], gasto

    def aplicar(doc):
        sitios, ya, puestos = paredes(doc), colocados(doc), []
        for k, (lugar, nombre) in elegidos.items():
            if k in ya or lugar not in sitios:
                continue
            sitios[lugar].setdefault("apps", []).append(k)
            if nombre:
                doc.setdefault("nombres", {})[k] = nombre
            doc.setdefault("sin_captura", {})[k] = PENDIENTE
            puestos.append(k)
        if not puestos:
            return None, []
        if len(puestos) == 1:
            lugar = elegidos[puestos[0]][0].rsplit(" › ", 1)[0]
            return f"Campus: «{recursos[puestos[0]].get('titulo')}», a {lugar}", puestos
        return f"Campus: {len(puestos)} recursos colocados", puestos

    puestos = cambiar(aplicar) or []
    for k in puestos:
        registrar(f"campus: «{recursos[k].get('titulo')}» → {elegidos[k][0]}")
    return [recursos[k].get("titulo", "") for k in puestos], gasto


def repetir_captura(url: str) -> bool:
    """El recurso ha cambiado de enlace: su captura ya no vale y hay que hacerla otra vez."""
    k = next((k for k, r in vivos().items() if cd.normalizar(r.get("url")) == cd.normalizar(url)), None)

    def aplicar(doc):
        if not k or k not in colocados(doc) or doc.get("sin_captura", {}).get(k) == PENDIENTE:
            return None, False
        doc.setdefault("sin_captura", {})[k] = PENDIENTE
        return "Campus: captura por repetir, el recurso ha cambiado de enlace", True

    return bool(cambiar(aplicar))


# --- capturas y limpieza: lo hace el semáforo, que tiene navegador ----------------------------------------------------
def _git(metodo: str, ruta: str, cuerpo: dict | None = None) -> dict:
    _, _, r = cd._pedir(metodo, f"/repos/{cd.REPO}/git/{ruta}", cuerpo)
    return json.loads(r)


def _capturas_en(arbol: str) -> set[str]:
    """Las claves que tienen captura en un árbol del repositorio."""
    for parte in CAPTURAS.split("/"):
        arbol = next((x["sha"] for x in _git("GET", f"trees/{arbol}")["tree"]
                      if x["path"] == parte and x["type"] == "tree"), None)
        if not arbol:
            return set()
    return {x["path"][:-5] for x in _git("GET", f"trees/{arbol}")["tree"] if x["path"].endswith(".webp")}


def poner_al_dia(capturar, registrar=print, intentos: int = 4) -> dict:
    """Hace las capturas pendientes y quita lo que ya no está en el repositorio, en un solo commit.
    «capturar([(clave, enlace)])» devuelve ({clave: imagen webp}, {clave: motivo por el que no tendrá})."""
    doc, _ = leer()
    if doc is None:
        return {}
    recursos = vivos()
    if len(recursos) < MIN_CATALOGO:
        raise RuntimeError(f"campus: el catálogo solo trae {len(recursos)} recursos")
    puestos, sin = colocados(doc), doc.get("sin_captura", {})
    piden = [(k, recursos[k]["url"]) for k in puestos if k in recursos and sin.get(k) == PENDIENTE]
    hechas, motivos = capturar(piden) if piden else ({}, {})
    blobs = {k: _git("POST", "blobs", {"content": base64.b64encode(v).decode(), "encoding": "base64"})["sha"]
             for k, v in hechas.items()}
    for n in range(intentos):
        cabeza = _git("GET", f"ref/heads/{cd.RAMA}")["object"]["sha"]
        arbol = _git("GET", f"commits/{cabeza}")["tree"]["sha"]
        doc, _ = leer(cabeza)
        if doc is None:
            return {}
        recursos = vivos()
        if len(recursos) < MIN_CATALOGO:
            raise RuntimeError(f"campus: el catálogo solo trae {len(recursos)} recursos")
        bajas = colocados(doc) - set(recursos)
        for p in paredes(doc).values():
            p["apps"] = [k for k in p.get("apps", []) if k in recursos]
        puestos = colocados(doc)
        for campo in ("nombres", "sin_captura"):
            doc[campo] = {k: v for k, v in (doc.get(campo) or {}).items() if k in puestos}
        nuevas = [k for k in blobs if k in puestos]
        for k in nuevas:
            doc["sin_captura"].pop(k, None)
        sin_ella = [k for k, m in motivos.items() if doc["sin_captura"].get(k) == PENDIENTE and m]
        for k in sin_ella:
            doc["sin_captura"][k] = motivos[k]
        sobran = _capturas_en(arbol) - puestos
        if not (bajas or nuevas or sin_ella or sobran):
            return {}
        entradas = [{"path": f"{CAPTURAS}/{k}.webp", "mode": "100644", "type": "blob", "sha": blobs[k]} for k in nuevas]
        entradas += [{"path": f"{CAPTURAS}/{k}.webp", "mode": "100644", "type": "blob", "sha": None} for k in sobran]
        entradas.append({"path": RUTA, "mode": "100644", "type": "blob", "content": a_texto(doc)})
        partes = [f"{len(nuevas)} captura{'s' if len(nuevas) != 1 else ''}" if nuevas else "",
                  f"{len(sin_ella)} sin captura" if sin_ella else "",
                  f"{len(bajas | sobran)} baja{'s' if len(bajas | sobran) != 1 else ''}" if bajas or sobran else ""]
        mensaje = "Campus: " + ", ".join(x for x in partes if x)
        nuevo = _git("POST", "trees", {"base_tree": arbol, "tree": entradas})["sha"]
        commit = _git("POST", "commits", {"message": mensaje, "tree": nuevo, "parents": [cabeza]})["sha"]
        try:
            _git("PATCH", f"refs/heads/{cd.RAMA}", {"sha": commit})
        except urllib.error.HTTPError as e:
            if e.code not in (409, 422):  # otro ha escrito entretanto: se vuelve a empezar sobre lo nuevo
                raise
            time.sleep(1 + n)
            continue
        registrar(mensaje.lower())
        return {"capturas": len(nuevas), "sin_captura": len(sin_ella), "bajas": len(bajas | sobran),
                "pendientes": len(piden) - len(nuevas) - len(sin_ella)}
    raise RuntimeError("campus: no se ha podido guardar, otro escribía a la vez")


A_WEBP = """async ([src, ancho, alto]) => {
  const i = new Image(); i.src = src; await i.decode();
  const c = document.createElement('canvas'); c.width = ancho; c.height = alto;
  const x = c.getContext('2d'); x.imageSmoothingQuality = 'high'; x.drawImage(i, 0, 0, ancho, alto);
  return c.toDataURL('image/webp', 0.8);
}"""


async def _una(browser, url: str) -> tuple[bytes | None, str]:
    """La captura de una aplicación, o el motivo por el que no tendrá. Sin ninguna de las dos, sigue pendiente."""
    from semaforo_auditar import host_publico, url_publica, version_web

    if not url_publica(url):
        return None, ""
    contexto = await browser.new_context(viewport={"width": 1024, "height": 640}, locale="es-ES",
                                         color_scheme="light", user_agent=AGENTE_NAVEGADOR,
                                         ignore_https_errors=True)
    try:
        async def guardia(route):  # como en el semáforo: nada de entrar en la red de casa
            u = route.request.url
            if u.startswith(("data:", "blob:")) or await asyncio.to_thread(host_publico, urlparse(u).hostname or ""):
                return await route.continue_()
            await route.abort()

        await contexto.route("**/*", guardia)
        pagina = await contexto.new_page()
        web = await asyncio.to_thread(version_web, url)
        resp = await pagina.goto(web if web and url_publica(web) else url, wait_until="domcontentloaded",
                                 timeout=25000)
        for estado, tope in (("load", 15000), ("networkidle", 8000)):
            try:
                await pagina.wait_for_load_state(estado, timeout=tope)
            except Exception:  # noqa: BLE001 — hay páginas que no terminan nunca: vale lo que se vea
                pass
        await pagina.wait_for_timeout(1500)
        if (urlparse(pagina.url).hostname or "").lower() in CON_CUENTA:
            return None, CUENTA
        if resp is None or resp.status >= 400:
            return None, ""
        foto = await pagina.screenshot(type="jpeg", quality=85)
        lienzo = await contexto.new_page()
        datos = await lienzo.evaluate(A_WEBP, ["data:image/jpeg;base64," + base64.b64encode(foto).decode(),
                                               ANCHO, ALTO])
        return base64.b64decode(datos.split(",", 1)[1]), ""
    finally:
        await contexto.close()


async def capturas(pares: list[tuple[str, str]], concurrencia: int = 2, registrar=print):
    """Abre cada enlace y le hace su captura: ({clave: webp}, {clave: motivo})."""
    from playwright.async_api import async_playwright

    hechas, motivos, turno = {}, {}, asyncio.Semaphore(concurrencia)

    async def una(browser, k, url):
        async with turno:
            try:
                imagen, motivo = await asyncio.wait_for(_una(browser, url), TOPE_S)
            except Exception as error:  # noqa: BLE001 — sigue pendiente; la noche siguiente, otra vez
                registrar(f"campus: sin captura de {url}: {type(error).__name__}: {str(error)[:120]}")
                return
        if imagen:
            hechas[k] = imagen
        elif motivo:
            motivos[k] = motivo

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        try:
            await asyncio.gather(*(una(browser, k, url) for k, url in pares))
        finally:
            await browser.close()
    return hechas, motivos
