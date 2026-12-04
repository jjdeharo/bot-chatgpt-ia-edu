# SPDX-License-Identifier: AGPL-3.0-or-later
"""El catálogo en datos/recursos.json (ADR 0063), con un GitHub de mentira: sin red ni claves."""
import base64
import hashlib
import io
import json
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import catalogo_datos as cd  # noqa: E402

U, T, C = cd.COL_URL, cd.CAMPOS["titulo"], cd.COL_CORREO


class GitHubFalso:
    """La API de contenidos con un solo archivo: GET con ETag y PUT que exige el sha vigente."""

    def __init__(self, doc):
        self.poner(doc)
        self.commits, self.entrometido = [], None

    def poner(self, doc):
        self.texto = cd.a_texto(doc)
        self.sha = hashlib.sha1(self.texto.encode()).hexdigest()

    def __call__(self, metodo, ruta, cuerpo=None, cabeceras=None):
        if metodo == "GET":
            if (cabeceras or {}).get("If-None-Match") == f'"{self.sha}"':
                raise urllib.error.HTTPError(ruta, 304, "Not Modified", {}, io.BytesIO())
            info = {"sha": self.sha, "content": base64.b64encode(self.texto.encode()).decode()}
            return 200, {"ETag": f'"{self.sha}"'}, json.dumps(info).encode()
        if self.entrometido:  # otro escribe justo antes que nosotros
            self.entrometido(), setattr(self, "entrometido", None)
        if cuerpo["sha"] != self.sha:
            raise urllib.error.HTTPError(ruta, 409, "Conflict", {}, io.BytesIO(b"sha"))
        self.texto = base64.b64decode(cuerpo["content"]).decode()
        self.sha = hashlib.sha1(self.texto.encode()).hexdigest()
        self.commits.append(cuerpo["message"])
        return 200, {}, json.dumps({"content": {"sha": self.sha}}).encode()

    def recursos(self):
        return json.loads(self.texto)["recursos"]


def recurso(url, titulo, **mas):
    return cd.ordenar({"fecha": "2026-01-01T00:00:00.000Z", "url": url, "titulo": titulo, "autor": "A",
                       "niveles": ["Primaria", "Secundaria"], **mas})


class Pruebas(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.viejo_correos, self.viejo_pedir = cd.CORREOS, cd._pedir
        cd.CORREOS = Path(self.tmp.name) / "correos.json"
        cd.guardar_correos({"https://a.es/vieja": "ana@ejemplo.org"})
        self.gh = GitHubFalso({"recursos": [recurso("https://a.es/Vieja/", "Vieja"), recurso("https://b.es", "Otra",
                                                                                          semaforo="VERDE")]})
        cd._pedir = self.gh
        cd._cache.update(etag=None, sha=None, doc=None)

    def tearDown(self):
        cd.CORREOS, cd._pedir = self.viejo_correos, self.viejo_pedir
        cd._cache.update(etag=None, sha=None, doc=None)
        self.tmp.cleanup()

    def test_filas_como_la_hoja(self):
        f = cd.filas()
        self.assertEqual(f[0][U], "https://a.es/Vieja/")
        self.assertEqual(f[0][cd.CAMPOS["niveles"]], "Primaria, Secundaria")
        self.assertEqual(f[0][C], "ana@ejemplo.org")   # el correo, del almacén privado
        self.assertEqual(f[1][C], "")
        self.assertNotIn("ana@", self.gh.texto)          # y nunca en el JSON público
        cd.filas()                                        # la segunda lectura, con 304
        self.assertEqual(len(self.gh.commits), 0)

    def test_alta(self):
        cd.alta({T: "Nueva", U: "https://c.es/", cd.CAMPOS["idiomas"]: "Español, Català", "Otra columna": "x"})
        r = self.gh.recursos()[-1]
        self.assertEqual((r["titulo"], r["idiomas"], r["semaforo"]), ("Nueva", ["Español", "Català"], ""))
        self.assertTrue(r["fecha"].endswith("Z"))
        self.assertEqual(list(r), list(cd.CAMPOS))
        self.assertEqual(self.gh.commits, ["Alta: Nueva"])
        with self.assertRaisesRegex(RuntimeError, "Ya hay"):
            cd.alta({T: "Repe", U: "https://C.es"})

    def test_alta_con_correo_lo_guarda_aparte(self):
        cd.alta({T: "Vuelve", U: "https://d.es", C: "Luis@Ejemplo.org"})
        self.assertNotIn("luis@", self.gh.texto.lower())
        self.assertEqual(cd.correo_de("https://d.es/"), "luis@ejemplo.org")

    def test_modificar_conserva_fecha_y_solo_cambia_lo_que_trae(self):
        cd.modificar("https://a.es/vieja", {cd.CAMPOS["licencia"]: "MIT", cd.CAMPOS["fecha"]: "otra"})
        r = self.gh.recursos()[0]
        self.assertEqual((r["licencia"], r["fecha"], r["titulo"]), ("MIT", "2026-01-01T00:00:00.000Z", "Vieja"))
        cd.modificar("https://a.es/vieja", {cd.CAMPOS["licencia"]: "MIT"})   # nada que cambiar: sin commit
        self.assertEqual(self.gh.commits, ["Cambio: Vieja"])

    def test_mudanza(self):
        cd.modificar("https://b.es", {U: "https://nueva.es", T: "Otra"})
        r = self.gh.recursos()[1]
        self.assertEqual((r["url"], r["semaforo"]), ("https://nueva.es", ""))   # el color del enlace viejo no vale
        with self.assertRaisesRegex(RuntimeError, "Ya hay"):
            cd.modificar("https://nueva.es", {U: "https://a.es/vieja"})
        cd.modificar("https://a.es/vieja", {U: "https://a.es/mudada"})
        self.assertEqual(cd.correo_de("https://a.es/mudada"), "ana@ejemplo.org")   # el correo sigue al recurso
        self.assertEqual(cd.correo_de("https://a.es/vieja"), "")
        with self.assertRaisesRegex(RuntimeError, "No hay"):
            cd.modificar("https://no.es", {T: "x"})

    def test_borrar(self):
        self.assertEqual(cd.borrar("https://A.es/vieja")["borradas"], 1)
        self.assertEqual([r["url"] for r in self.gh.recursos()], ["https://b.es"])
        self.assertEqual(cd.correo_de("https://a.es/vieja"), "")
        self.assertEqual(cd.borrar("https://no.es")["borradas"], 0)
        self.assertEqual(self.gh.commits, ["Baja: Vieja"])

    def test_semaforos(self):
        res = cd.semaforos([{"url": "https://a.es/vieja", "semaforo": "ROJO", "motivo": "m", "fecha": "2026-12-04"},
                            {"url": "https://b.es", "semaforo": "VERDE", "motivo": "", "fecha": ""},
                            {"url": "https://no.es", "semaforo": "VERDE"}])
        self.assertEqual((res["cambiadas"], res["sin_fila"]), (1, ["https://no.es"]))
        self.assertEqual(self.gh.recursos()[0]["semaforo"], "ROJO")
        self.assertEqual(len(self.gh.commits), 1)

    def test_si_otro_escribe_a_la_vez_se_repite_sin_perder_lo_suyo(self):
        def otro():
            self.gh.poner({"recursos": self.gh.recursos() + [recurso("https://e.es", "Del otro")]})
        self.gh.entrometido = otro
        cd.alta({T: "Mía", U: "https://f.es"})
        self.assertEqual([r["titulo"] for r in self.gh.recursos()], ["Vieja", "Otra", "Del otro", "Mía"])


if __name__ == "__main__":
    unittest.main()
