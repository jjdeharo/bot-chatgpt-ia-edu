# SPDX-License-Identifier: AGPL-3.0-or-later
"""Aviso diario de «Tiza y Algoritmo» en los grupos (ADR 0025).

El diario deja cada noche en datos/diario/<fecha>.json los avisos del día, ya redactados y
repasados, uno por grupo. El bot los publica a las 7:00 de Madrid en el tema General de cada grupo,
con la vista previa del enlace (la portada del diario). Sin IA: el texto llega hecho.

Desde el 04-11-2026 (ADR 0029) cada aviso trae su saludo y dos o tres puntos, y el archivo, la
cabecera del número: {"fecha", "titulo", "fecha_texto", "url", "avisos": {"chatgpt": {"saludo":
"…", "puntos": ["…"], "url": "…"}, …}}. Desde el 07-11-2026 cada aviso puede traer su propio
enlace (la página de entrada de su grupo, con su imagen); si no, vale el de la cabecera. El bot monta el mensaje: el número en negrita, la fecha, el saludo,
los puntos con su marca y el enlace, con la imagen del número grande y encima del texto. Un aviso
que sea solo texto (el formato anterior) se publica tal cual.

Desde el 14-11-2026 (ADR 0037), si el archivo trae «imagen» (la captura de la portada del número, de la cabecera
a la viñeta), esa es la imagen grande del aviso, la misma en los tres grupos. Como el diario la sube a la web
pocos minutos antes, el bot comprueba que ya está; si no, espera hasta ESPERA_IMAGEN y después publica con la
de la página del grupo, como antes.

Desde el 27-11-2026 (ADR 0054), el aviso sale en dos mensajes: primero la portada, como vista previa grande del
enlace de su grupo y sin sonido, y después el texto, sin vista previa. En un solo mensaje, Telegram estrechaba el texto
al ancho de la portada, que es alta. Solo suena el segundo, así que cada miembro recibe un aviso, no dos.

Lo publicado se apunta grupo a grupo en datos/diario/<fecha>.publicado.json, para no repetir
un grupo si otro falló, con el número de cada mensaje enviado: si el texto falla tras la portada, en la vuelta
siguiente sale solo lo que faltaba, y un aviso ya enviado se corrige con editMessageText sobre esos números (el texto,
con rich_message: desde el 29-11-2026 sale como mensaje enriquecido, ADR 0055, con los puntos en una lista de verdad;
si Telegram lo rechaza, sale como antes). Si el bot estaba parado, publica dentro de la VENTANA; después, ese día
se queda sin aviso (mejor nada que un «buenos días» a media tarde)."""
import html
import json
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

MADRID = ZoneInfo("Europe/Madrid")
HORA = time(7, 0)
VENTANA = timedelta(hours=5)
ESPERA_IMAGEN = timedelta(minutes=20)   # lo que se espera a que la portada esté en la web
CARPETA = Path(__file__).resolve().parent.parent / "datos" / "diario"
PORTADA = "https://diarioiaeducativa.github.io/"   # si el archivo no trae la cabecera del número


def hoy_local(ahora: datetime | None = None) -> tuple[date, datetime]:
    local = (ahora or datetime.now(timezone.utc)).astimezone(MADRID)
    return local.date(), local


def imagen_disponible(url: str) -> bool:
    """Si la imagen ya se puede descargar: Telegram hace la vista previa al enviar, y sin ella no hay imagen."""
    import urllib.request
    try:
        pet = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "BotIAEducativa"})
        with urllib.request.urlopen(pet, timeout=10) as r:
            return r.status == 200 and r.headers.get("Content-Type", "").startswith("image/")
    except Exception:  # noqa: BLE001 — cualquier fallo es «todavía no»
        return False


