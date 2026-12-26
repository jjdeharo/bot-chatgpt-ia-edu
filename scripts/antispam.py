# SPDX-License-Identifier: AGPL-3.0-or-later
"""Contra el spam de los grupos, sin IA (ADR 0033).

El antispam propio de Telegram, activado el 31-10-2026 en los cuatro grupos, no borró nada en una
semana, y los administradores siguieron quitando a mano anuncios en chino y ráfagas de mensajes. El
bot que administra cada grupo (el Bot de IA Educativa en ChatGPT-IA-edu, Vibe Coding Educativo y
EduMedia-IAG; Karla bot en eXeLearning) borra el mensaje y expulsa a quien lo escribe cuando:

- es alguien nuevo: nunca había escrito en el grupo (no está en datos/<grupo>/mensajes.jsonl) y el
  bot le ha visto como mucho NUEVO_MAX mensajes desde que arrancó, y
- el mensaje (o su nombre) va en chino, japonés, coreano o cirílico, o menciona varios bots,
  o es solo la letra d («DD», «dd»): el mensaje de tanteo de una red de cuentas de spam (ADR 0033),
  o pone dos precios o más en forma de multiplicador («GPT x0.03») o remite en inglés a su perfil
  («check my profile»): la reventa de créditos de API de IA, en inglés y con nombres latinos (04-12-2026).

- o manda tres veces el mismo texto, sticker o archivo (las flechas de «J G», el mismo enlace de «Mente productiva»), o
- manda un sticker cuyo paquete lleva el título en esas escrituras: el anuncio va en el título (23-12-2026).

Y a quien nunca había escrito, o lleva más de 90 días callado, y manda dos fotos seguidas sin texto: el anuncio de un
casino falso desde cuentas antiguas, seguramente robadas (23-12-2026). De esas cuentas solo se borran las fotos, no lo
que hubieran escrito antes, y quedan vetadas en los demás grupos (ADR 0066).

Y a cualquiera, aunque lleve años escribiendo, que mande una vista previa con botón a una miniaplicación de un bot sin
que el enlace se lea en el mensaje: el «¡Nuestro chat se muda!» de las cuentas robadas (26-12-2026). También se borran
solo esos mensajes y queda vetada en los demás grupos. Si solo mezcla letras cirílicas y latinas en las palabras, o
reenvía uno de esos mensajes, se borra el mensaje y la persona se queda: puede estar avisando.

La regla de la ráfaga (más de 5 mensajes en un minuto) se retiró el 04-12-2026: no actuó nunca, y las flechas que la
motivaron llegaban a dos por minuto; la sustituye la del mismo texto repetido (ADR 0033).

Además, quien entra en el grupo con el nombre en esas escrituras sale en el momento, aunque no haya
escrito nada, salvo que ya hubiera escrito antes en el grupo (Juanjo, 07-11-2026: «los que tienen
nombres en chino o cirílico los borro directamente y los marco como spam, aunque no hayan escrito
nada»). Marcarlos como spam solo puede hacerlo una cuenta de persona, no un bot.

Nunca a un administrador, a un bot ni a un mensaje enviado en nombre de un canal o del propio grupo.
A Juanjo le llega cada expulsión por privado, con el mensaje y un botón «Deshacer» que vuelve a
admitir a la persona (los mensajes borrados no vuelven). La expulsión borra también lo demás que
hubiera escrito en el grupo, que en una cuenta nueva es lo del mismo envío.

Desde el 04-12-2026, el bot hace también lo que hacía AntiUserbotsBot (ADR 0065): a quien entra por primera vez y no
sale por su nombre le quita el permiso de escribir y le pide que pulse, entre cuatro emoticonos, el que se le nombra.
Si acierta, puede escribir; si falla o no contesta en dos minutos, sale del grupo y puede volver a los 35 segundos.

Desde el 07-12-2026, la cuenta que una persona de la administración expulsa a mano de un grupo no puede estar en los
demás durante seis meses (ADR 0066; la lista, en vetos.py).
"""
from __future__ import annotations

import hashlib
import hmac
import html
import json
import random
import re
import time
from datetime import datetime

import vetos

