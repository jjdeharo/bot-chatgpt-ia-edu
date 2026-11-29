# SPDX-License-Identifier: AGPL-3.0-or-later
"""Cómo acabó una respuesta sin resolver, guardado para la revisión (ADR 0007), sin red."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import bot  # noqa: E402


class DetalleSinResolver(unittest.TestCase):
    def test_vacia_por_la_revision(self):
        r = {"parada": "end_turn", "uso": {"llamadas": ["a", "b", "c"], "largo_sin_revisar": 1200, "revision": [{}, {}]}}
        self.assertEqual(bot.detalle_de(r), {"parada": "end_turn", "busquedas": 3, "largo_antes_de_revisar": 1200,
                                             "cambios_revision": 2})

    def test_se_guarda_con_la_pregunta(self):
        with tempfile.TemporaryDirectory() as d:
            viejo = bot.SIN_RESOLVER
            bot.SIN_RESOLVER = Path(d) / "sin-resolver.jsonl"
            try:
                bot.guardar_sin_resolver("¿pregunta?", "respuesta vacía", "texto fijo",
                                         detalle=bot.detalle_de({"parada": "max_tokens", "uso": {"llamadas": []}}))
                e = json.loads(bot.SIN_RESOLVER.read_text().splitlines()[-1])
            finally:
                bot.SIN_RESOLVER = viejo
        self.assertEqual(e["detalle"]["parada"], "max_tokens")
        self.assertEqual(e["detalle"]["busquedas"], 0)


if __name__ == "__main__":
    unittest.main()
