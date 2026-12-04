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

- o manda tres veces el mismo texto (las flechas de «J G», el mismo enlace de «Mente productiva»).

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
"""
from __future__ import annotations

import hashlib
import hmac
import html
import json
import re
import time
from datetime import datetime

REPETIDO = 3           # el mismo texto tantas veces, de alguien nuevo, es spam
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
# Cada regla, con lo que se le dice a Juanjo. La revisión semanal del spam (nas/spam.py, ADR 0064) cuenta cuántas veces
# actúa cada una, para proponer retirar las que llevan mucho sin actuar.
REGLAS = {
    "tanteo": "escribe solo «DD», el tanteo de las cuentas de spam",
    "escritura": "escribe en chino, japonés, coreano o cirílico",
    "nombre": "su nombre está en chino, japonés, coreano o cirílico",
    "credito": "vende créditos de API de IA o remite a su perfil",
    "bots": "menciona varios bots",
    "repetido": "manda tres veces el mismo mensaje",
    "entrada": "ha entrado con el nombre en chino, japonés, coreano o cirílico",
}
OTRO_BOT = re.compile(r"(?:@|t(?:elegram)?\.me/)[A-Za-z0-9_]{3,}bot\b", re.I)


USO = "antispam-reglas.jsonl"   # en datos/: cuándo ha actuado cada regla


def regla(porque: str) -> str:
    """La clave de REGLAS que corresponde a un motivo."""
    return next((k for k, v in REGLAS.items() if v == porque), "otra")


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
        self.autores: dict[int, set[int]] = {}   # grupo -> quién ha escrito alguna vez (del índice)
        self.cargado = 0.0
        # (grupo, persona) -> (momento, mensaje, texto normalizado) de lo que el bot le ha visto
        self.vistos: dict[tuple[int, int], list[tuple[float, int, str]]] = {}
        self.expulsados: set[tuple[int, int]] = set()

    def cargar(self) -> None:
        """Quién ha escrito alguna vez en cada grupo, del índice que se pone al día cada 15 minutos."""
        for g in self.grupos.values():
            ids = set()
            try:
                with open(g.datos / "mensajes.jsonl", encoding="utf-8") as f:
                    for linea in f:
                        try:
                            a = json.loads(linea).get("autor_id")
                        except ValueError:
                            continue
                        if a:
                            ids.add(int(a))
            except OSError:
                pass
            if ids or g.id not in self.autores:
                self.autores[g.id] = ids
        self.cargado = time.time()

    def nuevo(self, chat: int, uid: int, tope: int = NUEVO_MAX) -> bool:
        """Nunca había escrito en el grupo y el bot le ha visto como mucho «tope» mensajes."""
        if time.time() - self.cargado > RECARGA_S:
            self.cargar()
        if not self.autores.get(chat):
            return False  # sin la lista de quién ha escrito, no se puede saber quién es nuevo: no se actúa
        return uid not in self.autores[chat] and len(self.vistos.get((chat, uid), [])) <= tope

    def firma(self, chat: int, uid: int) -> str:
        return hmac.new(self.token.encode(), f"as:{chat}:{uid}".encode(), hashlib.sha256).hexdigest()[:10]

    def revisar(self, msg: dict) -> bool:
        """True si el mensaje era spam y se ha quitado: quien llama no hace nada más con él."""
        chat, de = msg["chat"]["id"], msg.get("from") or {}
        uid = de.get("id")
        if not uid or de.get("is_bot") or msg.get("sender_chat") or not self.grupos.get(chat):
            return False
        if (chat, uid) in self.expulsados:  # lo que llega después de expulsarle, en el mismo envío
            self.tg("deleteMessage", chat_id=chat, message_id=msg["message_id"])
            return True
        ahora = time.time()
        vistos = [v for v in self.vistos.get((chat, uid), []) if ahora - v[0] < 24 * 3600]
        texto = " ".join((msg.get("text") or msg.get("caption") or "").lower().split())
        vistos.append((ahora, msg["message_id"], texto))
        self.vistos[(chat, uid)] = vistos[-(NUEVO_MAX + 1):]
        nuevo = self.nuevo(chat, uid)
        porque = motivo(msg) if nuevo else None
        # El mismo texto tres veces (04-12-2026): en los cuatro primeros mensajes de cada autor de toda la historia de los
        # grupos no lo ha hecho nadie; las flechas de «J G» y el enlace de «Mente productiva» sí (ADR 0033)
        iguales = [m for _, m, x in vistos if texto and x == texto]
        if not porque and nuevo and len(iguales) >= REPETIDO:
            porque = REGLAS["repetido"]
        if not porque:
            return False
        estado = (self.tg("getChatMember", chat_id=chat, user_id=uid) or {}).get("status")
        if estado not in ("member", "restricted"):
            return False  # administradores, creador o quien ya no está: no se toca
        for m in set(iguales if porque == REGLAS["repetido"] else []) | {msg["message_id"]}:
            self.tg("deleteMessage", chat_id=chat, message_id=m)
        self.expulsar(chat, de, porque, msg)
        return True

    def expulsar(self, chat: int, de: dict, porque: str, msg: dict | None = None) -> None:
        echado = self.tg("banChatMember", chat_id=chat, user_id=de["id"], revoke_messages="true")
        self.expulsados.add((chat, de["id"]))
        g = self.grupos.get(chat)
        self.registrar(f"antispam: {g.clave}, expulsado {de['id']} ({porque})")
        self.apuntar(g, porque)
        self.avisar(g, de, msg, porque, bool(echado))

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
        """Quien entra en el grupo con el nombre en chino, japonés, coreano o cirílico sale en el momento."""
        chat = cambio["chat"]["id"]
        de = cambio["new_chat_member"].get("user") or {}
        antes, ahora = cambio["old_chat_member"]["status"], cambio["new_chat_member"]["status"]
        if (not self.grupos.get(chat) or de.get("is_bot") or antes not in ("left", "kicked")
                or ahora not in ("member", "restricted")):
            return
        nombre = " ".join(x for x in (de.get("first_name"), de.get("last_name")) if x)
        if len(ESCRITURA.findall(nombre)) < 2:
            return
        if time.time() - self.cargado > RECARGA_S:
            self.cargar()
        if not self.autores.get(chat) or de["id"] in self.autores[chat]:
            return  # ya había escrito en el grupo (o no se sabe): es de la casa
        self.expulsar(chat, de, REGLAS["entrada"])

    def avisar(self, g, de: dict, msg: dict | None, porque: str, echado: bool) -> None:
        if not self.juanjo:
            return
        nombre = " ".join(x for x in (de.get("first_name"), de.get("last_name")) if x) or str(de["id"])
        usuario = f" (@{de['username']})" if de.get("username") else ""
        if msg:
            texto = (msg.get("text") or msg.get("caption") or "[sin texto]").strip()
            hecho = "Mensaje borrado y persona expulsada." if echado else "Mensaje borrado; no se ha podido expulsar."
            cita = f"\n\n<blockquote>{html.escape(texto[:600])}</blockquote>"
        else:
            hecho = "Expulsada al entrar, sin haber escrito." if echado else "No se ha podido expulsar."
            cita = ""
        cuerpo = (f"<b>Spam quitado en {html.escape(g.nombre)}</b>\n"
                  f"{html.escape(nombre + usuario)}, id {de['id']}: {html.escape(porque)}.\n{hecho}{cita}")
        boton = {"inline_keyboard": [[{"text": "Deshacer", "callback_data":
                                       f"as:{g.id}:{de['id']}:{self.firma(g.id, de['id'])}"}]]} if echado else None
        self.tg("sendMessage", chat_id=self.juanjo, text=cuerpo, parse_mode="HTML",
                link_preview_options={"is_disabled": True}, **({"reply_markup": boton} if boton else {}))

    def deshacer(self, cq: dict) -> bool:
        """El botón «Deshacer»: vuelve a admitir a la persona. True si el botón era suyo."""
        datos = cq.get("data") or ""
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
        hecho = self.tg("unbanChatMember", chat_id=chat, user_id=uid, only_if_banned="true")
        self.expulsados.discard((chat, uid))
        self.vistos.pop((chat, uid), None)
        if hecho:
            self.autores.setdefault(chat, set()).add(uid)  # no se le vuelve a tomar por nuevo
        self.registrar(f"antispam: deshecho {chat} {uid} ({'readmitido' if hecho else 'no se pudo'})")
        if m:
            self.tg("editMessageReplyMarkup", chat_id=m["chat"]["id"], message_id=m["message_id"],
                    reply_markup={"inline_keyboard": []})
            self.tg("sendMessage", chat_id=m["chat"]["id"], reply_parameters={"message_id": m["message_id"]},
                    text=("Hecho: puede volver a entrar en el grupo. Los mensajes borrados no vuelven."
                          if hecho else "No se ha podido readmitir: Telegram no lo ha aceptado."))
        return True
