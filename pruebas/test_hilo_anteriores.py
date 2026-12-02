# SPDX-License-Identifier: AGPL-3.0-or-later
"""leer_hilo da los mensajes anteriores del tema cuando el mensaje no responde a nada (ADR 0060), sin red."""
import sys
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import buscador  # noqa: E402


def m(i, fecha, texto, tema=1, responde_a=None, autor="Alguien"):
    return {"id": i, "fecha": fecha, "autor": autor, "autor_id": i, "usuario": None, "tema": tema,
            "responde_a": responde_a, "texto": texto, "enlace": f"https://t.me/g/{i}"}


# El caso real del 29-11-2026, en EduMedia-IAG: jc contesta una hora después, seguido, sin «responder».
MENSAJES = [
    m(1, "2025-12-05T02:00+01:00", "Mensaje de la madrugada, de otra cosa"),
    m(6699, "2025-12-05T09:03+01:00", "Me sale que Nano Banana Pro solo está en Google AI Studio de pago. "
      "¿De qué va esto de la clave API?", autor="jmga"),
    m(6700, "2025-12-05T10:09+01:00", "Desde hace muchos días", autor="jc"),
    m(6701, "2025-12-05T10:10+01:00", "La api va de pago por uso", autor="jc"),
    m(6702, "2025-12-05T10:06+01:00", "En otro tema", tema=7),
    m(6703, "2025-12-05T10:20+01:00", "Gracias, ¿y cuánto cuesta?", responde_a=6701, autor="jmga"),
]


def buscador_con(mensajes) -> buscador.Buscador:
    b = buscador.Buscador.__new__(buscador.Buscador)
    b.ms = {x["id"]: x for x in mensajes}
    b.g = types.SimpleNamespace(clave="edumedia", nombre="EduMedia-IAG")
    b.temas = {1: "General", 7: "Otro"}
    return b


class HiloAnteriores(unittest.TestCase):
    def setUp(self):
        self.b = buscador_con(MENSAJES)

    def test_mensaje_suelto_trae_los_anteriores_del_tema(self):
        h = self.b.hilo(6701)
        ids = [x["id"] for x in h]
        self.assertEqual(ids, ["edumedia:6699", "edumedia:6700", "edumedia:6701", "edumedia:6703"])
        self.assertEqual([("anterior" in x) for x in h], [True, True, False, False])
        self.assertIn("Google AI Studio", h[0]["texto"])

    def test_fuera_de_las_seis_horas_y_de_otro_tema_no(self):
        ids = [x["id"] for x in self.b.hilo(6701)]
        self.assertNotIn("edumedia:1", ids)      # ocho horas antes
        self.assertNotIn("edumedia:6702", ids)   # otro tema

    def test_como_mucho_tres(self):
        b = buscador_con([m(i, f"2025-12-05T10:{i:02d}+01:00", f"m{i}") for i in range(1, 11)])
        self.assertEqual([x["id"] for x in b.hilo(10)][:3], ["edumedia:7", "edumedia:8", "edumedia:9"])

    def test_si_responde_a_algo_no_hay_anteriores(self):
        h = self.b.hilo(6703)
        self.assertEqual([x["id"] for x in h], ["edumedia:6701", "edumedia:6703"])
        self.assertFalse(any("anterior" in x for x in h))

    def test_fecha_rara_no_rompe(self):
        b = buscador_con([m(1, "", "a"), m(2, "sin fecha", "b")])
        self.assertEqual([x["id"] for x in b.hilo(2)], ["edumedia:2"])


if __name__ == "__main__":
    unittest.main()
