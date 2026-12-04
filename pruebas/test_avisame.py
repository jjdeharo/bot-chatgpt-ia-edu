# SPDX-License-Identifier: AGPL-3.0-or-later
"""«Avísame si lo aprendes» (ADR 0059): apuntar la pregunta con permiso, anularla, reintentar con freno. Sin red."""
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import bot  # noqa: E402

PERSONA, CHAT = 111, 111


def un_bot(sabe=False):
    b = bot.Bot.__new__(bot.Bot)
    b.lenguas, b.al_grupo, b.valorables, b.llamadas, b.enviados, b.gastos = {}, {}, {}, [], [], []
    b.tg = lambda metodo, **k: (b.llamadas.append((metodo, k)), {"message_id": 99})[1]
    b.enviar = lambda chat, texto, formato=None: b.enviados.append((chat, texto))
    b.apuntar = lambda usd, **k: b.gastos.append(usd)
    b.volver_a_preguntar = lambda p, lengua="es": ({"texto": "Se hace así.", "uso": {"usd": 0.01}} if sabe else
                                      {"texto": "No lo sé.", "sin_resolver": "sin resultado", "uso": {"usd": 0.01}})
    return b


def pulsa(b, dato):
    b.avisame({"id": "x", "from": {"id": PERSONA}, "data": dato, "message": {"chat": {"id": CHAT}, "message_id": 5}})


class Avisame(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.viejo = (bot.AVISOS_APRENDER, bot.AVISAME)
        bot.AVISOS_APRENDER, bot.AVISAME = Path(self.tmp.name) / "avisame.json", True

    def tearDown(self):
        bot.AVISOS_APRENDER, bot.AVISAME = self.viejo
        self.tmp.cleanup()

    def test_sin_encender_no_hay_boton(self):
        bot.AVISAME = False
        self.assertFalse(un_bot().puede_avisar())
        self.assertEqual(un_bot().reintentar_avisame(), 0)

    def test_apuntar_solo_con_el_boton_y_anular(self):
        b = un_bot()
        b.al_grupo[PERSONA] = {"texto": "¿Cómo se exporta a SCORM?", "fotos": [], "clave": "abc", "momento": time.time()}
        self.assertEqual(bot.leer_avisame(), [])                     # sin pulsar no se guarda nada de nadie
        pulsa(b, "av:abc")
        (e,) = bot.leer_avisame()
        self.assertEqual((e["uid"], e["chat"], e["pregunta"]), (PERSONA, CHAT, "¿Cómo se exporta a SCORM?"))
        self.assertEqual(b.llamadas[-1][0], "sendMessage")           # la confirmación, con «No me avises»
        self.assertIn("avx:abc", str(b.llamadas[-1][1]["reply_markup"]))
        pulsa(b, "av:abc")                                           # otra vez: no se duplica
        self.assertEqual(len(bot.leer_avisame()), 1)
        pulsa(b, "avx:abc")
        self.assertEqual(bot.leer_avisame(), [])                     # anulada: se borra la pregunta y el chat

    def test_boton_de_una_pregunta_que_ya_no_esta(self):
        b = un_bot()
        pulsa(b, "av:zzz")
        self.assertEqual(bot.leer_avisame(), [])
        self.assertTrue(b.enviados)

    def test_reintenta_con_freno_y_contesta_cuando_sabe(self):
        ahora = time.time()
        bot.guardar_avisame([{"uid": 100 + i, "chat": 100 + i, "clave": f"c{i}", "lengua": "es", "pregunta": f"¿Pregunta {i}?",
                              "momento": ahora - (4 + i) * 86400, "intento": 0, "intentos": 0} for i in range(5)] +
                            [{"uid": 200, "chat": 200, "clave": "nueva", "lengua": "es", "pregunta": "¿De hoy?",
                              "momento": ahora - 3600, "intento": 0, "intentos": 0}])
        no_sabe = un_bot(sabe=False)
        self.assertEqual(no_sabe.reintentar_avisame(ahora), 0)
        lista = bot.leer_avisame()
        self.assertEqual(len(lista), 6)                                           # sigue todo apuntado
        self.assertEqual(sum(1 for e in lista if e["intento"]), bot.AVISAME_AL_DIA)   # solo las del tope diario
        self.assertEqual(len(no_sabe.gastos), bot.AVISAME_AL_DIA)                 # y cada intento se apunta en el gasto
        self.assertEqual(no_sabe.reintentar_avisame(ahora + 60), 0)               # el mismo día no hay más intentos
        self.assertEqual(len(no_sabe.gastos), bot.AVISAME_AL_DIA)
        sabe = un_bot(sabe=True)
        sabe.enviar_valorable = lambda chat, uid, texto, pregunta, guardada, *a, **k: (sabe.enviados.append((chat, texto)), True)[1]
        self.assertEqual(sabe.reintentar_avisame(ahora + 86400), 2)               # al día siguiente: las dos que no se habían intentado
        self.assertIn("no supe responderte", sabe.enviados[0][1])
        self.assertIn("Se hace así.", sabe.enviados[0][1])
        quedan = {e["clave"] for e in bot.leer_avisame()}
        self.assertEqual(len(quedan), 4)                                          # las contestadas se borran, con su chat
        self.assertIn("nueva", quedan)                                            # la de hoy aún no tocaba

    def test_los_dos_repartidores_de_botones_lo_conocen(self):
        """Karla reparte sus botones con su propia función: el 01-12-2026 el botón salía y al pulsarlo no pasaba nada."""
        import inspect

        import karla
        for funcion in (bot.Bot.boton, karla.Karla.boton_karla):
            self.assertIn('"av:", "avx:"', inspect.getsource(funcion), funcion.__qualname__)
        b = karla.Karla.__new__(karla.Karla)
        b.tg = lambda metodo, **k: {"message_id": 1}
        b.antispam = type("A", (), {"deshacer": staticmethod(lambda cq: False), "respuesta": staticmethod(lambda cq: False)})()
        llamadas = []
        b.avisame = llamadas.append
        b.boton_karla({"id": "x", "from": {"id": PERSONA}, "data": "av:abc", "message": {"chat": {"id": CHAT}, "message_id": 5}})
        self.assertEqual(len(llamadas), 1)

    def test_lo_caducado_no_sale(self):
        bot.guardar_avisame([{"uid": 1, "chat": 1, "clave": "v", "lengua": "es", "pregunta": "¿Vieja?",
                              "momento": time.time() - (bot.AVISAME_DIAS + 1) * 86400, "intento": 0, "intentos": 0}])
        self.assertEqual(bot.leer_avisame(), [])


if __name__ == "__main__":
    unittest.main()
