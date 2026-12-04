# SPDX-License-Identifier: AGPL-3.0-or-later
"""El antispam de los grupos (ADR 0033), con los casos reales de la semana del 31-10-2026.

Sin red y sin Telegram: las llamadas se apuntan en una lista.

    python -m unittest pruebas/test_antispam.py
"""
import json
import sys
import tempfile
import unittest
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
        return True

    def metodos(self):
        return [m for m, _ in self.llamadas]


def mensaje(uid, texto, nombre="Persona", n=1):
    return {"message_id": n, "chat": {"id": GRUPO.id, "type": "supergroup"},
            "from": {"id": uid, "first_name": nombre, "is_bot": False}, "text": texto}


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
        cambio = {"chat": {"id": GRUPO.id}, "old_chat_member": {"status": "left"},
                  "new_chat_member": {"status": "member", "user": {"id": 333, "first_name": "Ana", "is_bot": False}}}
        self.a.entrada(cambio)
        self.assertEqual(self.tg.llamadas, [])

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
