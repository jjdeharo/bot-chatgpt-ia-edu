#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""El gorro de Papá Noel en las vacaciones de Navidad (ADR 0051).

Desde el 21 de diciembre a las 6:50 (el último día de clase en Cataluña, a la hora en que sale el diario) hasta el
8 de enero a las 6:50 (vuelven las clases), el Bot de IA Educativa y Karla bot llevan su foto con gorro, y los grupos de `GRUPOS` la suya; el 8 de enero vuelven las de
siempre. Lo lanza cada pasada de `nas/bucle.sh`: compara lo que toca con lo que dejó la última vez
(`datos/navidad-estado.json`, foto por foto) y solo hace algo al cambiar, así que no repite ni vuelve a subir fotos. Si una foto falla,
no apunta su cambio y la reintenta en la pasada siguiente; a Juanjo le escribe el bot por privado lo que ha
cambiado y, una vez al día como mucho, lo que no ha ido.

Las fotos de los bots, con su API (`setMyProfilePhoto`); las de los grupos, con la cuenta de Juanjo, como las
cambiaba él a mano otros años (el bot no tiene en esos grupos el permiso de cambiar la información).
Sin el archivo de estado (la primera vez), apunta lo que toca sin cambiar nada fuera de Navidad.

    python navidad.py            # lo que toque hoy
    python navidad.py --fecha 2026-12-21T06:50 --simular   # qué haría ese día y a esa hora, sin tocar nada
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import urllib.parse
import urllib.request
import uuid
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
IMAGEN = RAIZ / "imagen"
NAVIDAD_IMG = IMAGEN / "navidad"
ESTADO = RAIZ / "datos" / "navidad-estado.json"
# A la hora en que sale el diario, que pone el gorro a Tiza y Algoritmo en el mismo número (Juanjo, 01-12-2026: «haz
# que todos los gorros se pongan a la misma hora del diario»; antes, del 22-12 al 6-1 por días)
DESDE = "12-21 06:50"   # el último día de clase en Cataluña
HASTA = "01-08 06:50"   # vuelven las clases: desde aquí, la foto de siempre

JUANJO = int(os.environ.get("JUANJO") or 0)
BOT_CRED = Path(os.environ.get("BOT_CRED", Path.home() / ".config/credenciales/bot-chatgpt-ia-edu.json"))
KARLA_CRED = Path(os.environ.get("KARLA_CRED", BOT_CRED.with_name("karla-bot.json")))

# (nombre, credenciales, foto con gorro, foto de siempre)
BOTS = [
    ("Bot de IA Educativa", BOT_CRED, NAVIDAD_IMG / "avatar-navidad.jpg", IMAGEN / "avatar.jpg"),
    ("Karla bot", KARLA_CRED, NAVIDAD_IMG / "karla-navidad.jpg", RAIZ / "docs" / "imagenes" / "karla-avatar.jpg"),
]
# (nombre, alias, foto con gorro, foto de siempre). EduMedia-IAG, aprobado por Raül Torres el 01-12-2026.
GRUPOS = [
    ("ChatGPT-IA-edu", "ChatGPTedu", NAVIDAD_IMG / "grupo-chatgptedu-navidad.jpg", NAVIDAD_IMG / "grupo-chatgptedu.jpg"),
    ("Vibe Coding Educativo", "vceduca", NAVIDAD_IMG / "grupo-vceduca-navidad.jpg", NAVIDAD_IMG / "grupo-vceduca.jpg"),
    ("EduMedia-IAG", "EduMediaIAG", NAVIDAD_IMG / "grupo-edumediaiag-navidad.jpg", NAVIDAD_IMG / "grupo-edumediaiag.jpg"),
]


def es_navidad(d: datetime) -> bool:
    md = d.strftime("%m-%d %H:%M")
    return md >= DESDE or md < HASTA


# Quien lo lleva antes que los demás: desde esa hora hasta que se quita a todos (el 8 de enero siguiente a las 6:50).
# Karla, desde que Juanjo lo pidió (01-12-2026: «ponle el gorrito ya a karla en telegram»).
# Todos los demás, desde el primer balance del año en el diario (Juanjo, 13-12-2026: «como hoy empiezan los especiales
# pon el espumillon y los gorros de papa noel en el diario hoy, también en los grupos»).
_BALANCE_2026 = datetime(2026, 12, 13, 8, 0)
ADELANTOS = {"Karla bot": datetime(2026, 12, 1, 21, 40), "Bot de IA Educativa": _BALANCE_2026,
             "ChatGPT-IA-edu": _BALANCE_2026, "Vibe Coding Educativo": _BALANCE_2026, "EduMedia-IAG": _BALANCE_2026}


def lleva_gorro(nombre: str, d: datetime) -> bool:
    a = ADELANTOS.get(nombre)
    if a and a <= d:
        mes, dia = (int(x) for x in HASTA.split()[0].split("-"))
        hh, mm = (int(x) for x in HASTA.split()[1].split(":"))
        fin = datetime(a.year + (1 if (a.month, a.day) >= (mes, dia) else 0), mes, dia, hh, mm)
        if d < fin:
            return True
    return es_navidad(d)


