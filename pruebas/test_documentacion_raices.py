# SPDX-License-Identifier: AGPL-3.0-or-later
"""La búsqueda en la documentación de Karla, por raíces y con menos peso para las palabras (ADR 0058), sin red."""
import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import buscador  # noqa: E402
import documentacion  # noqa: E402

TROZOS = [
    {"doc": "manual.md", "seccion": "Manual › Exportar", "n": 0, "texto": "Exportar el proyecto como paquete SCORM.", "id": 0},
    {"doc": "manual.md", "seccion": "Manual › Imágenes", "n": 0, "texto": "Insertar imágenes en un iDevice de texto.", "id": 1},
    {"doc": "manual.md", "seccion": "Manual › Plantillas", "n": 0, "texto": "Las plantillas se descargan desde el menú.", "id": 2},
] + [{"doc": "otro.md", "seccion": f"Otro › {n}", "n": 0, "texto": f"Relleno {n}.", "id": n} for n in range(3, 260)]
N = len(TROZOS)


def vectores():
    """Por significado, el trozo 2 es el más parecido a cualquier consulta y el 1, el último de todos."""
    s = np.linspace(0.9, 0.1, N, dtype=np.float32)
    s[2], s[1] = 1.0, -1.0
    V = np.zeros((N, 2), dtype=np.float32)
    V[:, 0], V[:, 1] = s, np.sqrt(1 - np.clip(s, -1, 1) ** 2)
    return V


class Modelo:
    """Un modelo de significado falso: la consulta es siempre el eje del primer componente."""
    def query_embed(self, textos):
        for _ in textos:
            yield np.array([1, 0], dtype=np.float32)


def carpeta_con(raices: bool) -> tempfile.TemporaryDirectory:
    tmp = tempfile.TemporaryDirectory()
    c = Path(tmp.name)
    (c / "trozos.json").write_text(json.dumps(TROZOS))
    (c / "documentos.json").write_text(json.dumps({}))
    np.save(c / "docs.npy", vectores())
    db = sqlite3.connect(c / "palabras.db")
    db.execute("CREATE VIRTUAL TABLE docs USING fts5(id UNINDEXED, texto, tokenize='unicode61 remove_diacritics 2')")
    db.executemany("INSERT INTO docs VALUES (?, ?)", [(t["id"], t["texto"]) for t in TROZOS])
    if raices:
        buscador.crear_raices(db, "docs", [(t["id"], t["texto"]) for t in TROZOS])
    db.commit()
    db.close()
    return tmp


class DocumentacionPorRaices(unittest.TestCase):
    def test_otra_forma_de_la_palabra(self):
        with carpeta_con(True) as c:
            d = documentacion.Documentacion(Path(c), Modelo())
            self.assertTrue(d.con_raices)
            self.assertEqual(buscador.buscar_raices(d.db, "docs", "insertando una imagen"), [1])
            self.assertIn("Manual › Imágenes", [r["apartado"] for r in d.buscar("insertando una imagen", n=200)])
            self.assertTrue(documentacion.con_raices(Path(c)))

    def test_el_significado_pesa_mas(self):
        # Las palabras solo encuentran el trozo 1, que por significado queda fuera; el 2 es el primero por
        # significado: con peso 0,3 para las palabras, gana el significado 
        with carpeta_con(True) as c:
            d = documentacion.Documentacion(Path(c), Modelo())
            r = [x["apartado"] for x in d.buscar("imágenes", n=200)]
            self.assertEqual(r[0], "Manual › Plantillas")
            self.assertGreater(r.index("Manual › Imágenes"), 50)   # con peso 1 iría el segundo

    def test_indice_antiguo_busca_como_antes(self):
        with carpeta_con(False) as c:
            d = documentacion.Documentacion(Path(c), Modelo())
            self.assertFalse(d.con_raices)
            self.assertFalse(documentacion.con_raices(Path(c)))
            # Sin raíces, «imagen» no encuentra «imágenes» por palabras
            self.assertNotIn("Manual › Imágenes", [x["apartado"] for x in d.buscar("insertando una imagen", n=200)])


if __name__ == "__main__":
    unittest.main()
