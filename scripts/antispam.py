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
                self.expulsar_vetado(chat, de)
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
        echado = self.tg("banChatMember", chat_id=chat, user_id=de["id"], revoke_messages="true")
        self.expulsados.add((chat, de["id"]))
        self.quitar_aviso(chat, de["id"])
        g = self.grupos.get(chat)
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
        if self.vetado(chat, de["id"]):
            self.expulsar_vetado(chat, de)
            return
        if (chat, de["id"]) in self.expulsados:
            return
        if time.time() - self.cargado > RECARGA_S:
            self.cargar()
        if de["id"] in self.autores.get(chat, set()):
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
            with self.vetos.cambiar() as lista:
                p = lista.get(uid)
                estreno = not p or bool(p.get("deshecho"))
                if estreno:
                    p = lista[uid] = {"fecha": datetime.now().astimezone().isoformat(timespec="seconds"),
                                      "por": quien["id"], "origen": [], "revisado": [], "libres": []}
                p["hasta"] = int(time.time()) + vetos.VETO_S
                p["libres"] = [c for c in p["libres"] if c != g.clave]
                for campo in ("origen", "revisado"):
                    p[campo] = sorted({*p[campo], g.clave})
            if estreno:
                self.registrar(f"antispam: {g.clave}, {uid} vetado en los demás grupos")
                autor = "la administración" if quien["id"] == ANONIMO else quien.get("first_name") or "la administración"
                self.avisar_veto(de, "Cuenta vetada", f"expulsada de {g.nombre} por {autor}. No podrá estar en los "
                                                      "otros grupos durante seis meses.")
        elif antes == "kicked" and ahora != "kicked" and uid in self.vetos.leer():
            with self.vetos.cambiar() as lista:
                if p := lista.get(uid):
                    p["origen"] = [c for c in p["origen"] if c != g.clave]
                    p["libres"] = sorted({*p["libres"], g.clave})
                    if not p["origen"]:
                        self.levantar(p)
            self.expulsados.discard((g.id, de["id"]))

    def vetado(self, chat: int, uid: int) -> dict | None:
        """Si no puede estar en este grupo por haber sido expulsada a mano de otro. En el de origen manda Telegram."""
        p, clave = self.vetos.leer().get(str(uid)), self.grupos[chat].clave
        return p if p and not p.get("deshecho") and clave not in p["origen"] and clave not in p["libres"] else None

    def expulsar_vetado(self, chat: int, de: dict) -> None:
        """Hasta que caduque el veto: Telegram la readmite solo ese día."""
        p, g = self.vetado(chat, de["id"]), self.grupos[chat]
        if not p or not self.tg("banChatMember", chat_id=chat, user_id=de["id"], until_date=p["hasta"]):
            return
        self.quitar_aviso(chat, de["id"])
        self.registrar(f"antispam: {g.clave}, expulsado {de['id']} (vetado)")
        self.avisar_veto(de, f"Cuenta vetada, fuera de {g.nombre}", "expulsada antes a mano de otro de los grupos.")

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
                        self.tg("unbanChatMember", chat_id=chat, user_id=int(uid), only_if_banned="true")
                        self.expulsados.discard((chat, int(uid)))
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
        texto = (f'Hola, <a href="tg://user?id={de["id"]}">{html.escape(nombre)}</a>. Para poder escribir en el '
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

    def avisar(self, g, de: dict, msg: dict | None, porque: str, echado: bool, detalle: str = "") -> None:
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
            # lo que la ha delatado (la descripción del perfil), para poder juzgarlo antes de pulsar «Deshacer»
            cita = f"\n\n<blockquote>{html.escape(detalle[:600])}</blockquote>" if detalle else ""
        cuerpo = (f"<b>Spam quitado en {html.escape(g.nombre)}</b>\n"
                  f"{html.escape(nombre + usuario)}, id {de['id']}: {html.escape(porque)}.\n{hecho}{cita}")
        boton = {"inline_keyboard": [[{"text": "Deshacer", "callback_data":
                                       f"as:{g.id}:{de['id']}:{self.firma(g.id, de['id'])}"}]]} if echado else None
        self.tg("sendMessage", chat_id=self.juanjo, text=cuerpo, parse_mode="HTML",
                link_preview_options={"is_disabled": True}, **({"reply_markup": boton} if boton else {}))

    def deshacer(self, cq: dict) -> bool:
        """El botón «Deshacer»: vuelve a admitir a la persona. True si el botón era suyo."""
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
