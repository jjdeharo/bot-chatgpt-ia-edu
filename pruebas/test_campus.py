# SPDX-License-Identifier: AGPL-3.0-or-later
"""El campus (ADR 0067), con un GitHub de mentira: sin red, sin claves, sin Claude y sin navegador."""
import base64
import io
import json
import re
import sys
import unittest
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import campus  # noqa: E402
import catalogo_datos as cd  # noqa: E402

FECHAS = [f"2026-01-{d:02d}T10:00:00.000Z" for d in range(1, 4)]
K1, K2, K3 = (campus.clave(f) for f in FECHAS)


def clasificacion():
    return {"edificios": [
        {"id": "mates", "nombre": "Matemáticas", "zona": "Materias", "color": "#123456", "frase": "Números.",
         "aulas": [{"id": "numeros", "nombre": "Números", "paredes": [{"rotulo": "Fracciones", "apps": [K1]},
                                                                       {"rotulo": "Decimales", "apps": []}]}]},
        {"id": "jugar", "nombre": "Jugar", "zona": "Para dar clase", "color": "#654321", "frase": "Juegos.",
         "aulas": [{"id": "mesa", "nombre": "De mesa", "paredes": [{"rotulo": "Dados", "apps": [K2]}]}]}],
        "nombres": {K1: "Quebrados"}, "sin_captura": {K2: "cuenta"}}


def recursos(n=3):
    return {"recursos": [{"fecha": f, "titulo": f"Recurso {i}: una prueba", "url": f"https://ejemplo.org/{i}",
                          "descripcion": "…"} for i, f in enumerate(FECHAS[:n], 1)]}


class GitHubFalso:
    """Lo justo de la API de contenidos y de la de objetos de git: archivos por ruta en una sola rama."""

    def __init__(self, archivos):
        self.archivos, self.blobs, self.arboles, self.commits = dict(archivos), {}, {}, []
        self.cabeza, self.entrometido, self.n = "c0", None, 0

    def _sha(self):
        self.n += 1
        return f"s{self.n}"

    def _error(self, codigo):
        return urllib.error.HTTPError("", codigo, "", {}, io.BytesIO(b""))

    def __call__(self, metodo, ruta, cuerpo=None, cabeceras=None):
        ruta = ruta.split(f"/repos/{cd.REPO}/", 1)[1]
        if ruta.startswith("contents/"):
            camino = ruta[len("contents/"):].split("?")[0]
            if metodo == "GET":
                if camino not in self.archivos:
                    raise self._error(404)
                dato = self.archivos[camino]
                info = {"sha": f"v{hash(dato)}", "content": base64.b64encode(dato).decode()}
                return 200, {}, json.dumps(info).encode()
            if self.entrometido:
                self.entrometido(), setattr(self, "entrometido", None)
            if cuerpo["sha"] != f"v{hash(self.archivos[camino])}":
                raise self._error(409)
            self.archivos[camino] = base64.b64decode(cuerpo["content"])
            self.commits.append(cuerpo["message"])
            return 200, {}, b'{"content": {"sha": "x"}}'
        resto = ruta[len("git/"):]
        if resto.startswith("ref/heads/"):
            return 200, {}, json.dumps({"object": {"sha": self.cabeza}}).encode()
        if resto.startswith("commits/"):
            return 200, {}, json.dumps({"tree": {"sha": "raiz"}}).encode()
        if resto.startswith("trees/"):  # el árbol que se pide, sacado de las rutas de los archivos
            prefijo = {"raiz": "", "t-campus": "campus/", "t-campus/capturas": "campus/capturas/"}[resto[6:]]
            hijos = {}
            for camino in self.archivos:
                if camino.startswith(prefijo):
                    nombre, _, mas = camino[len(prefijo):].partition("/")
                    hijos[nombre] = "tree" if mas else "blob"
            return 200, {}, json.dumps({"tree": [{"path": n, "type": t, "sha": f"t-{prefijo}{n}"}
                                                 for n, t in hijos.items()]}).encode()
        if resto == "blobs":
            sha = self._sha()
            self.blobs[sha] = base64.b64decode(cuerpo["content"])
            return 201, {}, json.dumps({"sha": sha}).encode()
        if resto == "trees":
            sha = self._sha()
            self.arboles[sha] = cuerpo["tree"]
            return 201, {}, json.dumps({"sha": sha}).encode()
        if resto == "commits":
            sha = self._sha()
            self.arboles[sha] = (cuerpo["parents"][0], self.arboles[cuerpo["tree"]], cuerpo["message"])
            return 201, {}, json.dumps({"sha": sha}).encode()
        if resto.startswith("refs/heads/"):
            if self.entrometido:
                self.entrometido(), setattr(self, "entrometido", None)
            padre, entradas, mensaje = self.arboles[cuerpo["sha"]]
            if padre != self.cabeza:
                raise self._error(422)
            for e in entradas:
                if "content" in e:
                    self.archivos[e["path"]] = e["content"].encode()
                elif e["sha"] is None:
                    del self.archivos[e["path"]]
                else:
                    self.archivos[e["path"]] = self.blobs[e["sha"]]
            self.cabeza = cuerpo["sha"]
            self.commits.append(mensaje)
            return 200, {}, b"{}"
        raise AssertionError(ruta)