REPETIDO = 3           # el mismo texto, sticker o archivo tantas veces, de alguien nuevo, es spam
NUEVO_S = 24 * 3600    # y sigue siendo nuevo un día desde su primer mensaje, aunque ya esté en el índice (23-12-2026)
RECUERDA = 50          # mensajes que se guardan de cada persona, durante un día
VETO_BORRA_S = 3600    # al sacar a una cuenta vetada se borra lo que escribió en este tiempo (25-12-2026)
FOTOS_S = 60           # dos fotos sin texto en este tiempo…
DORMIDA_S = 90 * 24 * 3600   # …de quien nunca había escrito o lleva este tiempo callado
NUEVO_MAX = 3          # mensajes que el bot puede haberle visto antes y seguir contando como nuevo
RECARGA_S = 3600       # cada cuánto se vuelve a leer quién ha escrito alguna vez en cada grupo
# Chino, japonés y coreano (también los signos de puntuación de esas lenguas) y cirílico
ESCRITURA = re.compile(r"[Ѐ-ӿ　-ヿ㐀-䶿一-鿿가-힯＀-￯]")
# «DD» o «dd»: con lo que tantea una red de cuentas de spam si ya puede escribir (23 y 24-11-2026)
TANTEO = re.compile(r"[dD]+")
# «GPT x0.03 · Claude x0.05»: precios de reventa de créditos de API, en inglés (03 y 04-12-2026)
MULTIPLICADOR = re.compile(r"(?<![\w.])x\s?\d+(?:[.,]\d+)?(?!\w)", re.I)
# «check my profile for the link»: el enlace del anuncio va en el perfil, no en el mensaje
PERFIL = re.compile(r"\b(?:check|see|visit)\s+(?:my\s+)?(?:profile|bio)\b", re.I)
# El botón de «¡Nuestro chat se muda!» (25 y 26-12-2026): la vista previa de una miniaplicación de Telegram
MINIAPP = re.compile(r"^(?:https?://)?(?:www\.)?t(?:elegram)?\.(?:me|dog)/\w+(?:/\w+)?/?\?(?:.*&)?start(?:app|attach)\b", re.I)
# Una palabra con letras cirílicas y latinas («сhat», «bоtón»): se escribe así para esquivar los filtros
MEZCLADA = re.compile(r"\b(?=\w*[Ѐ-ӿ])(?=\w*[A-Za-zÀ-ɏ])\w+\b")
# Cada regla, con lo que se le dice a Juanjo. La revisión semanal del spam (nas/spam.py, ADR 0064) cuenta cuántas veces
# actúa cada una, para proponer retirar las que llevan mucho sin actuar.
REGLAS = {
    "tanteo": "escribe solo «DD», el tanteo de las cuentas de spam",
    "escritura": "escribe en chino, japonés, coreano o cirílico",
    "nombre": "su nombre está en chino, japonés, coreano o cirílico",
    "credito": "vende créditos de API de IA o remite a su perfil",
    "bots": "menciona varios bots",
    "repetido": "manda tres veces el mismo mensaje",
    "sticker": "manda un sticker de un paquete titulado en chino, japonés, coreano o cirílico",
    "fotos": "manda dos fotos seguidas sin texto y nunca había escrito, o llevaba más de 90 días sin hacerlo",
    "boton": "manda un botón que abre una miniaplicación de un bot, con el enlace escondido",
    "mezcla": "mezcla letras cirílicas y latinas en las palabras, para esquivar los filtros",
    "entrada": "ha entrado con el nombre en chino, japonés, coreano o cirílico",
    "perfil-escritura": "ha entrado con la descripción del perfil en chino, japonés, coreano o cirílico",
    "perfil-credito": "ha entrado con la descripción del perfil vendiendo créditos de API de IA",
}
# La verificación de quien entra (ADR 0065)
PLAZO_S = 120          # para pulsar, como AntiUserbotsBot (entre 85 y 124 s, medido el 04-12-2026)
FUERA_S = 35           # lo que dura la expulsión de quien no pasa; Telegram toma por definitiva la de menos de 30 s
PENDIENTES = "verificacion-pendientes.json"   # en datos/<grupo>/: para no dejar a nadie sin escribir si el bot se reinicia
RESULTADOS = "verificacion.jsonl"             # en datos/: fecha, grupo y resultado, sin nada de la persona
EMOJIS = [("🍎", "la manzana"), ("🐱", "el gato"), ("🚗", "el coche"), ("🌙", "la luna"), ("⚽", "el balón"),
          ("🎸", "la guitarra"), ("🌳", "el árbol"), ("📚", "los libros"), ("☂️", "el paraguas"), ("🐟", "el pez"),
          ("🔑", "la llave"), ("🚲", "la bicicleta")]
PERMISOS = ("can_send_messages", "can_send_audios", "can_send_documents", "can_send_photos", "can_send_videos",
            "can_send_video_notes", "can_send_voice_notes", "can_send_polls", "can_send_other_messages",
            "can_add_web_page_previews", "can_change_info", "can_invite_users", "can_pin_messages", "can_manage_topics")
# Lo que se dice en el grupo al dejar sin escribir a una cuenta robada, citándola para que le llegue (Juanjo, 26-12-2026)
AVISO_ROBADA = ("{quien}, se ha retirado un mensaje enviado desde tu cuenta, que parece robada. "
                "No podrás escribir hasta que recuperes tu cuenta siguiendo lo que se explica en "
                "https://chatgpt-ia-edu.github.io/recuperar-telegram/ "
                'y después escribas al <a href="https://t.me/jjdeharo">administrador</a>.')
OTRO_BOT = re.compile(r"(?:@|t(?:elegram)?\.me/)[A-Za-z0-9_]{3,}bot\b", re.I)


ANONIMO = 1087968824   # con esta cuenta firma Telegram lo que hace un administrador anónimo
USO = "antispam-reglas.jsonl"   # en datos/: cuándo ha actuado cada regla


def regla(porque: str) -> str:
    """La clave de REGLAS que corresponde a un motivo."""
    return next((k for k, v in REGLAS.items() if v == porque), "otra")


def motivo_perfil(bio: str) -> str | None:
    """Por qué la descripción del perfil de quien entra es de spam, o None: las mismas reglas que el nombre y los
    mensajes, sin criterios nuevos (ADR 0065). Medido el 04-12-2026 en 420 miembros de ChatGPT-IA-edu, VCE y
    eXeLearning: 62 con descripción y 4 que cumplen alguna, las 4 de reventa de API («卡网», «中转站», «源头»)."""
    if len(ESCRITURA.findall(bio)) >= 2:
        return REGLAS["perfil-escritura"]
    if len(MULTIPLICADOR.findall(bio)) >= 2 or PERFIL.search(bio):
        return REGLAS["perfil-credito"]
    return None


def enganche(msg: dict) -> str | None:
    """El mensaje de las cuentas robadas («¡Nuestro chat se muda!»), lo mande quien lo mande, o None. En los 80.929
    mensajes de la historia de los grupos, solo dos mezclan los dos alfabetos en una palabra: los dos son de ese ataque."""
    texto = msg.get("text") or msg.get("caption") or ""
    url = (msg.get("link_preview_options") or {}).get("url") or ""
    if MINIAPP.match(url) and url.split("://")[-1].split("?")[0].lower() not in texto.lower():
        return REGLAS["boton"]
    return REGLAS["mezcla"] if len(MEZCLADA.findall(texto)) >= 2 else None


def motivo(msg: dict) -> str | None:
    """Por qué el mensaje de alguien nuevo es spam, o None."""
    texto = (msg.get("text") or msg.get("caption") or "")
    de = msg.get("from") or {}
    nombre = " ".join(x for x in (de.get("first_name"), de.get("last_name")) if x)
    if TANTEO.fullmatch(texto.strip()):
        return REGLAS["tanteo"]
    if len(ESCRITURA.findall(texto)) >= 2:
        return REGLAS["escritura"]
    if len(ESCRITURA.findall(nombre)) >= 2:
        return REGLAS["nombre"]
    # El perfil, solo en inglés: «mi perfil» lo escribió en 2024 alguien que preguntaba por la GPT Store
    if len(MULTIPLICADOR.findall(texto)) >= 2 or PERFIL.search(texto):
        return REGLAS["credito"]
    # Varios bots a la vez: uno solo es casi siempre una orden («/donate@AntiUserbotsBot») o una
    # recomendación («@askplexbot»), como en cinco primeros mensajes legítimos de la historia de los grupos
    if len({b.lower() for b in OTRO_BOT.findall(texto)}) >= 2:
        return REGLAS["bots"]
    return None


