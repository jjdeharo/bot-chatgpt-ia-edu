# SPDX-License-Identifier: AGPL-3.0-or-later
"""El antispam de los grupos (ADR 0033), con los casos reales de la semana del 31-10-2026.

Sin red y sin Telegram: las llamadas se apuntan en una lista.

    python -m unittest pruebas/test_antispam.py
"""
import json
import sys
import tempfile
import time
import unittest
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "scripts"))
import antispam  # noqa: E402
import grupos  # noqa: E402

JUANJO = 111
GRUPO = grupos.TODOS["vce"]
VETERANO = 222


class TelegramFalso:
    def __init__(self, estado="member"):
        self.llamadas, self.estado = [], estado

    def __call__(self, metodo, **params):
        self.llamadas.append((metodo, params))
        if metodo == "getChatMember":
            return {"status": self.estado}
        if metodo == "getChat":  # la descripción del perfil de quien entra
            return {"id": params["chat_id"], "bio": getattr(self, "bio", "")}
        if metodo == "getStickerSet":
            return {"title": getattr(self, "paquete", "Baby Yoda")}
        if metodo == "sendMessage" and getattr(self, "mensaje", None):
            return self.mensaje
        return True

    def metodos(self):
        return [m for m, _ in self.llamadas]


def mensaje(uid, texto, nombre="Persona", n=1):
    return {"message_id": n, "chat": {"id": GRUPO.id, "type": "supergroup"},
            "from": {"id": uid, "first_name": nombre, "is_bot": False}, "text": texto}


def foto(uid, n, hace=0, chat=None, **mas):
    return {"message_id": n, "chat": {"id": chat or GRUPO.id, "type": "supergroup"}, "date": int(time.time()) - hace,
            "from": {"id": uid, "first_name": "Persona", "is_bot": False}, "photo": [{"file_unique_id": f"f{n}"}], **mas}


def sticker(uid, n, hace=0):
    m = foto(uid, n, hace, sticker={"file_unique_id": "s1", "set_name": "paquete"})
    del m["photo"]
    return m


def entra(uid, nombre, antes="left", ahora="member", chat=None):
    return {"chat": {"id": chat or GRUPO.id}, "old_chat_member": {"status": antes},
            "new_chat_member": {"status": ahora, "user": {"id": uid, "first_name": nombre, "is_bot": False}}}


def pulsa(quien, chat, uid, n):
    return {"id": "cq", "from": {"id": quien}, "data": f"vf:{chat}:{uid}:{n}", "message": {}}