class Base(unittest.TestCase):
    def montar(self, clas=None, n=3, capturas=(K1,), publicado=True):
        archivos = {cd.RUTA: cd.a_texto(recursos(n)).encode()}
        if publicado:
            archivos[campus.RUTA] = campus.a_texto(clas or clasificacion()).encode()
            archivos.update({f"{campus.CAPTURAS}/{k}.webp": b"vieja" for k in capturas})
        self.gh = GitHubFalso(archivos)
        self._pedir, cd._pedir = cd._pedir, self.gh
        cd._cache.update(etag=None, sha=None, doc=None)
        self._min, campus.MIN_CATALOGO = campus.MIN_CATALOGO, 1
        self.addCleanup(lambda: (setattr(cd, "_pedir", self._pedir), setattr(campus, "MIN_CATALOGO", self._min)))
        self.registro = []

    def doc(self):
        return json.loads(self.gh.archivos[campus.RUTA])


class Texto(unittest.TestCase):
    def test_ida_y_vuelta(self):
        d = clasificacion()
        self.assertEqual(json.loads(campus.a_texto(d)), d)
        vacio = {"edificios": [], "nombres": {}, "sin_captura": {}}
        self.assertEqual(json.loads(campus.a_texto(vacio)), vacio)

    def test_una_linea_por_pared(self):
        self.assertEqual(len(re.findall(r'^\s+\{"rotulo"', campus.a_texto(clasificacion()), re.M)), 3)

    def test_nombre_corto(self):
        self.assertEqual(campus.nombre_corto("Bingo Mates: Juego de Cálculo Mental"), "Bingo Mates")
        self.assertEqual(campus.nombre_corto("A - B"), "A - B")  # lo de antes del guion es demasiado corto
        self.assertTrue(campus.nombre_corto("palabra " * 12).endswith("…"))

    def test_nombre_valido(self):
        self.assertEqual(campus.nombre_valido("Monotonía de funciones", "Práctica: Monotonía de Funciones"),
                         "Monotonía de funciones")
        self.assertEqual(campus.nombre_valido("Bingo Mates", "Bingo Mates: juego"), "")  # ya sale del título
        self.assertEqual(campus.nombre_valido("x" * 60, "Título"), "")