def mensaje(datos: dict, aviso, con_imagen: bool = True) -> list[dict] | None:
    """Los mensajes de un aviso, en orden (los parámetros de cada sendMessage), o None si no hay nada que publicar.
    Primero la portada: el enlace de su grupo con la vista previa grande, sin sonido; con `con_imagen`, la vista previa
    es la portada del número («imagen»), si el archivo la trae, y si no, la página del enlace. Después el texto."""
    if isinstance(aviso, str):   # el formato anterior: texto hecho, con su enlace al final
        return [{"text": aviso}] if aviso.strip() else None
    if not isinstance(aviso, dict):
        return None
    puntos = [p.strip() for p in aviso.get("puntos") or [] if isinstance(p, str) and p.strip()]
    saludo = (aviso.get("saludo") or "").strip()
    url = (aviso.get("url") or datos.get("url") or "").strip() or PORTADA   # el de su grupo, si lo trae
    if not puntos:
        return None
    e = lambda t: html.escape(t, quote=False)  # noqa: E731
    lineas = []
    if datos.get("titulo"):
        lineas.append(f"<b>{e(datos['titulo'])}</b>")
    if datos.get("fecha_texto"):
        lineas.append(e(datos["fecha_texto"]))
    if saludo:
        lineas += ["", e(saludo)]
    lineas += [""] + [f"• {e(p)}" for p in puntos] + ["", f"👉 {e(url)}"]
    imagen = (datos.get("imagen") or "").strip() if con_imagen else ""
    portada = {"text": url, "disable_notification": True,
               "link_preview_options": {"url": imagen or url, "prefer_large_media": True, "show_above_text": True}}
    texto = {"text": "\n".join(lineas).strip(), "parse_mode": "HTML", "link_preview_options": {"is_disabled": True},
             RICO: rico(datos, saludo, puntos, url)}
    return [portada, texto]


RICO = "_rico"   # el mismo texto como mensaje enriquecido (ADR 0055); no es un parámetro de sendMessage


def rico(datos: dict, saludo: str, puntos: list[str], url: str) -> str:
    """El texto del aviso en el HTML de los mensajes enriquecidos (Bot API 10.1): los puntos, en una lista de verdad.
    Todo va dentro de bloques (<p>, <ul>), porque fuera de ellos Telegram interpreta también Markdown."""
    e = lambda t: html.escape(t, quote=False)  # noqa: E731
    # La primera línea, resaltada (Juanjo, 29-11-2026): los mensajes enriquecidos no admiten color; <mark> lo pone la app
    cabecera = "<br>".join(x for x in ([f"<mark><b>{e(datos['titulo'])}</b></mark>"] if datos.get("titulo") else [])
                           + ([e(datos["fecha_texto"])] if datos.get("fecha_texto") else []))
    # Una línea en blanco tras la cabecera (Juanjo, 29-11-2026): un <p> vacío lo descarta Telegram, y entre párrafos no
    # deja hueco; dos <br> al final, sí
    partes = [f"<p>{cabecera}<br><br></p>"] if cabecera else []
    if saludo:
        partes.append(f"<p>{e(saludo)}</p>")
    partes.append("<ul>" + "".join(f"<li>{e(p)}</li>" for p in puntos) + "</ul>")
    partes.append(f"<p>👉 {e(url)}</p>")
    return "".join(partes)


def enviar(tg, chat_id, partes: dict):
    """Un mensaje del aviso. Si trae su versión enriquecida, va así; si Telegram la rechaza, sale como antes."""
    partes = dict(partes)
    html_rico = partes.pop(RICO, None)
    if html_rico:
        extra = {k: partes[k] for k in ("disable_notification",) if k in partes}
        r = tg("sendRichMessage", chat_id=chat_id, rich_message={"html": html_rico, "skip_entity_detection": False},
               **extra)
        if r is not None:
            return r
    return tg("sendMessage", chat_id=chat_id, **partes)


def leer(dia: date, carpeta: Path = CARPETA) -> dict:
    try:
        datos = json.loads((carpeta / f"{dia.isoformat()}.json").read_text())
    except (OSError, ValueError):
        return {}
    return datos if datos.get("fecha") == dia.isoformat() else {}


def avisos(dia: date, carpeta: Path = CARPETA, con_imagen: bool = True) -> dict[str, list[dict]]:
    """Los avisos del día, ya montados: grupo → los parámetros de cada sendMessage, en orden."""
    try:
        datos = json.loads((carpeta / f"{dia.isoformat()}.json").read_text())
    except (OSError, ValueError):
        return {}
    if datos.get("fecha") != dia.isoformat():
        return {}
    montados = {g: mensaje(datos, a, con_imagen) for g, a in (datos.get("avisos") or {}).items()}
    return {g: m for g, m in montados.items() if m}


def _estado(dia: date, carpeta: Path) -> dict:
    try:
        return json.loads((carpeta / f"{dia.isoformat()}.publicado.json").read_text())
    except (OSError, ValueError):
        return {}


def publicados(dia: date, carpeta: Path = CARPETA) -> set[str]:
    return set(_estado(dia, carpeta).get("grupos", []))