class Antispam(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        datos = Path(self.dir.name) / "vce"
        datos.mkdir()
        (datos / "mensajes.jsonl").write_text(json.dumps({"id": 1, "autor_id": VETERANO}) + "\n")
        self.antes = grupos.DATOS
        grupos.DATOS = Path(self.dir.name)
        self.tg = TelegramFalso()
        self.a = antispam.Antispam(self.tg, "token", JUANJO, lambda t: None, [GRUPO])

    def tearDown(self):
        grupos.DATOS = self.antes
        self.dir.cleanup()

    def test_saludo_en_chino_de_alguien_nuevo(self):
        """«大家好» de PLus005, antes del anuncio (vceduca, 04-11-2026): fuera, con aviso a Juanjo."""
        self.assertTrue(self.a.revisar(mensaje(333, "大家好", "PLus005•Pro007全模不降智90%缓存")))
        self.assertIn("deleteMessage", self.tg.metodos())
        self.assertIn("banChatMember", self.tg.metodos())
        aviso = [p for m, p in self.tg.llamadas if m == "sendMessage"][0]
        self.assertEqual(aviso["chat_id"], JUANJO)
        self.assertIn("Deshacer", json.dumps(aviso["reply_markup"]))

    def test_varios_bots(self):
        """muqin (eXeLearning, 30-10-2026): tres bots seguidos, sin chino."""
        self.assertTrue(self.a.revisar(mensaje(333, "@xcb1cv5fdbot  @dsfsfds56bot  @cxvxcrfdsfbot", "muqin")))

    def test_tanteo_dd(self):
        """«DD» de Hgd Gg y Bn Ggh (vceduca, 24-11-2026) y «dd» de Ali's Nn (eXeLearning, 25-11-2026):
        nombres latinos sin sentido que tantean si pueden escribir antes del anuncio."""
        self.assertTrue(self.a.revisar(mensaje(333, "DD", "Hgd Gg")))
        self.assertTrue(self.a.revisar(mensaje(334, " dd ", "Ali's Nn")))
        self.assertTrue(self.a.revisar(mensaje(335, "ddd", "Bn Ggh")))
        self.assertIn("banChatMember", self.tg.metodos())

    def test_mensajes_cortos_corrientes_no(self):
        """Primeros mensajes cortos legítimos de la historia de los grupos, y «DD» de quien ya escribía."""
        for n, texto in enumerate(["Ok", "Sí", "hi", "Yo", "/", "+1", "👍", "Dd y más", "dD?"]):
            self.assertFalse(self.a.revisar(mensaje(400 + n, texto)), texto)
        self.assertFalse(self.a.revisar(mensaje(VETERANO, "DD")))
        self.assertNotIn("banChatMember", self.tg.metodos())

    def test_un_bot_solo_no(self):
        """«/donate@AntiUserbotsBot» o «@askplexbot» de alguien nuevo: legítimos en la historia de los grupos."""
        self.assertFalse(self.a.revisar(mensaje(333, "/donate@AntiUserbotsBot")))
        self.assertFalse(self.a.revisar(mensaje(334, "Probad @askplexbot")))

    def test_texto_corriente_de_alguien_nuevo(self):
        self.assertFalse(self.a.revisar(mensaje(333, "¡Hola, compañeros! Os comparto algo por si a alguien le sirve.")))
        self.assertNotIn("banChatMember", self.tg.metodos())

    def test_quien_ya_habia_escrito(self):
        self.assertFalse(self.a.revisar(mensaje(VETERANO, "大家好")))

    def test_administradores_no(self):
        self.tg.estado = "administrator"
        self.assertFalse(self.a.revisar(mensaje(333, "大家好")))
        self.assertNotIn("banChatMember", self.tg.metodos())

    def test_lo_que_llega_despues_de_expulsarle(self):
        """Lo que manda en el mismo envío, después de la expulsión, también se borra."""
        self.assertTrue(self.a.revisar(mensaje(333, "大家好", "Tubai", 1)))
        self.assertTrue(self.a.revisar(mensaje(333, "otro mensaje", "Tubai", 2)))
        borrados = {p["message_id"] for m, p in self.tg.llamadas if m == "deleteMessage"}
        self.assertEqual(borrados, {1, 2})

    def test_mismo_texto_tres_veces(self):
        """Las flechas de «J G» (ChatGPT-IA-edu, 02-11-2026), una cada dos minutos: a la tercera, fuera, y las tres borradas."""
        echado = [self.a.revisar(mensaje(333, "⬇️⬇️⬇️⬇️", "J G", n)) for n in range(1, 4)]
        self.assertEqual(echado, [False, False, True])
        borrados = {p["message_id"] for m, p in self.tg.llamadas if m == "deleteMessage"}
        self.assertEqual(borrados, {1, 2, 3})

    def test_mismo_enlace_con_otras_mayusculas(self):
        enlace = "https://www.facebook.com/share/r/1FRN8HySUR/"
        self.assertFalse(self.a.revisar(mensaje(333, enlace, "Mente productiva", 1)))
        self.assertFalse(self.a.revisar(mensaje(333, enlace + " ", "Mente productiva", 2)))
        self.assertTrue(self.a.revisar(mensaje(333, enlace.upper(), "Mente productiva", 3)))

    def test_mensajes_distintos_o_sin_texto(self):
        """Quien se presenta en varios mensajes, o manda fotos sin texto, no cuenta como repetido."""
        for n, t in enumerate(["Hola", "Soy profe de FP", "¿Alguien usa NotebookLM?", "Gracias"], 1):
            self.assertFalse(self.a.revisar(mensaje(333, t, n=n)))
        for n in range(5, 8):
            self.assertFalse(self.a.revisar(mensaje(444, "", n=n)))
        self.assertNotIn("banChatMember", self.tg.metodos())

    def indice(self, uid, *dias):
        """Pone en el índice mensajes de esa persona de hace tantos días."""
        with open(Path(self.dir.name) / "vce" / "mensajes.jsonl", "a") as f:
            for d in dias:
                fecha = datetime.fromtimestamp(time.time() - d * 86400).astimezone().isoformat(timespec="minutes")
                f.write(json.dumps({"id": 2, "autor_id": uid, "fecha": fecha}) + "\n")
        self.a.cargar()

    def borrados(self):
        return {p["message_id"] for m, p in self.tg.llamadas if m == "deleteMessage"}

    def test_sticker_con_el_anuncio_en_el_titulo(self):
        """«Grace Dahlia» (eXeLearning, 23-12-2026): nombre latino, sin texto, y el anuncio en el título del paquete."""
        self.tg.paquete = "加.入.足.球.群👉 @zuqiu200"
        self.assertTrue(self.a.revisar(sticker(333, 1)))
        self.assertIn("banChatMember", self.tg.metodos())
        self.assertFalse(self.a.revisar(sticker(VETERANO, 2)))

    def test_mismo_sticker_cada_13_minutos(self):
        """A la tercera, aunque el índice ya haya recogido los dos primeros (antes dejaba de contar como nueva)."""
        self.assertFalse(self.a.revisar(sticker(333, 1, 26 * 60)))
        self.assertFalse(self.a.revisar(sticker(333, 2, 13 * 60)))
        self.indice(333, 26 / 1440, 13 / 1440)
        self.assertTrue(self.a.revisar(sticker(333, 3)))
        self.assertEqual(self.borrados(), {1, 2, 3})

    def test_sticker_corriente(self):
        self.assertFalse(any(self.a.revisar(sticker(333, n)) for n in (1, 2)))
        self.assertNotIn("banChatMember", self.tg.metodos())

    def test_dos_fotos_de_una_cuenta_dormida(self):
        """«Iván Oporto» (eXeLearning, 23-12-2026): un «Gracias» en 2023 y dos fotos de un casino falso en 13 segundos.
        Se borran las fotos y no lo que escribió antes; se queda sin escribir en los cuatro grupos, y la tercera foto también cae."""
        self.indice(333, 1000)
        self.assertFalse(self.a.revisar(foto(333, 1, 13)))
        self.assertTrue(self.a.revisar(foto(333, 2)))
        self.assertTrue(self.a.revisar(foto(333, 3)))
        self.assertEqual(self.borrados(), {1, 2, 3})
        self.assertNotIn("banChatMember", self.tg.metodos())  # se queda sin poder escribir (26-12-2026)
        self.assertIn("restrictChatMember", self.tg.metodos())
        lista = json.loads((Path(self.dir.name) / "vetados.json").read_text())
        self.assertEqual((lista["333"]["origen"], lista["333"]["callada"]), (["vce"], True))

    def test_dos_fotos_de_quien_nunca_habia_escrito(self):
        """«Helena Garcia» (ChatGPT-IA-edu, 19-12-2026), también si el índice ya ha recogido la primera."""
        self.assertFalse(self.a.revisar(foto(333, 1, 1)))
        self.indice(333, 1 / 86400)
        self.assertTrue(self.a.revisar(foto(333, 2)))

    def test_fotos_corrientes(self):
        """Quien escribió hace menos de 90 días, quien explica las fotos, quien las manda separadas y la foto suelta."""
        self.indice(333, 400, 30)
        self.assertFalse(any(self.a.revisar(foto(333, n)) for n in (1, 2, 3)))
        self.assertFalse(self.a.revisar(mensaje(444, "Me sale este error", n=4)))
        self.assertFalse(any(self.a.revisar(foto(444, n)) for n in range(5, 12)))
        self.assertFalse(self.a.revisar(foto(555, 12, caption="Mirad")))
        self.assertFalse(self.a.revisar(foto(555, 13)))
        self.assertFalse(self.a.revisar(foto(666, 14, 600)))
        self.assertFalse(self.a.revisar(foto(666, 15)))
        self.assertNotIn("banChatMember", self.tg.metodos())

    def test_deshacer_las_fotos_quita_tambien_el_veto(self):
        self.a.revisar(foto(333, 1))
        self.assertTrue(self.a.revisar(foto(333, 2)))
        datos = f"as:{GRUPO.id}:333:{self.a.firma(GRUPO.id, 333)}"
        self.a.deshacer({"from": {"id": JUANJO}, "data": datos, "message": {}})
        self.assertTrue(json.loads((Path(self.dir.name) / "vetados.json").read_text())["333"]["deshecho"])
        self.a.cargar()  # ni al volver a leer el índice se la toma otra vez por nueva
        self.assertFalse(any(self.a.revisar(foto(333, n)) for n in (3, 4)))

    MUDA = "¡Nuestro chat «Vibе Coding Educativo» se muda! ‼️\n\nPara seguir chateandо, pulsa el botón dе abajo."
    BOTON = {"link_preview_options": {"url": "https://t.me/Fava562bot?startapp=eyJ0IjoiVmliZSJ9&v=2"}}

    def test_el_chat_se_muda_desde_la_cuenta_robada_de_un_veterano(self):
        """25 y 26-12-2026, en los cuatro grupos: quien lo manda se queda sin poder escribir, sin salir ni perder lo suyo de
        antes, también en los demás, y en el grupo queda un aviso que cita a cada uno. Vale en cualquier idioma y sin letras
        cirílicas."""
        for uid, texto in ((VETERANO, self.MUDA), (333, "The chat is moving to a new group. Tap Launch")):
            self.assertTrue(self.a.revisar({**mensaje(uid, texto, n=uid), **self.BOTON}))
            self.assertIn(uid, self.borrados())
            limite = [p for m, p in self.tg.llamadas if m == "restrictChatMember"][-1]
            self.assertEqual((limite["user_id"], any(limite["permissions"].values())), (uid, False))
            self.assertTrue(json.loads((Path(self.dir.name) / "vetados.json").read_text())[str(uid)]["callada"])
        self.assertNotIn("banChatMember", self.tg.metodos())
        avisos = [p for m, p in self.tg.llamadas if m == "sendMessage" and p["chat_id"] == GRUPO.id]
        self.assertEqual(len(avisos), 2)
        for uid, p in zip((VETERANO, 333), avisos):
            self.assertIn(f"tg://user?id={uid}", p["text"])
            self.assertEqual(p["parse_mode"], "HTML")
        self.assertIn("cuenta robada", [p for m, p in self.tg.llamadas if m == "sendMessage"][-1]["text"])

    def test_el_aviso_de_cuenta_robada_cita_por_el_usuario_o_por_el_nombre(self):
        for de, cita in (({"id": 333, "first_name": "Rober", "username": "rober_x"}, "@rober_x, se ha"),
                         ({"id": 333, "first_name": "A<b"}, '<a href="tg://user?id=333">A&lt;b</a>, se ha'),
                         ({"id": 444, "first_name": "Ana"}, '<a href="tg://user?id=444">Ana</a>, se ha')):
            self.a.avisar_robada(GRUPO.id, de)
            self.assertTrue([p for m, p in self.tg.llamadas if m == "sendMessage"][-1]["text"].startswith(cita))
            self.assertIn("No podrás escribir hasta", self.tg.llamadas[-1][1]["text"])

    def test_el_chat_se_muda_de_quien_acaba_de_entrar(self):
        """Una cuenta que ha entrado hoy para mandarlo no es de un miembro: sale."""
        self.a.avisos[(GRUPO.id, 333)] = (time.time() - 60, 4)
        self.assertTrue(self.a.revisar({**mensaje(333, self.MUDA), **self.BOTON}))
        self.assertIn("banChatMember", self.tg.metodos())
        self.assertNotIn("restrictChatMember", self.tg.metodos())

    def test_el_aviso_va_al_tema_y_sustituye_solo_al_de_la_misma_persona(self):
        self.tg.mensaje = {"message_id": 70}
        self.a.revisar({**mensaje(333, self.MUDA), **self.BOTON, "is_topic_message": True, "message_thread_id": 9})
        self.assertEqual([p.get("message_thread_id") for m, p in self.tg.llamadas
                          if m == "sendMessage" and p["chat_id"] == GRUPO.id], [9])
        self.assertNotIn(70, self.borrados())
        self.tg.mensaje = {"message_id": 71}
        self.a.revisar({**mensaje(334, self.MUDA), **self.BOTON})
        self.assertNotIn(70, self.borrados())
        self.tg.mensaje = {"message_id": 72}
        self.a.avisar_robada(GRUPO.id, {"id": 333, "first_name": "Persona"})
        self.assertIn(70, self.borrados())
        self.assertNotIn(71, self.borrados())

    def test_si_no_se_la_puede_limitar_sale(self):
        real = self.tg.__call__
        self.a.tg = lambda m, **p: False if m == "restrictChatMember" else real(m, **p)
        self.assertTrue(self.a.revisar({**mensaje(VETERANO, self.MUDA), **self.BOTON}))
        self.assertIn("banChatMember", self.tg.metodos())

    def test_el_chat_se_muda_readmitido_y_otra_vez(self):
        self.a.perdonados.add((GRUPO.id, VETERANO))
        self.assertTrue(self.a.revisar({**mensaje(VETERANO, self.MUDA), **self.BOTON}))

    def test_quien_avisa_del_ataque_se_queda(self):
        """Reenviado o copiado: se borra el mensaje, y la persona no sale."""
        self.assertTrue(self.a.revisar({**mensaje(VETERANO, self.MUDA, n=5), **self.BOTON, "forward_origin": {"type": "user"}}))
        self.assertTrue(self.a.revisar(mensaje(VETERANO, "Ojo con esto: " + self.MUDA, n=6)))
        self.assertEqual(self.borrados(), {5, 6})
        self.assertNotIn("banChatMember", self.tg.metodos())
        self.assertIn("sigue en el grupo", self.tg.llamadas[-1][1]["text"])

    def test_vistas_previas_corrientes(self):
        """Una web con la vista previa cambiada, un mensaje de un grupo y una miniaplicación con el enlace a la vista."""
        for url, texto in (("https://bilateria.org/", "Mirad"), ("https://t.me/vceduca/5", "Lo dije aquí"),
                           ("https://t.me/IAEducativa_bot?start=ayuda", "Preguntad al bot"),
                           ("https://t.me/durgerbot?startapp=x", "Probad https://t.me/durgerbot?startapp=x")):
            self.assertFalse(self.a.revisar({**mensaje(VETERANO, texto), "link_preview_options": {"url": url}}))
        self.assertFalse(self.a.revisar(mensaje(VETERANO, "La palabra «чат» es chat en ruso, y µg y Ω no son cirílicos")))

    def test_quien_escribe_mas_de_tres_mensajes_deja_de_ser_nuevo(self):
        self.indice(333, 0.1, 0.1, 0.1, 0.1)
        self.assertFalse(self.a.revisar(mensaje(333, "DD")))

    def test_veterano_que_repite(self):
        self.assertFalse(any(self.a.revisar(mensaje(VETERANO, "ok", n=n)) for n in range(1, 4)))

    def test_entrada_con_nombre_cirilico(self):
        cambio = {"chat": {"id": GRUPO.id}, "old_chat_member": {"status": "left"},
                  "new_chat_member": {"status": "member", "user": {"id": 333, "first_name": "Антон", "is_bot": False}}}
        self.a.entrada(cambio)
        self.assertIn("banChatMember", self.tg.metodos())

    def test_entrada_de_quien_ya_habia_escrito(self):
        cambio = {"chat": {"id": GRUPO.id}, "old_chat_member": {"status": "left"},
                  "new_chat_member": {"status": "member", "user": {"id": VETERANO, "first_name": "科汉", "is_bot": False}}}
        self.a.entrada(cambio)
        self.assertNotIn("banChatMember", self.tg.metodos())

    def test_entrada_con_nombre_corriente(self):
        """Quien entra por primera vez con un nombre corriente no sale: pasa la verificación (ADR 0065)."""
        self.a.entrada(entra(333, "Ana"))
        self.assertNotIn("banChatMember", self.tg.metodos())
        self.assertEqual(self.tg.metodos(), ["getChat", "restrictChatMember", "sendMessage"])

    def test_entrada_con_perfil_de_reventa_de_api(self):
        """«David Green», miembro de ChatGPT-IA-edu el 04-12-2026: nombre corriente y el perfil anunciando su tienda."""
        self.tg.bio = "中转站：https://api.example.com/?s=w82 交流群：https://t.me/+abc"
        self.a.entrada(entra(333, "David Green"))
        self.assertIn("banChatMember", self.tg.metodos())
        self.assertNotIn("restrictChatMember", self.tg.metodos())  # sin prueba
        aviso = [p for m, p in self.tg.llamadas if m == "sendMessage" and p["chat_id"] == JUANJO][0]
        self.assertIn("descripción del perfil", aviso["text"])
        self.assertIn("中转站", aviso["text"])  # lo que la delata, para juzgar antes de «Deshacer»

    def test_entrada_con_perfil_que_vende_creditos(self):
        self.tg.bio = "GPT x0.03 / Claude x0.4 — fast and stable endpoint"
        self.a.entrada(entra(333, "Paul Roberts"))
        self.assertIn("banChatMember", self.tg.metodos())

    def test_entrada_con_perfil_corriente(self):
        """Las descripciones de verdad de los grupos («Professor de Física i Química», en euskera, con precios…)."""
        for bio in ("Professor de Física i Química", "Piztu dezagun bizitza! Elkarrikin jateko prest? 😂",
                    "Docente de matemáticas. Clases x2 por semana", "Ver mi perfil en LinkedIn"):
            self.tg.llamadas.clear()
            self.tg.bio = bio
            self.a.pendientes.clear()
            self.a.entrada(entra(333, "Ana"))
            self.assertNotIn("banChatMember", self.tg.metodos(), bio)
            self.assertIn("restrictChatMember", self.tg.metodos(), bio)

    def test_quien_ya_habia_escrito_no_se_le_mira_el_perfil(self):
        self.tg.bio = "卡网：aizh666.com 频道@aizhanghao666"
        self.a.entrada(entra(VETERANO, "Rosa"))
        self.assertNotIn("banChatMember", self.tg.metodos())

    def test_deshacer(self):
        self.a.revisar(mensaje(333, "大家好"))
        datos = f"as:{GRUPO.id}:333:{self.a.firma(GRUPO.id, 333)}"
        ajeno = {"from": {"id": 999}, "data": datos, "message": {}}
        self.assertTrue(self.a.deshacer(ajeno))
        self.assertNotIn("unbanChatMember", self.tg.metodos())  # solo Juanjo
        falso = {"from": {"id": JUANJO}, "data": f"as:{GRUPO.id}:333:0000000000", "message": {}}
        self.a.deshacer(falso)
        self.assertNotIn("unbanChatMember", self.tg.metodos())  # con la firma mal, nada
        self.assertTrue(self.a.deshacer({"from": {"id": JUANJO}, "data": datos, "message": {}}))
        self.assertIn("unbanChatMember", self.tg.metodos())
        self.assertFalse(self.a.revisar(mensaje(333, "大家好", n=9)))  # readmitido: ya no cuenta como nuevo

    def test_reventa_de_creditos_de_api(self):
        """Susan Thompson en ChatGPT-IA-edu (04-12-2026): inglés, nombre latino, sin bots ni chino."""
        anuncio = ("💰 GPT x0.03 · stable ~1s first token\n💰 GPT x0.05 · full-strength, no downgrade\n"
                   "💰 Claude Kiro x0.05\n💰 CCM x0.7 · full-strength, genuine signatures\n"
                   "🎁 Free test credit on signup — check my profile for the link")
        self.assertTrue(self.a.revisar(mensaje(333, anuncio, "Susan Thompson ⭐")))
        self.assertIn("banChatMember", self.tg.metodos())

    def test_remite_a_su_perfil(self):
        self.assertTrue(self.a.revisar(mensaje(333, "Cheap API access, see my bio", "Amanda Thompson")))

    def test_precios_y_perfil_corrientes(self):
        """Lo que escribe la gente en los grupos: un multiplicador suelto o «mi perfil» no cuentan."""
        for n, texto in enumerate(["y las tarjetas gráficas?... a x2 de su precio? buahhh",
                                   "Claro, no es lo mismo 5MB x 2",
                                   "Alguien sabe porque cuando le doy a explorar en mi perfil de chatgpt no se abre",
                                   "Uso Claude con un plan x5"]):
            self.assertFalse(self.a.revisar(mensaje(333 + n, texto, n=n)))
        self.assertNotIn("banChatMember", self.tg.metodos())

    def test_veterano_con_precios(self):
        """Quien ya había escrito puede comparar precios: «GPT x0.03 y Claude x0.05»."""
        self.assertFalse(self.a.revisar(mensaje(VETERANO, "GPT x0.03 y Claude x0.05, check my profile")))

    def test_apunta_la_regla_sin_datos_de_la_persona(self):
        """Lo que lee la revisión semanal del spam (ADR 0064): fecha, grupo y regla; ni nombre ni id."""
        self.a.revisar(mensaje(333, "大家好", "Tubai"))
        filas = [json.loads(x) for x in (Path(self.dir.name) / antispam.USO).read_text().splitlines()]
        self.assertEqual([(f["grupo"], f["regla"]) for f in filas], [("vce", "escritura")])
        self.assertNotIn("333", json.dumps(filas))

    def test_cada_motivo_tiene_su_regla(self):
        for clave, texto in antispam.REGLAS.items():
            self.assertEqual(antispam.regla(texto), clave)

    def test_otros_botones_no_son_suyos(self):
        self.assertFalse(self.a.deshacer({"from": {"id": JUANJO}, "data": "val:+"}))


if __name__ == "__main__":
    unittest.main()


class Verificacion(unittest.TestCase):
    """Lo que hacía AntiUserbotsBot, medido en el registro de administradores el 04-12-2026 (ADR 0065)."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        for clave in ("vce", "edumedia"):
            (Path(self.dir.name) / clave).mkdir()
        (Path(self.dir.name) / "vce" / "mensajes.jsonl").write_text(json.dumps({"id": 1, "autor_id": VETERANO}) + "\n")
        self.antes = grupos.DATOS
        grupos.DATOS = Path(self.dir.name)
        self.tg = TelegramFalso()
        self.tg.mensaje = {"message_id": 77}
        self.a = antispam.Antispam(self.tg, "token", JUANJO, lambda t: None, [GRUPO, grupos.TODOS["edumedia"]])

    def tearDown(self):
        grupos.DATOS = self.antes
        self.dir.cleanup()

    def llamadas(self, metodo):
        return [p for m, p in self.tg.llamadas if m == metodo]

    def test_quita_el_permiso_y_pregunta(self):
        self.a.entrada(entra(333, "Ana <b>"))
        limita = self.llamadas("restrictChatMember")[0]
        self.assertFalse(any(limita["permissions"].values()))
        pregunta = self.llamadas("sendMessage")[0]
        self.assertEqual(pregunta["chat_id"], GRUPO.id)
        self.assertIn("Ana &lt;b&gt;", pregunta["text"])
        botones = pregunta["reply_markup"]["inline_keyboard"][0]
        self.assertEqual(len(botones), 4)
        bueno = self.a.pendientes[(GRUPO.id, 333)]["bueno"]
        self.assertIn(antispam.EMOJIS[bueno][1], pregunta["text"])
        self.assertIn(f"vf:{GRUPO.id}:333:{bueno}", [b["callback_data"] for b in botones])

    def test_acierta(self):
        self.a.entrada(entra(333, "Ana"))
        bueno = self.a.pendientes[(GRUPO.id, 333)]["bueno"]
        self.tg.llamadas.clear()
        self.assertTrue(self.a.respuesta(pulsa(333, GRUPO.id, 333, bueno)))
        self.assertTrue(all(self.llamadas("restrictChatMember")[0]["permissions"].values()))
        self.assertNotIn("banChatMember", self.tg.metodos())
        self.assertIn("deleteMessage", self.tg.metodos())
        self.assertNotIn((GRUPO.id, 333), self.a.pendientes)

    def test_falla(self):
        self.a.entrada(entra(333, "Ana"))
        bueno = self.a.pendientes[(GRUPO.id, 333)]["bueno"]
        malo = next(n for n in range(len(antispam.EMOJIS)) if n != bueno)
        self.a.respuesta(pulsa(333, GRUPO.id, 333, malo))
        fuera = self.llamadas("banChatMember")[0]
        self.assertGreaterEqual(fuera["until_date"] - antispam.time.time(), 30)  # menos de 30 s sería para siempre
        self.assertLess(fuera["until_date"] - antispam.time.time(), 60)

    def test_no_contesta(self):
        self.a.entrada(entra(333, "Ana"))
        self.a.vencidos()
        self.assertNotIn("banChatMember", self.tg.metodos())
        self.a.pendientes[(GRUPO.id, 333)]["hasta"] = 0
        self.a.vencidos()
        self.assertIn("banChatMember", self.tg.metodos())
        self.assertIn("deleteMessage", self.tg.metodos())
        self.assertEqual(self.a.pendientes, {})

    def test_pulsa_otra_persona(self):
        self.a.entrada(entra(333, "Ana"))
        bueno = self.a.pendientes[(GRUPO.id, 333)]["bueno"]
        self.a.respuesta(pulsa(444, GRUPO.id, 333, bueno))
        self.assertIn((GRUPO.id, 333), self.a.pendientes)
        self.assertEqual(len(self.llamadas("restrictChatMember")), 1)  # solo la de quitarle el permiso
        self.assertIn("text", self.llamadas("answerCallbackQuery")[0])

    def test_se_va_a_medias(self):
        self.a.entrada(entra(333, "Ana"))
        cambio = entra(333, "Ana", antes="restricted", ahora="restricted")
        cambio["new_chat_member"]["is_member"] = False
        self.a.entrada(cambio)
        self.assertEqual(self.a.pendientes, {})
        self.assertIn("deleteMessage", self.tg.metodos())
        self.assertNotIn("banChatMember", self.tg.metodos())

    def test_el_cambio_que_hace_el_propio_bot_no_cuenta(self):
        self.a.entrada(entra(333, "Ana"))
        self.a.entrada(entra(333, "Ana", antes="member", ahora="restricted"))
        self.assertEqual(len(self.llamadas("sendMessage")), 1)

    def test_sobrevive_a_un_reinicio(self):
        self.a.entrada(entra(333, "Ana"))
        otro = antispam.Antispam(TelegramFalso(), "token", JUANJO, lambda t: None, [GRUPO])
        self.assertIn((GRUPO.id, 333), otro.pendientes)
        otro.pendientes[(GRUPO.id, 333)]["hasta"] = 0
        otro.vencidos()
        self.assertIn("banChatMember", otro.tg.metodos())

    def test_quien_ya_habia_escrito_no_pasa_la_prueba(self):
        self.a.entrada(entra(VETERANO, "Rosa"))
        self.assertEqual(self.tg.llamadas, [])

    def test_quien_entra_ya_limitado_no_se_toca(self):
        """Un administrador le había limitado: devolverle los permisos al acertar se los quitaría."""
        self.a.entrada(entra(333, "Ana", ahora="restricted"))
        self.assertEqual(self.tg.metodos(), ["getChat"])  # solo se le mira el perfil, que es corriente

    def test_en_todos_los_grupos_sin_mirar_si_hay_otro_bot(self):
        """07-12-2026: se preguntaba por AntiUserbotsBot y, si Telegram daba error, la entrada se quedaba sin prueba."""
        for chat in (GRUPO.id, grupos.TODOS["edumedia"].id):
            self.tg.llamadas.clear()
            self.a.entrada(entra(333, "Ana", chat=chat))
            self.assertIn((chat, 333), self.a.pendientes)
            self.assertNotIn("getChatMember", self.tg.metodos())

    def test_nombre_cirilico_sale_sin_prueba_y_una_sola_vez(self):
        self.a.entrada(entra(333, "Антон"))
        self.a.entrada(entra(333, "Антон", antes="kicked", ahora="restricted"))
        self.assertEqual(self.tg.metodos().count("banChatMember"), 1)
        self.assertNotIn("sendMessage", [m for m, p in self.tg.llamadas if p.get("chat_id") == GRUPO.id])

    def test_resultado_sin_datos_de_la_persona(self):
        self.a.entrada(entra(333, "Ana"))
        self.a.respuesta(pulsa(333, GRUPO.id, 333, self.a.pendientes[(GRUPO.id, 333)]["bueno"]))
        filas = (Path(self.dir.name) / antispam.RESULTADOS).read_text()
        self.assertIn("superada", filas)
        self.assertNotIn("333", filas)
        self.assertNotIn("Ana", filas)

    def aviso(self, uid, mid=90):
        """El aviso de Telegram «se unió al grupo»."""
        return {"message_id": mid, "chat": {"id": GRUPO.id, "type": "supergroup"},
                "from": {"id": uid, "first_name": "Ashley", "is_bot": False},
                "new_chat_members": [{"id": uid, "first_name": "Ashley", "is_bot": False}]}

    def borrado(self, mid=90):
        return ("deleteMessage", {"chat_id": GRUPO.id, "message_id": mid}) in self.tg.llamadas

    def test_el_aviso_de_entrada_se_queda_si_pasa_la_prueba(self):
        """Juanjo, 04-12-2026: «no sale que la persona se ha apuntado». Se ve quién entra, si pasa la prueba."""
        self.assertTrue(self.a.revisar(self.aviso(333)))
        self.a.entrada(entra(333, "Ashley"))
        bueno = self.a.pendientes[(GRUPO.id, 333)]["bueno"]
        self.a.respuesta(pulsa(333, GRUPO.id, 333, bueno))
        self.assertFalse(self.borrado())
        self.assertNotIn("banChatMember", self.tg.metodos())

    def test_el_aviso_de_quien_pasa_la_prueba_y_manda_spam_se_borra(self):
        """Paul Roberts, ChatGPT-IA-edu, 04-12-2026: pasó la prueba y a los 18 s vendió créditos de API."""
        self.a.revisar(self.aviso(333))
        self.a.entrada(entra(333, "Paul"))
        bueno = self.a.pendientes[(GRUPO.id, 333)]["bueno"]
        self.a.respuesta(pulsa(333, GRUPO.id, 333, bueno))
        self.assertFalse(self.borrado())
        spam = {"message_id": 95, "chat": {"id": GRUPO.id, "type": "supergroup"},
                "from": {"id": 333, "first_name": "Paul", "is_bot": False},
                "text": "GPT x0.03 / Claude x0.4 — fast and stable endpoint, details in my bio."}
        self.assertTrue(self.a.revisar(spam))
        self.assertTrue(self.borrado())

    def test_el_aviso_que_llega_despues_de_la_pregunta_tambien_se_queda(self):
        self.a.entrada(entra(333, "Ashley"))
        self.a.revisar(self.aviso(333))
        bueno = self.a.pendientes[(GRUPO.id, 333)]["bueno"]
        self.a.respuesta(pulsa(333, GRUPO.id, 333, bueno))
        self.assertFalse(self.borrado())

    def test_el_aviso_de_entrada_se_borra_si_falla(self):
        self.a.revisar(self.aviso(333))
        self.a.entrada(entra(333, "Ashley"))
        bueno = self.a.pendientes[(GRUPO.id, 333)]["bueno"]
        self.a.respuesta(pulsa(333, GRUPO.id, 333, next(n for n in range(len(antispam.EMOJIS)) if n != bueno)))
        self.assertTrue(self.borrado())

    def test_el_aviso_de_entrada_se_borra_si_no_contesta_aunque_se_reinicie(self):
        self.a.entrada(entra(333, "Ashley"))
        self.a.revisar(self.aviso(333))
        otro = antispam.Antispam(self.tg, "token", JUANJO, lambda t: None, [GRUPO, grupos.TODOS["edumedia"]])
        otro.pendientes[(GRUPO.id, 333)]["hasta"] = 0
        otro.vencidos()
        self.assertTrue(self.borrado())

    def test_el_aviso_que_llega_tarde_de_quien_no_paso_se_borra(self):
        self.a.entrada(entra(333, "Ashley"))
        self.a.pendientes[(GRUPO.id, 333)]["hasta"] = 0
        self.a.vencidos()
        self.a.revisar(self.aviso(333))
        self.assertTrue(self.borrado())

    def test_el_aviso_de_quien_sale_por_el_nombre_se_borra(self):
        self.a.revisar(self.aviso(444))
        self.a.entrada(entra(444, "Иван Петров"))
        self.assertTrue(self.borrado())

    def test_el_aviso_se_borra_aunque_falle_getChatMember(self):
        """ChatGPT-IA-edu, 07-12-2026: cinco cuentas con el nombre en chino expulsadas y cuatro avisos sin borrar."""
        falso = self.tg
        self.a.tg = lambda metodo, **params: None if metodo == "getChatMember" else falso(metodo, **params)
        self.a.entrada(entra(444, "全网最低"))
        self.a.revisar(self.aviso(444))
        self.assertTrue(self.borrado())

    def test_el_aviso_de_quien_ya_habia_escrito_se_queda(self):
        self.a.revisar(self.aviso(VETERANO))
        self.a.entrada(entra(VETERANO, "Rosa"))
        self.assertFalse(self.borrado())

    def test_otros_botones_no_son_suyos(self):
        self.assertFalse(self.a.respuesta({"id": "x", "from": {"id": 1}, "data": "as:1:2:3"}))


ADMIN = {"id": 900, "first_name": "Raül", "is_bot": False}


def mano(uid, chat, antes="member", ahora="kicked", quien=ADMIN, hasta=0, nombre="Rober"):
    """Lo que hace un administrador con alguien, como lo cuenta Telegram."""
    return {"chat": {"id": chat}, "from": quien, "old_chat_member": {"status": antes},
            "new_chat_member": {"status": ahora, "until_date": hasta,
                                "user": {"id": uid, "first_name": nombre, "is_bot": False}}}


class Vetados(unittest.TestCase):
    """Quien es expulsado a mano de un grupo no puede estar en los demás durante seis meses (ADR 0066)."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        for clave in ("vce", "edumedia", "exelearning"):
            (Path(self.dir.name) / clave).mkdir()
            (Path(self.dir.name) / clave / "mensajes.jsonl").write_text(json.dumps({"id": 1, "autor_id": VETERANO}) + "\n")
        self.antes = grupos.DATOS
        grupos.DATOS = Path(self.dir.name)
        self.vce, self.edu, self.exe = (grupos.TODOS[c].id for c in ("vce", "edumedia", "exelearning"))
        self.tg, self.tgk = TelegramFalso("left"), TelegramFalso("left")
        self.tg.mensaje = self.tgk.mensaje = {"message_id": 77}
        self.a = antispam.Antispam(self.tg, "1:bot", JUANJO, lambda t: None, [GRUPO, grupos.TODOS["edumedia"]])
        self.k = antispam.Antispam(self.tgk, "2:karla", JUANJO, lambda t: None, [grupos.TODOS["exelearning"]])

    def tearDown(self):
        grupos.DATOS = self.antes
        self.dir.cleanup()

    def lista(self):
        ruta = Path(self.dir.name) / "vetados.json"
        return json.loads(ruta.read_text()) if ruta.exists() else {}

    def llamadas(self, metodo, tg=None):
        return [p for m, p in (tg or self.tg).llamadas if m == metodo]

    def pulsa_deshacer(self, a, quien=JUANJO):
        datos = f"vt:333:{a.firma(0, 333)}"
        return a.deshacer({"from": {"id": quien}, "data": datos, "message": {"chat": {"id": JUANJO}, "message_id": 5}})

    def test_apunta_sin_nombre_y_avisa_con_deshacer(self):
        self.a.entrada(mano(333, self.vce))
        self.assertEqual(self.lista()["333"]["origen"], ["vce"])
        self.assertNotIn("Rober", json.dumps(self.lista()))
        aviso = self.llamadas("sendMessage")[0]
        self.assertEqual(aviso["chat_id"], JUANJO)
        self.assertIn("Rober", aviso["text"])
        self.assertTrue(aviso["reply_markup"]["inline_keyboard"][0][0]["callback_data"].startswith("vt:333:"))

    def test_no_cuentan_los_bots_ni_lo_temporal_ni_quien_se_va_ni_las_cuentas_eliminadas(self):
        bot = {"id": 901, "first_name": "Bot", "is_bot": True}
        self.a.entrada(mano(333, self.vce, quien=bot))
        self.a.entrada(mano(333, self.vce, hasta=1_900_000_000))
        self.a.entrada(mano(333, self.vce, ahora="left", quien={"id": 333, "is_bot": False}))
        self.a.entrada(mano(333, self.vce, nombre=""))
        self.a.entrada(mano(333, self.vce, ahora="restricted"))
        self.assertEqual(self.lista(), {})

    def test_un_administrador_anonimo_si_cuenta(self):
        self.a.entrada(mano(333, self.vce, quien={"id": antispam.ANONIMO, "first_name": "Group", "is_bot": True}))
        self.assertIn("333", self.lista())
        self.assertIn("la administración", self.llamadas("sendMessage")[0]["text"])

    def test_al_entrar_en_otro_grupo_sale_sin_prueba(self):
        self.a.entrada(mano(333, self.vce))
        self.a.entrada(entra(333, "Rober", chat=self.edu))
        ban = self.llamadas("banChatMember")[0]
        self.assertEqual((ban["chat_id"], ban["until_date"]), (self.edu, self.lista()["333"]["hasta"]))
        self.assertNotIn("restrictChatMember", self.tg.metodos())
        self.assertEqual(self.a.pendientes, {})

    def test_vale_entre_los_dos_bots_tambien_si_ya_estaba_dentro_y_habia_escrito(self):
        self.a.entrada(mano(VETERANO, self.vce))
        self.tgk.estado = "member"
        self.k.vetados()
        self.assertEqual([p["chat_id"] for p in self.llamadas("banChatMember", self.tgk)], [self.exe])
        self.k.vetados()  # ya está hecho: no se repite
        self.assertEqual(len(self.llamadas("getChatMember", self.tgk)), 1)

    def test_los_administradores_no_se_tocan(self):
        self.a.entrada(mano(333, self.vce))
        self.tgk.estado = "administrator"
        self.k.vetados()
        self.assertTrue(self.k.vetado(self.exe, 333))
        self.assertFalse(self.k.revisar({"message_id": 8, "chat": {"id": self.exe}, "text": "hola",
                                         "from": {"id": 333, "first_name": "Rober", "is_bot": False}}))
        self.assertNotIn("banChatMember", self.tgk.metodos())

    def test_las_fotos_de_una_cuenta_robada_valen_en_los_demas(self):
        """«AntVargRey» (16-12-2026), en los cuatro grupos en 35 segundos: la foto que ya había mandado en otro grupo y
        la que llega después de sacarle también se borran."""
        self.tg.estado = self.tgk.estado = "member"
        self.assertFalse(self.k.revisar(foto(333, 9, chat=self.exe)))
        self.a.revisar(foto(333, 1))
        self.assertTrue(self.a.revisar(foto(333, 2)))
        self.k.vetados()
        self.assertEqual([p["message_id"] for p in self.llamadas("deleteMessage", self.tgk)], [9])
        self.assertEqual([p["chat_id"] for p in self.llamadas("banChatMember", self.tgk)], [self.exe])
        self.tgk.estado = "kicked"
        self.assertTrue(self.k.revisar(foto(333, 10, chat=self.exe)))
        self.assertIn(10, [p["message_id"] for p in self.llamadas("deleteMessage", self.tgk)])

    def roba(self, a, chat, n=1):
        return a.revisar({"message_id": n, "chat": {"id": chat}, "date": int(time.time()), "text": "¡Nuestro chat se muda!",
                          "from": {"id": 333, "first_name": "Rober", "is_bot": False}, **Antispam.BOTON})

    def test_la_cuenta_robada_se_queda_sin_escribir_en_todos_y_deshacer_se_lo_devuelve(self):
        self.tg.estado = self.tgk.estado = "member"
        self.assertTrue(self.roba(self.a, self.vce))
        self.a.vetados()
        self.k.vetados()
        callados = self.llamadas("restrictChatMember") + self.llamadas("restrictChatMember", self.tgk)
        self.assertEqual({p["chat_id"] for p in callados}, {self.vce, self.edu, self.exe})
        self.assertNotIn("banChatMember", self.tg.metodos() + self.tgk.metodos())
        self.assertEqual([p["chat_id"] for p in self.llamadas("sendMessage")], [self.vce, JUANJO])  # donde no escribió, nada
        self.assertEqual(self.llamadas("sendMessage", self.tgk), [])
        self.tg.estado = self.tgk.estado = "restricted"
        self.tg.llamadas.clear()
        self.tgk.llamadas.clear()
        self.a.deshacer({"from": {"id": JUANJO}, "data": f"as:{self.vce}:333:{self.a.firma(self.vce, 333)}",
                         "message": {"chat": {"id": JUANJO}, "message_id": 5}})
        self.k.vetados()
        libres = self.llamadas("restrictChatMember") + self.llamadas("restrictChatMember", self.tgk)
        self.assertEqual({p["chat_id"] for p in libres}, {self.vce, self.edu, self.exe})
        self.assertTrue(all(all(p["permissions"].values()) for p in libres))
        self.assertIn("volver a escribir", self.llamadas("sendMessage")[-1]["text"])

    def test_la_cuenta_robada_que_ya_habia_escrito_en_el_otro_grupo(self):
        """Lo manda a varios grupos seguidos: en el segundo se borra, se calla y se avisa allí también."""
        self.tg.estado = self.tgk.estado = "member"
        self.roba(self.a, self.vce)
        self.assertTrue(self.roba(self.k, self.exe, 8))
        self.assertIn(8, [p["message_id"] for p in self.llamadas("deleteMessage", self.tgk)])
        self.assertEqual([p["chat_id"] for p in self.llamadas("sendMessage", self.tgk)], [self.exe])
        self.assertNotIn("banChatMember", self.tgk.metodos())

    def test_la_cuenta_robada_expulsada_despues_a_mano_sale_de_todos(self):
        self.tg.estado = self.tgk.estado = "member"
        self.roba(self.a, self.vce)
        self.k.vetados()
        self.a.entrada(mano(333, self.vce, antes="restricted"))
        self.assertNotIn("callada", self.lista()["333"])
        self.tgk.estado = "restricted"
        self.k.vetados()
        self.assertIn("banChatMember", self.tgk.metodos())

    def test_un_administrador_le_devuelve_el_permiso_a_mano(self):
        self.tg.estado = "member"
        self.roba(self.a, self.vce)
        self.a.entrada(mano(333, self.vce, antes="restricted", ahora="member"))
        self.assertTrue(self.lista()["333"]["deshecho"])
        self.assertNotIn((self.vce, 333), self.a.expulsados)

    def test_la_cuenta_robada_que_sale_y_vuelve_a_entrar(self):
        self.tg.estado = "left"
        self.a.vetar(grupos.TODOS["exelearning"], 333, "boton", callada=True)
        self.a.entrada(entra(333, "Rober", chat=self.edu))
        self.assertFalse(any(self.llamadas("restrictChatMember")[0]["permissions"].values()))
        self.assertEqual(self.a.pendientes, {})
        self.a.entrada(entra(333, "Rober", ahora="restricted", chat=self.edu))
        self.assertEqual(len(self.llamadas("restrictChatMember")), 1)

    def test_el_veto_borra_lo_de_la_ultima_hora_y_no_lo_anterior(self):
        """Una estafa en dos grupos (25-12-2026): expulsada a mano de uno, en el otro el mensaje se quedaba."""
        self.tgk.estado = "member"
        de, ahora = {"id": VETERANO, "first_name": "Rober", "is_bot": False}, int(time.time())
        for n, hace in ((7, 2 * 3600), (8, 50)):
            self.assertFalse(self.k.revisar({"message_id": n, "chat": {"id": self.exe}, "date": ahora - hace,
                                             "text": f"mensaje {n}", "from": de}))
        self.a.entrada(mano(VETERANO, self.vce))
        self.k.vetados()
        self.assertEqual([p["message_id"] for p in self.llamadas("deleteMessage", self.tgk)], [8])
        self.assertNotIn("revoke_messages", self.llamadas("banChatMember", self.tgk)[0])
        self.assertIn("borrados aquí: 1", self.llamadas("sendMessage", self.tgk)[-1]["text"])

    def test_si_se_cuela_sale_al_escribir(self):
        self.a.entrada(mano(333, self.vce))
        self.k.vetados()
        self.tgk.estado = "member"
        self.assertTrue(self.k.revisar({"message_id": 8, "chat": {"id": self.exe}, "text": "hola",
                                        "from": {"id": 333, "first_name": "Rober", "is_bot": False}}))
        self.assertIn("banChatMember", self.tgk.metodos())

    def test_deshacer_lo_readmite_en_todos(self):
        self.a.entrada(mano(333, self.vce))
        self.k.vetados()
        self.assertTrue(self.pulsa_deshacer(self.a, quien=999))
        self.assertNotIn("unbanChatMember", self.tg.metodos())  # solo Juanjo
        self.assertTrue(self.pulsa_deshacer(self.a))
        self.k.vetados()
        self.assertEqual({p["chat_id"] for p in self.llamadas("unbanChatMember")}, {self.vce, self.edu})
        self.assertEqual({p["chat_id"] for p in self.llamadas("unbanChatMember", self.tgk)}, {self.exe})
        self.assertIsNone(self.a.vetado(self.edu, 333))
        self.a.entrada(entra(333, "Rober", chat=self.edu))
        self.assertIn((self.edu, 333), self.a.pendientes)  # vuelve a pasar la prueba, como cualquiera

    def test_si_un_administrador_lo_readmite(self):
        self.a.entrada(mano(333, self.vce))
        self.a.entrada(mano(333, self.edu, antes="kicked", ahora="left"))  # en otro grupo: solo vale allí
        self.assertIsNone(self.a.vetado(self.edu, 333))
        self.assertTrue(self.k.vetado(self.exe, 333))
        self.a.entrada(mano(333, self.vce, antes="kicked", ahora="left"))  # en el de origen: se acaba el veto
        self.assertIsNone(self.k.vetado(self.exe, 333))

    def test_expulsado_de_dos_grupos_un_solo_aviso(self):
        self.a.entrada(mano(333, self.vce))
        self.a.entrada(mano(333, self.edu))
        self.assertEqual(self.lista()["333"]["origen"], ["edumedia", "vce"])
        self.assertEqual(len(self.llamadas("sendMessage")), 1)
        self.a.entrada(mano(333, self.vce, antes="kicked", ahora="left"))
        self.assertTrue(self.k.vetado(self.exe, 333))  # sigue expulsado a mano de EduMedia-IAG

    def test_caduca_y_se_borra_de_la_lista(self):
        self.a.entrada(mano(333, self.vce))
        lista = self.lista()
        self.assertAlmostEqual(lista["333"]["hasta"] - time.time(), 183 * 86400, delta=5)
        lista["333"]["hasta"] = 1
        (Path(self.dir.name) / "vetados.json").write_text(json.dumps(lista))
        self.k.vetados()
        self.assertIsNone(self.k.vetado(self.exe, 333))
        self.assertEqual(self.lista(), {})

    def test_sin_red_se_reintenta(self):
        self.a.entrada(mano(333, self.vce))

        def caida(metodo, **params):
            raise OSError("sin red")
        self.k.tg = caida
        self.k.vetados()
        self.k.tg = self.tgk
        self.tgk.estado = "member"
        self.k.vetados()
        self.assertIn("banChatMember", self.tgk.metodos())