class Antispam:
    def __init__(self, tg, token: str, juanjo: int, registrar, lista):
        """«lista»: los grupos que administra este bot (Karla, solo eXeLearning)."""
        self.tg, self.token, self.juanjo, self.registrar = tg, token, juanjo, registrar
        self.grupos = {g.id: g for g in lista}
        # grupo -> {persona: cuándo ha escrito, en orden}, del índice
        self.autores: dict[int, dict[int, list[float]]] = {}
        self.perdonados: set[tuple[int, int]] = set()   # (grupo, persona) con la expulsión deshecha por Juanjo
        self.paquetes: dict[str, str] = {}              # paquete de stickers -> su título
        self.cargado = 0.0
        # (grupo, persona) -> (momento, mensaje, huella, si es una foto sin texto) de lo que el bot le ha visto
        self.vistos: dict[tuple[int, int], list[tuple[float, int, str, bool]]] = {}
        self.expulsados: set[tuple[int, int]] = set()   # también las cuentas robadas a las que se ha dejado sin escribir
        self.avisos_robada: dict[tuple[int, int], int] = {}  # (grupo, persona) -> su aviso de cuenta robada: el nuevo lo sustituye
        # (grupo, persona) -> {"mensaje", "hasta", "bueno"}: quien está pasando la verificación (ADR 0065)
        self.pendientes: dict[tuple[int, int], dict] = {}
        # (grupo, persona) -> (momento, mensaje) del aviso de Telegram «se unió al grupo», durante un día: se borra si
        # no pasa la prueba o si el antispam le echa después (Paul Roberts, 04-12-2026: la pasó y a los 18 s vendió
        # créditos de API); y quien acaba de no pasarla, por si su aviso llega después (ADR 0065)
        self.avisos: dict[tuple[int, int], tuple[float, int]] = {}
        self.sin_aviso: dict[tuple[int, int], float] = {}
        raiz = next((g.datos.parent for g in self.grupos.values()), None)
        self.vetos = vetos.Vetos(raiz / vetos.ARCHIVO if raiz else None)  # ADR 0066
        for g in self.grupos.values():
            try:
                for uid, p in json.loads((g.datos / PENDIENTES).read_text(encoding="utf-8")).items():
                    self.pendientes[(g.id, int(uid))] = p
            except (OSError, ValueError):
                pass

    def cargar(self) -> None:
        """Quién ha escrito alguna vez en cada grupo, del índice que se pone al día cada 15 minutos."""
        for g in self.grupos.values():
            ids: dict[int, list[float]] = {}
            try:
                with open(g.datos / "mensajes.jsonl", encoding="utf-8") as f:
                    for linea in f:
                        try:
                            m = json.loads(linea)
                        except ValueError:
                            continue
                        if m.get("autor_id"):
                            try:
                                t = datetime.fromisoformat(m["fecha"]).timestamp()
                            except (KeyError, TypeError, ValueError):
                                t = 0.0
                            ids.setdefault(int(m["autor_id"]), []).append(t)
            except OSError:
                pass
            for fechas in ids.values():
                fechas.sort()
            if ids or g.id not in self.autores:
                self.autores[g.id] = ids
        self.cargado = time.time()

    def nuevo(self, chat: int, uid: int, tope: int = NUEVO_MAX) -> bool:
        """Escribió por primera vez en el grupo hace menos de un día, y como mucho «tope» mensajes. El índice recoge lo
        escrito en menos de una hora: mirar solo si estaba en él dejaba de tomar por nuevo a quien espacia sus envíos
        (un sticker cada 13 minutos, 23-12-2026)."""
        if time.time() - self.cargado > RECARGA_S:
            self.cargar()
        if not self.autores.get(chat):
            return False  # sin la lista de quién ha escrito, no se puede saber quién es nuevo: no se actúa
        if (chat, uid) in self.perdonados:
            return False
        antes = self.autores[chat].get(uid, [])
        return (not antes or (time.time() - antes[0] < NUEVO_S and len(antes) <= tope)) and \
            len(self.vistos.get((chat, uid), [])) <= tope

    def fotos(self, chat: int, uid: int, vistos: list) -> list[int]:
        """Las fotos sin texto que acaba de mandar seguidas quien nunca había escrito o llevaba DORMIDA_S callado; vacía
        si no es el caso. Lo demás que haya escrito en el último día cuenta como actividad."""
        if not self.autores.get(chat) or (chat, uid) in self.perdonados or len(vistos) < 2:
            return []
        if not all(foto for *_, foto in vistos) or vistos[-1][0] - vistos[0][0] > FOTOS_S:
            return []
        primera = vistos[0][0]
        # El índice redondea al minuto y puede traer ya estas mismas fotos
        antes = [t for t in self.autores[chat].get(uid, []) if t < primera - 60]
        if antes and primera - antes[-1] < DORMIDA_S:
            return []
        return [m for _, m, *_ in vistos]

    def paquete(self, msg: dict) -> str:
        """El título del paquete del sticker, o vacío."""
        nombre = (msg.get("sticker") or {}).get("set_name")
        if not nombre:
            return ""
        if nombre not in self.paquetes:
            r = self.tg("getStickerSet", name=nombre)
            if not isinstance(r, dict):
                return ""  # sin respuesta: se vuelve a preguntar con el siguiente
            self.paquetes[nombre] = r.get("title") or ""
        return self.paquetes[nombre]

    @staticmethod
    def huella(msg: dict) -> str:
        """Lo que tienen igual dos mensajes repetidos: el texto o, si no hay, el sticker o el archivo."""
        texto = " ".join((msg.get("text") or msg.get("caption") or "").lower().split())
        if texto:
            return texto
        for tipo in ("sticker", "animation", "video", "document", "audio", "voice", "video_note"):
            if ref := (msg.get(tipo) or {}).get("file_unique_id"):
                return f"[archivo {ref}]"
        return f"[archivo {msg['photo'][-1].get('file_unique_id')}]" if msg.get("photo") else ""

    def firma(self, chat: int, uid: int) -> str:
        return hmac.new(self.token.encode(), f"as:{chat}:{uid}".encode(), hashlib.sha256).hexdigest()[:10]

    def revisar(self, msg: dict) -> bool:
        """True si el mensaje era spam y se ha quitado: quien llama no hace nada más con él."""
        chat, de = msg["chat"]["id"], msg.get("from") or {}
        uid = de.get("id")
        if msg.get("new_chat_members") and self.grupos.get(chat):
            self.aviso_entrada(chat, msg)
            return True
        if not uid or de.get("is_bot") or msg.get("sender_chat") or not self.grupos.get(chat):
            return False
        if (chat, uid) in self.expulsados:  # lo que llega después de expulsarle, en el mismo envío
            self.tg("deleteMessage", chat_id=chat, message_id=msg["message_id"])
            return True
        if self.vetado(chat, uid):  # se coló: Telegram no supo decir que estaba dentro
            estado = (self.tg("getChatMember", chat_id=chat, user_id=uid) or {}).get("status")
            if estado in ("member", "restricted"):
                self.tg("deleteMessage", chat_id=chat, message_id=msg["message_id"])
                self.expulsar_vetado(chat, de, msg)
                return True
            if estado == "kicked":  # lo que mandó justo antes de que le sacara el veto
                self.tg("deleteMessage", chat_id=chat, message_id=msg["message_id"])
                return True
        ahora = time.time()
        vistos = [v for v in self.vistos.get((chat, uid), []) if ahora - v[0] < 24 * 3600]
        texto = self.huella(msg)
        foto = bool(msg.get("photo")) and not (msg.get("text") or msg.get("caption"))
        # La hora del mensaje, no la de llegada: tras una parada del bot llegan todos juntos
        vistos.append((msg.get("date") or ahora, msg["message_id"], texto, foto))
        self.vistos[(chat, uid)] = vistos[-RECUERDA:]
        nuevo = self.nuevo(chat, uid)
        gancho = enganche(msg)
        porque = gancho if gancho == REGLAS["boton"] else motivo(msg) if nuevo else None
        # El mismo texto tres veces (04-12-2026): en los cuatro primeros mensajes de cada autor de toda la historia de los
        # grupos no lo ha hecho nadie; las flechas de «J G» y el enlace de «Mente productiva» sí (ADR 0033)
        iguales = [m for _, m, x, _ in vistos if texto and x == texto]
        if not porque and nuevo and len(ESCRITURA.findall(self.paquete(msg))) >= 2:
            porque = REGLAS["sticker"]
        if not porque and nuevo and len(iguales) >= REPETIDO:
            porque = REGLAS["repetido"]
        if not porque and (fotos := self.fotos(chat, uid, vistos)):
            porque, iguales = REGLAS["fotos"], fotos
        porque = porque or gancho
        if not porque:
            return False
        estado = (self.tg("getChatMember", chat_id=chat, user_id=uid) or {}).get("status")
        if estado not in ("member", "restricted"):
            return False  # administradores, creador o quien ya no está: no se toca
        for m in set(iguales if porque in (REGLAS["repetido"], REGLAS["fotos"]) else []) | {msg["message_id"]}:
            self.tg("deleteMessage", chat_id=chat, message_id=m)
        if porque == gancho and (porque == REGLAS["mezcla"] or msg.get("forward_origin")):
            g = self.grupos[chat]  # puede ser alguien que avisa copiando o reenviando el mensaje: se queda
            self.registrar(f"antispam: {g.clave}, mensaje borrado de {uid} ({porque})")
            self.apuntar(g, porque)
            self.avisar(g, de, msg, porque, False,
                        hecho="Mensaje borrado. La persona sigue en el grupo, por si solo avisaba.")
            return True
        if self.es_robada(chat, uid, porque, vistos):
            self.callar(chat, de, porque, msg)
        else:
            self.expulsar(chat, de, porque, msg)
        return True

    def es_robada(self, chat: int, uid: int, porque: str, vistos: list) -> bool:
        """Si es la cuenta de un miembro de verdad, que se queda en el grupo sin poder escribir. Con el botón, todas
        menos las que han entrado en el último día: de las del 25 y 26-12-2026, varias llevaban tiempo en el grupo sin
        haber escrito nunca. Con las fotos, las que habían escrito antes."""
        if porque == REGLAS["boton"]:
            return (chat, uid) not in self.avisos or time.time() - self.avisos[(chat, uid)][0] > NUEVO_S
        return porque == REGLAS["fotos"] and any(t < vistos[0][0] - 60 for t in self.autores.get(chat, {}).get(uid, []))

    def permisos(self, chat: int, uid: int, valor: bool, **mas):
        return self.tg("restrictChatMember", chat_id=chat, user_id=uid, use_independent_chat_permissions="true",
                       permissions={k: valor for k in PERMISOS}, **mas)

    def callar(self, chat: int, de: dict, porque: str, msg: dict) -> None:
        """La cuenta robada se queda en el grupo sin poder escribir, aquí y en los demás, hasta «Deshacer» (ADR 0033)."""
        if not self.permisos(chat, de["id"], False):
            self.expulsar(chat, de, porque, msg)  # sin poder limitarla, no se la deja dentro
            return
        g = self.grupos[chat]
        self.expulsados.add((chat, de["id"]))
        self.vetar(g, de["id"], regla(porque), callada=True)
        self.registrar(f"antispam: {g.clave}, sin escribir {de['id']} ({porque})")
        self.apuntar(g, porque)
        self.avisar_robada(chat, de, msg)
        self.avisar(g, de, msg, porque, True, hecho=(
            ("Fotos borradas" if porque == REGLAS["fotos"] else "Mensaje borrado")
            + ". Parece una cuenta robada: sigue en el grupo, pero no puede escribir en ninguno de los cuatro. "
              "Con «Deshacer» podrá volver a escribir en todos."))

    def avisar_robada(self, chat: int, de: dict, msg: dict | None = None) -> None:
        """El aviso en el grupo, en el mismo tema, citando a la persona: así Telegram le avisa, aunque no pueda escribir.
        De cada persona solo queda a la vista el último."""
        nombre = " ".join(x for x in (de.get("first_name"), de.get("last_name")) if x) or "Hola"
        quien = f"@{de['username']}" if de.get("username") else f'<a href="tg://user?id={de["id"]}">{html.escape(nombre)}</a>'
        tema = {"message_thread_id": msg["message_thread_id"]} if msg and msg.get("is_topic_message") else {}
        m = self.tg("sendMessage", chat_id=chat, text=AVISO_ROBADA.format(quien=quien), parse_mode="HTML",
                    link_preview_options={"is_disabled": True}, **tema)
        if isinstance(m, dict) and m.get("message_id"):
            if anterior := self.avisos_robada.get((chat, de["id"])):
                self.tg("deleteMessage", chat_id=chat, message_id=anterior)
            self.avisos_robada[(chat, de["id"])] = m["message_id"]

    def aviso_entrada(self, chat: int, msg: dict) -> None:
        """El aviso de Telegram «se unió al grupo» se queda si la persona pasa la prueba o no la necesita, y se borra
        si no la pasa o el antispam la echa (ADR 0065): en el grupo se ve quién entra, sin rastro de las cuentas de
        spam."""
        ahora = time.time()
        for k in [k for k, (t, _) in self.avisos.items() if ahora - t > 24 * 3600]:
            del self.avisos[k]
        for k in [k for k, t in self.sin_aviso.items() if ahora - t > 600]:
            del self.sin_aviso[k]
        for u in msg["new_chat_members"]:
            clave = (chat, u.get("id"))
            if clave in self.expulsados or clave in self.sin_aviso:
                self.tg("deleteMessage", chat_id=chat, message_id=msg["message_id"])
                return
            self.avisos[clave] = (ahora, msg["message_id"])
            if clave in self.pendientes:
                self.pendientes[clave]["aviso"] = msg["message_id"]
                self.guardar(chat)

    def quitar_aviso(self, chat: int, uid: int, p: dict | None = None) -> None:
        """Borra el aviso de entrada de quien no se queda; si aún no ha llegado, se borrará al llegar."""
        guardado = self.avisos.pop((chat, uid), None)
        m = (p or {}).get("aviso") or (guardado[1] if guardado else None)
        if m:
            self.tg("deleteMessage", chat_id=chat, message_id=m)
        else:
            self.sin_aviso[(chat, uid)] = time.time()

    def expulsar(self, chat: int, de: dict, porque: str, msg: dict | None = None, detalle: str = "") -> None:
        robada = porque in (REGLAS["fotos"], REGLAS["boton"])  # de una cuenta antigua no se borra lo que escribió antes
        echado = self.tg("banChatMember", chat_id=chat, user_id=de["id"],
                         **({} if robada else {"revoke_messages": "true"}))
        self.expulsados.add((chat, de["id"]))
        self.quitar_aviso(chat, de["id"])
        g = self.grupos.get(chat)
        if robada and echado:  # «AntVargRey» mandó las suyas a los cuatro grupos en 35 segundos (16-12-2026)
            self.vetar(g, de["id"], regla(porque))
        self.registrar(f"antispam: {g.clave}, expulsado {de['id']} ({porque})")
        self.apuntar(g, porque)
        self.avisar(g, de, msg, porque, bool(echado), detalle)

    def apuntar(self, g, porque: str) -> None:
        """Qué regla ha actuado, cuándo y en qué grupo, sin nada de la persona: para saber qué reglas siguen sirviendo."""
        clave = regla(porque)
        try:
            with open(g.datos.parent / USO, "a", encoding="utf-8") as f:
                f.write(json.dumps({"fecha": datetime.now().astimezone().isoformat(timespec="seconds"),
                                    "grupo": g.clave, "regla": clave}) + "\n")
        except OSError:
            pass

    def entrada(self, cambio: dict) -> None:
        """Quien entra con el nombre en chino, japonés, coreano o cirílico sale en el momento; el resto de quien entra
        por primera vez pasa la verificación (ADR 0065). Quien se va a medias deja de estar pendiente."""
        chat = cambio["chat"]["id"]
        de = cambio["new_chat_member"].get("user") or {}
        antes, ahora = cambio["old_chat_member"]["status"], cambio["new_chat_member"]["status"]
        if not self.grupos.get(chat) or de.get("is_bot"):
            return
        self.a_mano(cambio)
        if (chat, de.get("id")) in self.pendientes and (
                ahora in ("left", "kicked") or (ahora == "restricted" and not cambio["new_chat_member"].get("is_member", True))):
            self.cerrar(chat, de["id"], "se fue")
            return
        if antes not in ("left", "kicked") or ahora not in ("member", "restricted"):
            return
        if p := self.vetado(chat, de["id"]):
            if not p.get("callada") or ahora == "member":  # si ya entra sin poder escribir, no hay nada que hacer
                self.expulsar_vetado(chat, de)
            return
        if (chat, de["id"]) in self.expulsados:
            return
        if time.time() - self.cargado > RECARGA_S:
            self.cargar()
        if de["id"] in self.autores.get(chat, {}):
            return  # ya había escrito en el grupo: es de la casa
        nombre = " ".join(x for x in (de.get("first_name"), de.get("last_name")) if x)
        if len(ESCRITURA.findall(nombre)) >= 2 and self.autores.get(chat):
            self.expulsar(chat, de, REGLAS["entrada"])
        elif self.autores.get(chat) and (perfil := self.perfil(de["id"])) and (porque := motivo_perfil(perfil)):
            self.expulsar(chat, de, porque, detalle=perfil)  # sale sin prueba y sin haber escrito
        elif ahora == "member":
            self.verificar(chat, de)  # «restricted» al entrar es que un administrador ya le limitó: no se toca

    def a_mano(self, cambio: dict) -> None:
        """Lo que hace una persona de la administración con otra: si la expulsa para siempre, queda vetada en los demás
        grupos; si la readmite, deja de estarlo (ADR 0066). Lo que hacen los bots no cuenta: el antispam ya quitaría a
        esas cuentas en cualquier grupo y la lista crecería para nada."""
        quien, nuevo = cambio.get("from") or {}, cambio["new_chat_member"]
        de, antes, ahora = nuevo.get("user") or {}, cambio["old_chat_member"]["status"], nuevo["status"]
        if not quien.get("id") or quien["id"] == de.get("id") or (quien.get("is_bot") and quien["id"] != ANONIMO):
            return
        g, uid = self.grupos[cambio["chat"]["id"]], str(de["id"])
        if ahora == "kicked" and not nuevo.get("until_date") and de.get("first_name"):  # sin nombre: cuenta eliminada
            if self.vetar(g, uid, quien["id"]):
                self.registrar(f"antispam: {g.clave}, {uid} vetado en los demás grupos")
                autor = "la administración" if quien["id"] == ANONIMO else quien.get("first_name") or "la administración"
                self.avisar_veto(de, "Cuenta vetada", f"expulsada de {g.nombre} por {autor}. No podrá estar en los "
                                                      "otros grupos durante seis meses.")
        elif antes == "kicked" and ahora != "kicked" and uid in self.vetos.leer():
            self.desvetar(g, uid)
            self.expulsados.discard((g.id, de["id"]))
        elif antes == "restricted" and (ahora == "member" or ahora == "restricted" and nuevo.get("can_send_messages")) and \
                (self.vetos.leer().get(uid) or {}).get("callada"):  # le ha devuelto el permiso de escribir
            self.desvetar(g, uid)
            self.expulsados.discard((g.id, de["id"]))

    def vetar(self, g, uid, por, callada: bool = False) -> bool:
        """La apunta como expulsada de este grupo, para que no pueda estar en los demás; con «callada», como cuenta robada
        que en los demás se queda sin poder escribir. True si no estaba en la lista, o si estaba callada y se la expulsa."""
        with self.vetos.cambiar() as lista:
            p = lista.get(str(uid))
            estreno = not p or bool(p.get("deshecho")) or bool(p.get("callada") and not callada)
            if estreno:
                p = lista[str(uid)] = {"fecha": datetime.now().astimezone().isoformat(timespec="seconds"),
                                       "por": por, "origen": [], "revisado": [], "libres": [],
                                       **({"callada": True} if callada else {})}
            p["hasta"] = int(time.time()) + vetos.VETO_S
            p["libres"] = [c for c in p["libres"] if c != g.clave]
            for campo in ("origen", "revisado"):
                p[campo] = sorted({*p[campo], g.clave})
        return estreno

    def desvetar(self, g, uid) -> None:
        """Readmitida en este grupo: si no la expulsaron de ningún otro, el veto se acaba en todos."""
        with self.vetos.cambiar() as lista:
            if p := lista.get(str(uid)):
                p["origen"] = [c for c in p["origen"] if c != g.clave]
                p["libres"] = sorted({*p["libres"], g.clave})
                if not p["origen"]:
                    self.levantar(p)

    def vetado(self, chat: int, uid: int) -> dict | None:
        """Si no puede estar en este grupo por haber sido expulsada de otro. En el de origen manda Telegram."""
        p, clave = self.vetos.leer().get(str(uid)), self.grupos[chat].clave
        return p if p and not p.get("deshecho") and clave not in p["origen"] and clave not in p["libres"] else None

    def expulsar_vetado(self, chat: int, de: dict, msg: dict | None = None) -> None:
        """Hasta que caduque el veto: Telegram la readmite solo ese día. Lo que escribió en la última hora se borra: suele
        ser el mismo mensaje por el que la han echado del otro grupo. Lo anterior se queda, porque una cuenta robada es de
        una persona de verdad. Si el veto es de una cuenta robada, no sale: se queda sin poder escribir, y en el grupo se avisa
        solo si allí había mandado algo."""
        p, g = self.vetado(chat, de["id"]), self.grupos[chat]
        callada = bool(p and p.get("callada"))
        if not p or not (self.permisos(chat, de["id"], False, until_date=p["hasta"]) if callada else
                         self.tg("banChatMember", chat_id=chat, user_id=de["id"], until_date=p["hasta"])):
            return
        desde, borrados = time.time() - VETO_BORRA_S, 0
        for cuando, m, _, foto in self.vistos.get((chat, de["id"]), []):
            if cuando >= desde or (foto and p.get("por") == "fotos"):
                borrados += bool(self.tg("deleteMessage", chat_id=chat, message_id=m))
        if callada:
            self.expulsados.add((chat, de["id"]))
            self.registrar(f"antispam: {g.clave}, sin escribir {de['id']} (cuenta robada)")
            if msg or borrados:
                self.avisar_robada(chat, de, msg)
            return  # a Juanjo ya le ha llegado el aviso del primer grupo, y su «Deshacer» vale para todos
        self.quitar_aviso(chat, de["id"])
        self.registrar(f"antispam: {g.clave}, expulsado {de['id']} (vetado)")
        self.avisar_veto(de, f"Cuenta vetada, fuera de {g.nombre}", "expulsada antes de otro de los grupos."
                        + (f" Mensajes suyos de la última hora borrados aquí: {borrados}." if borrados else ""))

    def vetados(self) -> None:
        """En cada vuelta del bot: saca de sus grupos a quien se acaba de vetar y readmite a quien se ha perdonado,
        aunque lo haya apuntado el otro bot."""
        try:
            hechos = []
            for uid, p in list(self.vetos.leer().items()):
                for chat, g in self.grupos.items():
                    if g.clave in p["revisado"]:
                        continue
                    if p.get("deshecho"):
                        self.readmitir(chat, int(uid), bool(p.get("callada")))
                    elif self.vetado(chat, int(uid)):
                        m = self.tg("getChatMember", chat_id=chat, user_id=int(uid))
                        if isinstance(m, dict) and (m.get("status") == "member" or
                                                    m.get("status") == "restricted" and m.get("is_member", True)):
                            self.expulsar_vetado(chat, m.get("user") or {"id": int(uid)})
                    hechos.append((uid, g.clave, bool(p.get("deshecho"))))
            if hechos:
                with self.vetos.cambiar() as lista:
                    for uid, clave, deshecho in hechos:
                        if uid in lista and bool(lista[uid].get("deshecho")) == deshecho:
                            lista[uid]["revisado"] = sorted({*lista[uid]["revisado"], clave})
        except (OSError, ValueError) as error:  # sin red o sin disco: se reintenta en la vuelta siguiente
            self.registrar(f"vetos: {type(error).__name__}: {error}")

    def readmitir(self, chat: int, uid: int, callada: bool):
        """Lo que haga falta para que vuelva: devolverle el permiso de escribir o levantarle la expulsión."""
        self.expulsados.discard((chat, uid))
        if callada:
            m = self.tg("getChatMember", chat_id=chat, user_id=uid)
            estado = m.get("status") if isinstance(m, dict) else None
            if estado in ("member", "administrator", "creator", "left"):
                return True
            if estado != "kicked" and self.permisos(chat, uid, True):  # también si Telegram no supo decir su estado
                return True
        return self.tg("unbanChatMember", chat_id=chat, user_id=uid, only_if_banned="true")

    @staticmethod
    def levantar(p: dict) -> None:
        """Deja de estar vetada: cada bot la readmite en sus grupos y la entrada se borra al día siguiente."""
        p.update(deshecho=True, revisado=[], hasta=int(time.time()) + vetos.DESHECHO_S)

    def avisar_veto(self, de: dict, titulo: str, texto: str) -> None:
        if not self.juanjo:
            return
        nombre = " ".join(x for x in (de.get("first_name"), de.get("last_name")) if x) or "Cuenta"
        usuario = f" (@{de['username']})" if de.get("username") else ""
        self.tg("sendMessage", chat_id=self.juanjo, parse_mode="HTML", link_preview_options={"is_disabled": True},
                text=f"<b>{html.escape(titulo)}</b>\n{html.escape(nombre + usuario)}, id {de['id']}: {html.escape(texto)}\n"
                     "Con «Deshacer» podrá volver a todos.",
                reply_markup={"inline_keyboard": [[{"text": "Deshacer", "callback_data":
                                                    f"vt:{de['id']}:{self.firma(0, de['id'])}"}]]})

    def deshacer_veto(self, cq: dict) -> None:
        try:
            _, uid, firma = cq["data"].split(":")
            uid = int(uid)
        except ValueError:
            return
        if cq["from"]["id"] != self.juanjo or not hmac.compare_digest(firma, self.firma(0, uid)):
            return
        estaba = str(uid) in self.vetos.leer()
        if estaba:
            with self.vetos.cambiar() as lista:
                if p := lista.get(str(uid)):
                    self.levantar(p)
            self.registrar(f"antispam: {uid}, veto deshecho")
            self.vetados()
        if m := cq.get("message"):
            self.tg("editMessageReplyMarkup", chat_id=m["chat"]["id"], message_id=m["message_id"],
                    reply_markup={"inline_keyboard": []})
            self.tg("sendMessage", chat_id=m["chat"]["id"], reply_parameters={"message_id": m["message_id"]},
                    text="Hecho: puede volver a entrar en todos los grupos." if estaba else "Ya no estaba vetada.")

    def perfil(self, uid: int) -> str:
        """La descripción del perfil («bio») de quien acaba de entrar; vacía si no tiene o Telegram no la da."""
        r = self.tg("getChat", chat_id=uid)
        return (r.get("bio") or "") if isinstance(r, dict) else ""

    def verificar(self, chat: int, de: dict) -> None:
        """Sin permiso de escribir hasta que pulse el emoticono que se le pide."""
        if not self.tg("restrictChatMember", chat_id=chat, user_id=de["id"], use_independent_chat_permissions="true",
                       permissions={k: False for k in PERMISOS}):
            return  # sin poder limitarle, la prueba no serviría de nada
        opciones = random.sample(range(len(EMOJIS)), 4)
        bueno = random.choice(opciones)
        nombre = " ".join(x for x in (de.get("first_name"), de.get("last_name")) if x) or "hola"
        texto = (f'Hola, <a href="tg://user?id={de["id"]}">{html.escape(nombre)}</a>. Para pertenecer al '
                 f"grupo, pulsa {EMOJIS[bueno][1]} antes de dos minutos.")
        botones = {"inline_keyboard": [[{"text": EMOJIS[n][0], "callback_data": f"vf:{chat}:{de['id']}:{n}"}
                                        for n in opciones]]}
        m = self.tg("sendMessage", chat_id=chat, text=texto, parse_mode="HTML", reply_markup=botones,
                    link_preview_options={"is_disabled": True})
        aviso = self.avisos.get((chat, de["id"]))
        self.pendientes[(chat, de["id"])] = {"mensaje": m.get("message_id") if isinstance(m, dict) else None,
                                             "hasta": time.time() + PLAZO_S, "bueno": bueno,
                                             "aviso": aviso[1] if aviso else None}
        self.guardar(chat)

    def respuesta(self, cq: dict) -> bool:
        """Un botón de la verificación. True si era suyo (ya contestado a Telegram)."""
        datos = cq.get("data") or ""
        if not datos.startswith("vf:"):
            return False
        try:
            _, chat, uid, n = datos.split(":")
            chat, uid, n = int(chat), int(uid), int(n)
        except ValueError:
            self.tg("answerCallbackQuery", callback_query_id=cq["id"])
            return True
        p = self.pendientes.get((chat, uid))
        if cq["from"]["id"] != uid:
            self.tg("answerCallbackQuery", callback_query_id=cq["id"],
                    text="Esta prueba es para la persona que acaba de entrar.")
            return True
        if not p:
            self.tg("answerCallbackQuery", callback_query_id=cq["id"])
            return True
        if n == p["bueno"]:
            self.tg("answerCallbackQuery", callback_query_id=cq["id"], text="Gracias, ya puedes escribir.")
            self.tg("restrictChatMember", chat_id=chat, user_id=uid, use_independent_chat_permissions="true",
                    permissions={k: True for k in PERMISOS})  # todo a True: Telegram le devuelve los del grupo
            self.cerrar(chat, uid, "superada")
        else:
            self.tg("answerCallbackQuery", callback_query_id=cq["id"],
                    text="No es ese. Podrás volver a entrar en unos segundos.")
            self.fuera(chat, uid, "fallada")
        return True

    def vencidos(self) -> None:
        """Quien no ha pulsado a tiempo sale del grupo y puede volver a entrar a los FUERA_S segundos."""
        ahora = time.time()
        for chat, uid in [k for k, p in self.pendientes.items() if p["hasta"] <= ahora]:
            self.fuera(chat, uid, "sin respuesta")

    def fuera(self, chat: int, uid: int, resultado: str) -> None:
        self.tg("banChatMember", chat_id=chat, user_id=uid, until_date=int(time.time()) + FUERA_S)
        self.cerrar(chat, uid, resultado)

    def cerrar(self, chat: int, uid: int, resultado: str) -> None:
        p = self.pendientes.pop((chat, uid), None)
        if not p:
            return
        if p.get("mensaje"):
            self.tg("deleteMessage", chat_id=chat, message_id=p["mensaje"])
        if resultado != "superada":  # si la pasa, el aviso se guarda un día por si después le echa el antispam
            self.quitar_aviso(chat, uid, p)
        self.guardar(chat)
        g = self.grupos[chat]
        self.registrar(f"verificación: {g.clave}, {uid} {resultado}")
        try:
            with open(g.datos.parent / RESULTADOS, "a", encoding="utf-8") as f:
                f.write(json.dumps({"fecha": datetime.now().astimezone().isoformat(timespec="seconds"),
                                    "grupo": g.clave, "resultado": resultado}) + "\n")
        except OSError:
            pass

    def guardar(self, chat: int) -> None:
        g = self.grupos[chat]
        try:
            (g.datos / PENDIENTES).write_text(json.dumps(
                {str(u): p for (c, u), p in self.pendientes.items() if c == chat}), encoding="utf-8")
        except OSError:
            pass

    def avisar(self, g, de: dict, msg: dict | None, porque: str, echado: bool, detalle: str = "",
               hecho: str = "") -> None:
        if not self.juanjo:
            return
        nombre = " ".join(x for x in (de.get("first_name"), de.get("last_name")) if x) or str(de["id"])
        usuario = f" (@{de['username']})" if de.get("username") else ""
        if msg:
            texto = (msg.get("text") or msg.get("caption") or "[sin texto]").strip()
            hecho = hecho or ("Mensaje borrado y persona expulsada." if echado
                              else "Mensaje borrado; no se ha podido expulsar.")
            cita = f"\n\n<blockquote>{html.escape(texto[:600])}</blockquote>"
        else:
            hecho = "Expulsada al entrar, sin haber escrito." if echado else "No se ha podido expulsar."
            # lo que la ha delatado (la descripción del perfil), para poder juzgarlo antes de pulsar «Deshacer»
            cita = f"\n\n<blockquote>{html.escape(detalle[:600])}</blockquote>" if detalle else ""
        if porque in (REGLAS["fotos"], REGLAS["boton"]) and echado:
            hecho = (("Fotos borradas" if porque == REGLAS["fotos"] else "Mensaje borrado")
                     + " y persona expulsada. Puede ser una cuenta robada: lo que escribió antes se queda. "
                     "No podrá estar en los otros grupos durante seis meses.")
        cuerpo = (f"<b>Spam quitado en {html.escape(g.nombre)}</b>\n"
                  f"{html.escape(nombre + usuario)}, id {de['id']}: {html.escape(porque)}.\n{hecho}{cita}")
        boton = {"inline_keyboard": [[{"text": "Deshacer", "callback_data":
                                       f"as:{g.id}:{de['id']}:{self.firma(g.id, de['id'])}"}]]} if echado else None
        self.tg("sendMessage", chat_id=self.juanjo, text=cuerpo, parse_mode="HTML",
                link_preview_options={"is_disabled": True}, **({"reply_markup": boton} if boton else {}))

    def deshacer(self, cq: dict) -> bool:
        """El botón «Deshacer»: vuelve a admitir a la persona o a dejarla escribir. True si el botón era suyo."""
        datos = cq.get("data") or ""
        if datos.startswith("vt:"):  # una cuenta vetada (ADR 0066)
            self.deshacer_veto(cq)
            return True
        if not datos.startswith("as:"):
            return False
        try:
            _, chat, uid, firma = datos.split(":")
            chat, uid = int(chat), int(uid)
        except ValueError:
            return True
        m = cq.get("message") or {}
        if cq["from"]["id"] != self.juanjo or not hmac.compare_digest(firma, self.firma(chat, uid)):
            return True
        callada = bool((self.vetos.leer().get(str(uid)) or {}).get("callada"))
        hecho = self.readmitir(chat, uid, callada)
        self.vistos.pop((chat, uid), None)
        if hecho:
            self.perdonados.add((chat, uid))  # no se le vuelve a tomar por nuevo ni por cuenta dormida
            if chat in self.grupos and str(uid) in self.vetos.leer():
                if callada:  # una cuenta recuperada vuelve a escribir en todos, la callara quien la callara
                    with self.vetos.cambiar() as lista:
                        if p := lista.get(str(uid)):
                            self.levantar(p)
                    self.vetados()
                else:
                    self.desvetar(self.grupos[chat], uid)
        self.registrar(f"antispam: deshecho {chat} {uid} ({'readmitido' if hecho else 'no se pudo'})")
        if m:
            self.tg("editMessageReplyMarkup", chat_id=m["chat"]["id"], message_id=m["message_id"],
                    reply_markup={"inline_keyboard": []})
            self.tg("sendMessage", chat_id=m["chat"]["id"], reply_parameters={"message_id": m["message_id"]},
                    text=("Hecho: puede volver a escribir en los grupos. Los mensajes borrados no vuelven."
                          if hecho and callada else
                          "Hecho: puede volver a entrar en el grupo. Los mensajes borrados no vuelven." if hecho else
                          "No se ha podido readmitir: Telegram no lo ha aceptado."))
        return True