def enviados(dia: date, grupo: str, carpeta: Path = CARPETA) -> list[int]:
    """Los números de los mensajes ya enviados de un aviso, en orden."""
    return list((_estado(dia, carpeta).get("mensajes") or {}).get(grupo, []))


def pendientes(ahora: datetime | None = None, activos=None, carpeta: Path = CARPETA,
               disponible=imagen_disponible) -> tuple[date, dict[str, list[dict]]]:
    """El día y los avisos que toca publicar ahora (vacío si no toca, o si aún se espera a la portada)."""
    dia, local = hoy_local(ahora)
    salida = datetime.combine(dia, HORA, tzinfo=MADRID)
    if not (salida <= local < salida + VENTANA):
        return dia, {}
    hechos = publicados(dia, carpeta)
    imagen = (leer(dia, carpeta).get("imagen") or "").strip()
    con_imagen = bool(imagen) and disponible(imagen)
    if imagen and not con_imagen and local < salida + ESPERA_IMAGEN:
        return dia, {}   # la portada aún no está en la web: se vuelve a mirar en la vuelta siguiente
    lista = {g: t for g, t in avisos(dia, carpeta, con_imagen).items()
             if g not in hechos and (activos is None or g in activos)}
    return dia, lista


def _guardar(dia: date, estado: dict, carpeta: Path) -> None:
    carpeta.mkdir(parents=True, exist_ok=True)
    estado["momento"] = datetime.now(timezone.utc).isoformat()
    (carpeta / f"{dia.isoformat()}.publicado.json").write_text(json.dumps(estado))


def apuntar(dia: date, grupo: str, carpeta: Path = CARPETA) -> None:
    estado = _estado(dia, carpeta)
    estado["grupos"] = sorted(set(estado.get("grupos", [])) | {grupo})
    _guardar(dia, estado, carpeta)


def apuntar_mensaje(dia: date, grupo: str, mensaje_id, carpeta: Path = CARPETA) -> None:
    estado = _estado(dia, carpeta)
    estado.setdefault("mensajes", {}).setdefault(grupo, []).append(mensaje_id)
    _guardar(dia, estado, carpeta)


def publicar(tg, dia: date, lista: dict[str, list[dict]], carpeta: Path = CARPETA) -> list[str]:
    """Publica cada aviso en el tema General de su grupo, mensaje a mensaje, y devuelve los grupos donde ha salido
    entero. Si uno falla, el resto de ese grupo espera a la vuelta siguiente, que sigue por el que faltaba."""
    import grupos
    hechos = []
    for clave, mensajes in lista.items():
        g = grupos.TODOS.get(clave)
        if not g:
            continue
        for partes in mensajes[len(enviados(dia, clave, carpeta)):]:
            r = enviar(tg, g.id, partes)
            if r is None:
                break
            apuntar_mensaje(dia, clave, r.get("message_id") if isinstance(r, dict) else None, carpeta)
        else:
            apuntar(dia, clave, carpeta)
            hechos.append(clave)
    return hechos


# --- Aviso privado a quien sale en el número (ADR 0036 del bot; ADR 0052 del diario) -------------------
# El diario añade al archivo del día una lista «personas»: el id de Telegram de quien ha aportado algo que sale
# en el número y las piezas que lo cuentan, con su titular y su enlace en cada idioma. El bot le escribe por
# privado, en su idioma si lo sabe, un solo mensaje con todas sus piezas y un botón para no recibirlos más.
# Telegram solo deja escribir a quien ya ha hablado con el bot: si no se puede, se apunta y no se insiste.
SIN_AVISOS = CARPETA.parent / "diario-sin-avisos.json"
BOTON_NO = "dno"


def sin_avisos() -> set[int]:
    try:
        return {int(x) for x in json.loads(SIN_AVISOS.read_text())}
    except (OSError, ValueError, TypeError):
        return set()


def no_avisar_mas(uid: int) -> None:
    ids = sorted(sin_avisos() | {uid})
    tmp = SIN_AVISOS.with_suffix(".tmp")
    tmp.write_text(json.dumps(ids))
    tmp.replace(SIN_AVISOS)


def personas_hechas(dia: date, carpeta: Path = CARPETA) -> set[int]:
    try:
        return {int(x) for x in json.loads((carpeta / f"{dia.isoformat()}.privados.json").read_text())}
    except (OSError, ValueError, TypeError):
        return set()