def api(token: str, metodo: str, campos: dict, archivos: dict[str, Path] | None = None) -> dict:
    """Una llamada a la API de bots; con archivos, en multipart/form-data."""
    url = f"https://api.telegram.org/bot{token}/{metodo}"
    if not archivos:
        datos = urllib.parse.urlencode(campos).encode()
        req = urllib.request.Request(url, datos)
    else:
        lim = uuid.uuid4().hex
        partes = []
        for k, v in campos.items():
            partes.append(f'--{lim}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
        for k, ruta in archivos.items():
            partes.append(f'--{lim}\r\nContent-Disposition: form-data; name="{k}"; filename="{ruta.name}"\r\n'
                          f'Content-Type: image/jpeg\r\n\r\n'.encode() + ruta.read_bytes() + b"\r\n")
        partes.append(f"--{lim}--\r\n".encode())
        req = urllib.request.Request(url, b"".join(partes), {"Content-Type": f"multipart/form-data; boundary={lim}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        res = json.load(r)
    if not res.get("ok"):
        raise RuntimeError(res.get("description") or metodo)
    return res


def foto_bot(cred: Path, foto: Path) -> None:
    token = json.loads(cred.read_text())["token"]
    api(token, "setMyProfilePhoto", {"photo": json.dumps({"type": "static", "photo": "attach://foto"})}, {"foto": foto})


async def fotos_grupos(cambios: list[tuple[str, Path]]) -> list[str]:
    """Con la cuenta de Juanjo (la misma sesión que `exportar.py`). Devuelve los fallos."""
    from exportar import cliente_telegram
    from telethon import functions, types
    fallos = []
    cliente = cliente_telegram()
    await cliente.start()
    try:
        for alias, foto in cambios:
            try:
                subida = await cliente.upload_file(str(foto))
                await cliente(functions.channels.EditPhotoRequest(alias, types.InputChatUploadedPhoto(file=subida)))
            except Exception as e:  # noqa: BLE001 — se apunta y se sigue con los demás
                fallos.append(f"{alias}: {type(e).__name__}: {e}")
    finally:
        await cliente.disconnect()
    return fallos


def avisar(texto: str) -> None:
    if not JUANJO:
        print(texto)
        return
    token = json.loads(BOT_CRED.read_text())["token"]
    api(token, "sendMessage", {"chat_id": JUANJO, "text": texto})


def leer_estado() -> dict:
    try:
        return json.loads(ESTADO.read_text())
    except (OSError, ValueError):
        return {}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fecha", help="AAAA-MM-DD o AAAA-MM-DDTHH:MM (por defecto, ahora)")
    ap.add_argument("--simular", action="store_true", help="dice qué haría, sin tocar nada")
    a = ap.parse_args()
    ahora = datetime.fromisoformat(a.fecha) if a.fecha else datetime.now()
    hoy = ahora.date()
    estado = leer_estado()   # {nombre: "puesto"|"quitado", "aviso": fecha del último aviso de fallo}
    nombres = [b[0] for b in BOTS] + [g[0] for g in GRUPOS]
    tocan = {n: "puesto" if lleva_gorro(n, ahora) else "quitado" for n in nombres}      # cada foto, lo suyo
    if not any(n in estado for n in nombres) and "puesto" not in tocan.values():   # la primera vez, fuera de Navidad: nada que deshacer
        if not a.simular:
            estado.update(tocan)
            ESTADO.write_text(json.dumps(estado, ensure_ascii=False) + "\n")
        return 0
    # Una foto que se añade a la lista fuera de Navidad (EduMedia-IAG, el 01-12-2026) ya está como debe: se apunta sin
    # volver a subirla, que en el grupo saldría el aviso de «foto cambiada»
    nuevas = [n for n in nombres if n not in estado and tocan[n] == "quitado"]
    if nuevas and not a.simular:
        estado.update({n: tocan[n] for n in nuevas})
        ESTADO.write_text(json.dumps(estado, ensure_ascii=False) + "\n")
    # Cada foto por separado: si una falla, solo se reintenta esa (no se vuelven a subir las que ya cambiaron)
    pendientes = [n for n in nombres if estado.get(n) != tocan[n] and n not in nuevas]
    if not pendientes:
        return 0
    if a.simular:
        print(f"navidad: {hoy} → " + ", ".join(f"{'pondría' if tocan[n] == 'puesto' else 'quitaría'} el gorro en {n}" for n in pendientes))
        return 0
    fallos = []
    for nombre, cred, con, sin in BOTS:
        if nombre in pendientes:
            try:
                foto_bot(cred, con if tocan[nombre] == "puesto" else sin)
                estado[nombre] = tocan[nombre]
            except Exception as e:  # noqa: BLE001
                fallos.append(f"{nombre}: {type(e).__name__}: {e}")
    grupos = [(n, alias, con if tocan[n] == "puesto" else sin) for n, alias, con, sin in GRUPOS if n in pendientes]
    if grupos:
        mal = asyncio.run(fotos_grupos([(alias, f) for _, alias, f in grupos]))
        for n, alias, _ in grupos:
            if not any(m.startswith(alias + ":") for m in mal):
                estado[n] = tocan[n]
        fallos += mal
    hechos = [n for n in pendientes if estado.get(n) == tocan[n]]
    aviso = " ".join(f"Gorro de Navidad {como}: " + ", ".join(ns) + "." for como in ("puesto", "quitado")
                     if (ns := [n for n in hechos if tocan[n] == como]))
    if fallos and estado.get("aviso") != hoy.isoformat():   # un aviso de fallo al día, como mucho
        estado["aviso"] = hoy.isoformat()
        aviso += ("\n\n" if aviso else "") + ("No he podido cambiar todas las fotos del gorro; lo reintento cada cuarto de hora:\n" +
                  "\n".join(fallos))
    ESTADO.write_text(json.dumps(estado, ensure_ascii=False) + "\n")
    if fallos:
        print("navidad: con fallos: " + "; ".join(fallos))
    if aviso:
        avisar(aviso)
    return 1 if fallos else 0


if __name__ == "__main__":
    raise SystemExit(main())
