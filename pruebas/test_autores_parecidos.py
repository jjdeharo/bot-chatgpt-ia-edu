# SPDX-License-Identifier: AGPL-3.0-or-later
"""Buscar a una persona con el nombre mal escrito (ADR 0057), sin red ni modelo."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import buscador  # noqa: E402

MENSAJES = [
    {"id": 1, "autor_id": 10, "autor": "Raül Torres", "usuario": None},
    {"id": 2, "autor_id": 10, "autor": "Raül Torres", "usuario": None},
    {"id": 3, "autor_id": 20, "autor": "Montserrat Vilela", "usuario": "mvilela"},
    {"id": 4, "autor_id": 30, "autor": "Juan Pérez", "usuario": "jperez"},
]


def buscador_con(mensajes) -> buscador.Buscador:
    b = buscador.Buscador.__new__(buscador.Buscador)
    b.ms = {m["id"]: m for m in mensajes}
    return b


class AutoresParecidos(unittest.TestCase):
    def setUp(self):
        self.b = buscador_con(MENSAJES)

    def test_nombre_bien_escrito_como_antes(self):
        r = self.b.autores("Raul Torres")
        self.assertEqual([(x["autor_id"], x["mensajes"]) for x in r], [(10, 2)])
        self.assertNotIn("aproximado", r[0])

    def test_sin_parecidos_no_encuentra_la_errata(self):
        self.assertEqual(self.b.autores("Raul Tores"), [])

    def test_nombre_mal_escrito(self):
        r = self.b.autores("Raul Tores", parecidos=True)
        self.assertEqual([x["autor_id"] for x in r], [10])
        self.assertIn("aproximado", r[0])

    def test_apellido_suelto_mal_escrito(self):
        self.assertEqual([x["autor_id"] for x in self.b.autores("Vilella", parecidos=True)], [20])

    def test_usuario_mal_escrito(self):
        self.assertEqual([x["autor_id"] for x in self.b.autores("@jpere", parecidos=True)], [30])

    def test_nada_parecido(self):
        self.assertEqual(self.b.autores("Zacarías", parecidos=True), [])


if __name__ == "__main__":
    unittest.main()
