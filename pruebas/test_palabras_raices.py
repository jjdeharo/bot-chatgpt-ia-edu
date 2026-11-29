# SPDX-License-Identifier: AGPL-3.0-or-later
"""La búsqueda por palabras de los bots, por raíces y con nombres parecidos (ADR 0056), sin red ni modelo."""
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import buscador  # noqa: E402
import indexar  # noqa: E402

TEXTOS = [
    {"id": 1, "texto": "Ana: He hecho una aplicación para practicar fracciones en clase"},
    {"id": 2, "texto": "Luis: Montserrat Vilela comparte su guía de evaluación con IA"},
    {"id": 3, "texto": "Eva: ¿Alguien sabe cómo exportar un proyecto de eXeLearning?"},
]


def buscador_de(carpeta: Path, con_raices=True) -> buscador.Buscador:
    b = buscador.Buscador.__new__(buscador.Buscador)
    b.db = sqlite3.connect(carpeta / "palabras.db")
    b.con_raices = {"mensajes"} if con_raices else set()
    return b


class PalabrasPorRaiz(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.carpeta = Path(cls.tmp.name)
        indexar.palabras(cls.carpeta, {"mensajes": TEXTOS, "biblioteca": []})
        cls.b = buscador_de(cls.carpeta)

    @classmethod
    def tearDownClass(cls):
        cls.b.db.close()
        cls.tmp.cleanup()

    def test_otra_forma_de_la_palabra(self):
        self.assertEqual(self.b._palabras("mensajes", "aplicaciones de fracciones", None)[0], 1)

    def test_nombre_mal_escrito(self):
        self.assertEqual(self.b._palabras("mensajes", "¿Qué dijo Vilella?", None), [2])

    def test_sin_palabras_vacias(self):
        # «¿Quién sabe algo?» solo tiene palabras que no distinguen: no se busca nada
        self.assertEqual(self.b._palabras("mensajes", "¿Quién es alguien con algo?", None), [])

    def test_filtro_de_permitidos(self):
        self.assertEqual(self.b._palabras("mensajes", "aplicación", {2, 3}), [])

    def test_indice_antiguo_busca_como_antes(self):
        b = buscador_de(self.carpeta, con_raices=False)
        try:
            self.assertEqual(b._palabras("mensajes", "aplicación", None), [1])
            self.assertEqual(b._palabras("mensajes", "aplicaciones", None), [])
        finally:
            b.db.close()

    def test_indexar_reconoce_las_raices(self):
        self.assertTrue(indexar.con_raices(self.carpeta / "palabras.db"))


if __name__ == "__main__":
    unittest.main()