def apuntar_persona(dia: date, uid: int, carpeta: Path = CARPETA) -> None:
    hechas = sorted(personas_hechas(dia, carpeta) | {uid})
    (carpeta / f"{dia.isoformat()}.privados.json").write_text(json.dumps(hechas))


def personas_pendientes(ahora: datetime | None = None, carpeta: Path = CARPETA) -> tuple[date, list[dict]]:
    """Las personas a las que toca escribir ahora: dentro de la ventana, sin las ya hechas ni las que no quieren."""
    dia, local = hoy_local(ahora)
    salida = datetime.combine(dia, HORA, tzinfo=MADRID)
    if not (salida <= local < salida + VENTANA):
        return dia, []
    try:
        datos = json.loads((carpeta / f"{dia.isoformat()}.json").read_text())
    except (OSError, ValueError):
        return dia, []
    if datos.get("fecha") != dia.isoformat():
        return dia, []
    fuera = personas_hechas(dia, carpeta) | sin_avisos()
    lista = [p for p in datos.get("personas") or [] if isinstance(p, dict) and isinstance(p.get("id"), int)
             and p["id"] not in fuera and p.get("piezas")]
    return dia, lista


def mensaje_persona(persona: dict, lengua: str, cabecera: str, boton: str) -> dict | None:
    """Los parámetros de sendMessage: la frase, y cada pieza con su titular y su enlace en ese idioma."""
    e = lambda t: html.escape(t, quote=False)  # noqa: E731
    bloques = []
    for pieza in persona.get("piezas") or []:
        v = pieza.get(lengua) or pieza.get("es") or {}
        if v.get("url"):
            # El titular en negrita, no entre comillas (Juanjo, 29-11-2026)
            bloques.append(f"<b>{e(v.get('titular', '').strip())}</b>\n{e(v['url'])}")
    if not bloques:
        return None
    primera = (persona["piezas"][0].get(lengua) or persona["piezas"][0].get("es"))["url"]
    return {"text": e(cabecera) + "\n\n" + "\n\n".join(bloques), "parse_mode": "HTML",
            "link_preview_options": {"url": primera, "prefer_large_media": True},
            "reply_markup": {"inline_keyboard": [[{"text": boton, "callback_data": BOTON_NO}]]}}


def avisar_personas(tg, dia: date, lista: list[dict], lengua_de, texto, carpeta: Path = CARPETA) -> tuple[int, int]:
    """Escribe a cada persona y la apunta, haya salido o no (no se insiste). Devuelve (enviados, fallidos)."""
    bien = mal = 0
    for p in lista:
        lengua = lengua_de(p["id"])
        # Saluda por su nombre de pila, el que tenga ahora en Telegram (Juanjo, 13-11-2026); sin él, sin nombre
        nombre = ((tg("getChat", chat_id=p["id"]) or {}).get("first_name") or "").strip()
        saludo = texto(lengua, "diario_saludo", nombre=nombre) if nombre else texto(lengua, "diario_saludo_sin")
        partes = mensaje_persona(p, lengua, f"{saludo} {texto(lengua, 'diario_tuyo')}", texto(lengua, "diario_no_mas"))
        apuntar_persona(dia, p["id"], carpeta)
        if partes and tg("sendMessage", chat_id=p["id"], **partes) is not None:
            bien += 1
        else:
            mal += 1
    return bien, mal


# --- El informe del día para Juanjo (ADR 0040 del bot; ADR 0069 del diario) -----------------------------------------
# El diario deja en datos/diario/<fecha>.informe.txt, en cuanto ha salido todo, un informe en texto: qué se ha publicado,
# si se usó la reserva, a quién se escribió y qué ha fallado. El bot se lo manda a Juanjo por privado, una vez, y deja
# al lado <fecha>.informe-enviado para no repetirlo. Un informe vuelto a dejar (corregido) se manda otra vez.

def informes_pendientes(carpeta: Path = CARPETA) -> list[Path]:
    """Los informes que aún no se han mandado, o que se han vuelto a dejar después de mandarlos."""
    out = []
    for f in sorted(carpeta.glob("*.informe.txt")):
        hecho = f.with_name(f.name.replace(".informe.txt", ".informe-enviado"))
        if not hecho.exists() or hecho.stat().st_mtime < f.stat().st_mtime:
            out.append(f)
    return out


def marcar_informe(f: Path) -> None:
    f.with_name(f.name.replace(".informe.txt", ".informe-enviado")).write_text(
        datetime.now(timezone.utc).isoformat() + "\n")