class Colocar(Base):
    def pedir(self, lugar, nombre="Tres"):
        def f(esquema, sistema, contenido):
            self.assertIn("Matemáticas › Números › Decimales", esquema["properties"]["lugar"]["enum"])
            self.assertIn("Recurso 3", contenido)
            return {"lugar": lugar, "nombre": nombre}, 0.01
        return f

    def test_coloca_lo_que_falta(self):
        self.montar()
        titulos, usd = campus.colocar(self.pedir("Matemáticas › Números › Decimales"), self.registro.append)
        self.assertEqual((titulos, usd), (["Recurso 3: una prueba"], 0.01))
        d = self.doc()
        self.assertEqual(campus.paredes(d)["Matemáticas › Números › Decimales"]["apps"], [K3])
        self.assertEqual((d["nombres"][K3], d["sin_captura"][K3]), ("Tres", "pendiente"))
        self.assertEqual(self.gh.commits, ["Campus: «Recurso 3: una prueba», a Matemáticas › Números"])

    def test_una_pared_inventada_no_se_guarda(self):
        self.montar()
        self.assertEqual(campus.colocar(self.pedir("Arte › Pintura › Óleos"), self.registro.append), ([], 0.01))
        self.assertEqual(self.gh.commits, [])

    def test_si_claude_falla_se_queda_en_novedades(self):
        self.montar()

        def pedir(*a):
            raise RuntimeError("sin red")
        self.assertEqual(campus.colocar(pedir, self.registro.append), ([], 0.0))
        self.assertIn("no se ha podido colocar", self.registro[0])

    def test_sin_campus_publicado_no_hace_nada(self):
        self.montar(publicado=False)
        self.assertEqual(campus.colocar(lambda *a: self.fail("no debía preguntar"), self.registro.append), ([], 0.0))
        self.assertEqual(campus.poner_al_dia(lambda p: self.fail("no debía capturar")), {})

    def test_demasiados_sin_colocar_no_se_toca(self):
        d = clasificacion()
        for p in campus.paredes(d).values():
            p["apps"] = []
        self.montar(d)
        tope, campus.TOPE_COLOCAR = campus.TOPE_COLOCAR, 2
        self.addCleanup(setattr, campus, "TOPE_COLOCAR", tope)
        self.assertEqual(campus.colocar(lambda *a: self.fail("no debía preguntar"), self.registro.append), ([], 0.0))

    def test_si_otro_escribe_a_la_vez_se_repite(self):
        self.montar()

        def otro():
            d = self.doc()
            d["nombres"][K2] = "Dados"
            self.gh.archivos[campus.RUTA] = campus.a_texto(d).encode()
        self.gh.entrometido = otro
        campus.colocar(self.pedir("Jugar › De mesa › Dados"), self.registro.append)
        d = self.doc()
        self.assertEqual((d["nombres"][K2], campus.paredes(d)["Jugar › De mesa › Dados"]["apps"]), ("Dados", [K2, K3]))

    def test_repetir_captura(self):
        self.montar()
        self.assertTrue(campus.repetir_captura("https://ejemplo.org/1/"))
        self.assertEqual(self.doc()["sin_captura"][K1], "pendiente")
        self.assertFalse(campus.repetir_captura("https://ejemplo.org/1"))  # ya estaba pendiente
        self.assertFalse(campus.repetir_captura("https://ejemplo.org/3"))  # sin colocar


class AlDia(Base):
    def test_capturas_pendientes(self):
        d = clasificacion()
        campus.paredes(d)["Matemáticas › Números › Decimales"]["apps"] = [K3]
        d["sin_captura"].update({K3: "pendiente", K1: "pendiente"})
        self.montar(d)
        pedidas = []

        def capturar(pares):
            pedidas.extend(pares)
            return {K3: b"nueva"}, {K1: "cuenta"}
        r = campus.poner_al_dia(capturar, self.registro.append)
        self.assertEqual(sorted(pedidas), [(K1, "https://ejemplo.org/1"), (K3, "https://ejemplo.org/3")])
        self.assertEqual(self.doc()["sin_captura"], {K1: "cuenta", K2: "cuenta"})
        self.assertEqual(self.gh.archivos[f"{campus.CAPTURAS}/{K3}.webp"], b"nueva")
        self.assertEqual((r["capturas"], r["sin_captura"], self.gh.commits), (1, 1, ["Campus: 1 captura, 1 sin captura"]))

    def test_una_baja_se_lleva_su_sitio_y_su_captura(self):
        self.montar(n=1, capturas=(K1, K2))  # K2 y K3 ya no están en el repositorio
        r = campus.poner_al_dia(lambda p: self.fail("no había nada pendiente"), self.registro.append)
        d = self.doc()
        self.assertEqual((campus.colocados(d), d["sin_captura"], d["nombres"]), ({K1}, {}, {K1: "Quebrados"}))
        self.assertNotIn(f"{campus.CAPTURAS}/{K2}.webp", self.gh.archivos)
        self.assertEqual((r["bajas"], self.gh.commits), (1, ["Campus: 1 baja"]))

    def test_sin_cambios_no_hay_commit(self):
        self.montar()
        self.assertEqual(campus.poner_al_dia(lambda p: self.fail("no había nada pendiente")), {})
        self.assertEqual(self.gh.commits, [])

    def test_un_catalogo_a_medias_no_borra_nada(self):
        self.montar(n=1)
        campus.MIN_CATALOGO = 100
        with self.assertRaises(RuntimeError):
            campus.poner_al_dia(lambda p: ({}, {}))
        self.assertEqual(self.gh.commits, [])

    def test_si_otro_escribe_a_la_vez_se_repite(self):
        d = clasificacion()
        d["sin_captura"][K1] = "pendiente"
        self.montar(d)
        self.gh.entrometido = lambda: setattr(self.gh, "cabeza", "c1")
        campus.poner_al_dia(lambda p: ({K1: b"nueva"}, {}), self.registro.append)
        self.assertEqual(self.gh.archivos[f"{campus.CAPTURAS}/{K1}.webp"], b"nueva")
        self.assertNotIn(K1, self.doc()["sin_captura"])


if __name__ == "__main__":
    unittest.main()
