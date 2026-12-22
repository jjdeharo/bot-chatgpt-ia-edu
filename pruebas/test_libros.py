# SPDX-License-Identifier: AGPL-3.0-or-later
"""Los EPUB de la Biblioteca digital (ADR 0069), sin red ni Telegram: leerlos, publicarlos y quitarlos."""
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import biblioteca_publicar as bp  # noqa: E402
import libros  # noqa: E402

CONTENEDOR = '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="O/l.opf"/></rootfiles></container>'
OPF = ('<package xmlns="http://www.idpf.org/2007/opf"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>IA en el aula</dc:title>'
       '<dc:rights>CC BY 4.0</dc:rights></metadata><manifest><item id="a" href="uno%20a.xhtml"/><item id="b" href="dos.xhtml"/></manifest>'
       '<spine><itemref idref="a"/><itemref idref="b"/></spine></package>')


def epub(ruta: Path, capitulos=("<p>Hola&nbsp;a todos</p><p>Segundo</p>", "<p>Final</p>"), mas=None) -> Path:
    with zipfile.ZipFile(ruta, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("mimetype", "application/epub+zip")
        z.writestr("META-INF/container.xml", CONTENEDOR)
        z.writestr("O/l.opf", OPF)
        for n, c in zip(("uno a", "dos"), capitulos):
            z.writestr(f"O/{n}.xhtml", f"<html><head><title>No</title><style>p{{}}</style></head><body>{c}<script>no()</script></body></html>")
        for n, c in (mas or {}).items():
            z.writestr(n, c)
    return ruta


class Leer(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.d = Path(d.name)

    def test_texto_y_metadatos(self):
        f = epub(self.d / "a.epub")
        self.assertEqual(libros.tipo(f), "epub")
        self.assertEqual(libros.texto(f), "Hola a todos\n\nSegundo\n\nFinal")
        self.assertIn("rights: CC BY 4.0", libros.metadatos(f))

    def test_solo_las_primeras_paginas(self):
        f = epub(self.d / "a.epub", ("<p>" + "letra " * 2000 + "</p>", "<p>Final</p>"))
        self.assertEqual(len(libros.texto(f, 2)), 2 * libros.LETRAS_PAGINA)

    def test_lo_que_no_se_puede_leer_da_vacio(self):
        cifrado = ('<encryption xmlns:e="http://www.w3.org/2001/04/xmlenc#"><e:EncryptedData><e:CipherData><e:CipherReference URI="O/dos.xhtml"/>'
                   '</e:CipherData></e:EncryptedData></encryption>')
        self.assertEqual(libros.texto(epub(self.d / "c.epub", mas={"META-INF/encryption.xml": cifrado})), "")
        self.assertEqual(libros.texto(epub(self.d / "g.epub", ("<p>" + "a" * (libros.TOPE_CAPITULO + 1) + "</p>", ""))), "")
        roto = self.d / "r.epub"
        roto.write_bytes(epub(self.d / "a.epub").read_bytes()[:200])
        self.assertEqual((libros.tipo(roto), libros.texto(roto), libros.metadatos(roto)), (None, "", ""))
        with zipfile.ZipFile(self.d / "z.epub", "w") as z:
            z.writestr("hola.txt", "un ZIP cualquiera")
        self.assertIsNone(libros.tipo(self.d / "z.epub"))

    def test_la_letra_cifrada_no_estorba(self):
        letra = '<encryption><EncryptedData><CipherData><CipherReference URI="O/letra.otf"/></CipherData></EncryptedData></encryption>'
        self.assertIn("Final", libros.texto(epub(self.d / "l.epub", mas={"META-INF/encryption.xml": letra})))

    def test_lo_que_anuncia_telegram(self):
        self.assertEqual(libros.tipo_anunciado("a.EPUB", "application/octet-stream"), "epub")
        self.assertEqual(libros.tipo_anunciado(None, "application/epub+zip"), "epub")
        self.assertEqual(libros.tipo_anunciado("a.pdf", None), "pdf")
        self.assertIsNone(libros.tipo_anunciado("a.docx", "application/msword"))


class Publicar(unittest.TestCase):
    """Con repositorios de verdad, pero en una carpeta temporal y sin construir la web."""
    def test_se_publica_y_se_quita(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            web, almacen = t / "web", t / "biblioteca-pdf"
            for r in (web, almacen):
                r.mkdir()
                subprocess.run(["git", "init", "-q"], cwd=r, check=True)
                for k, v in (("user.name", "Prueba"), ("user.email", "prueba@example.org")):
                    subprocess.run(["git", "config", k, v], cwd=r, check=True)
            fuente = web / "biblioteca/fuente/documentos.json"
            fuente.parent.mkdir(parents=True)
            fuente.write_text(json.dumps([{"id": 1, "corto": "Otro", "almacen": "biblioteca-pdf"}]))
            (almacen / "catalogo.json").write_text("[]")
            carpetas = {n: t / n.lower() for n in ("PENDIENTES", "HECHOS", "QUITAR")}
            for c in carpetas.values():
                c.mkdir()
            n = bp.CORTE + 1
            (carpetas["PENDIENTES"] / f"{n}.json").write_text(json.dumps(
                {"id": n, "titulo": "IA", "corto": "IA", "autor": "X", "tema": "t", "licencia": "CC BY 4.0", "archivo": "ia.epub",
                 "veredicto": "guardar", "pdf": True}))
            epub(carpetas["PENDIENTES"] / f"{n}.epub")
            with mock.patch.multiple(bp, WEB=web, clon=lambda nombre: almacen if nombre == "biblioteca-pdf" else web,
                                     construir=lambda: None, registrar=lambda x: None, **carpetas):
                bp.publicar(subir=False)
                self.assertTrue((almacen / f"{n}.epub").exists())
                self.assertGreater(bp.peso_mb(almacen), 0)
                self.assertEqual(json.loads((almacen / "catalogo.json").read_text())[0]["archivo"], f"{n}.epub")
                self.assertEqual(json.loads(fuente.read_text())[0]["almacen"], "biblioteca-pdf")
                (carpetas["PENDIENTES"] / f"{n}.json").unlink()
                (carpetas["QUITAR"] / str(n)).touch()
                bp.quitar(subir=False)
                self.assertFalse((almacen / f"{n}.epub").exists())
                self.assertEqual([d["id"] for d in json.loads(fuente.read_text())], [1])


if __name__ == "__main__":
    unittest.main()
