# SPDX-License-Identifier: AGPL-3.0-or-later
"""Lectura de una página que enseña el recurso dentro de un marco (ADR 0004, punto 1), sin red."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import catalogo  # noqa: E402

PORTAL = "https://portal.ejemplo.org/es/recursos/mapa"
RECURSO = "https://portal.ejemplo.org/contenido/mapa.html"
HTML_RECURSO = ("<html><head><!-- SPDX-License-Identifier: AGPL-3.0-or-later --></head><body>"
                + "<p>Explora el mapa y contesta.</p>" * 40 + "</body></html>")


def portal(cuerpo: str) -> str:
    return f"<html><body><nav>Recursos</nav>{cuerpo}<script>{'var x=1;' * 15_000}</script></body></html>"


class Marcos(unittest.TestCase):
    def leer(self, paginas: dict, url: str = PORTAL):
        self.pedidas = []

        def descargar(u, limite=0):
            self.pedidas.append(u)
            if u not in paginas:
                raise OSError("no se abre")
            return 200, u, "text/html", paginas[u].encode()
        with mock.patch.object(catalogo, "descargar", descargar), \
                mock.patch.object(catalogo, "direccion_publica", return_value=True):
            return catalogo.leer_url(url)

    def test_lee_lo_enmarcado_y_lo_pone_delante(self):
        texto, aviso = self.leer({PORTAL: portal(f'<iframe src="{RECURSO}"></iframe>'), RECURSO: HTML_RECURSO})
        self.assertIsNone(aviso)
        self.assertIn("SPDX-License-Identifier: AGPL-3.0-or-later", texto)
        self.assertLess(texto.find("Explora el mapa"), texto.find("var x=1"))
        self.assertLessEqual(len(texto), catalogo.MAX_CODIGO)

    def test_direcciones(self):
        def de(etiqueta):
            return catalogo.marcos_de(PORTAL, portal(etiqueta))
        self.assertEqual(de('<iframe src="/contenido/mapa.html">'), [RECURSO])
        self.assertEqual(de('<iframe src="about:blank" data-src="/contenido/mapa.html">'), [RECURSO])
        self.assertEqual(de(f'<iframe src="{RECURSO}"></iframe><iframe src="{RECURSO}#fase2">'), [RECURSO])
        for no in ("https://www.youtube.com/embed/a", "https://www.youtube-nocookie.com/embed/a",
                   "https://www.googletagmanager.com/ns.html?id=G", "about:blank", PORTAL):
            self.assertEqual(de(f'<iframe src="{no}"></iframe>'), [], no)
        self.assertEqual(de(f"<script>const t = '<iframe src=\"{RECURSO}\">';</script>"), [])

    def test_con_texto_propio_no_se_sigue(self):
        self.leer({PORTAL: portal("<p>Teoría y ejercicios.</p>" * 200 + f'<iframe src="{RECURSO}"></iframe>')})
        self.assertNotIn(RECURSO, self.pedidas)

    def test_no_sigue_una_cadena(self):
        otro = "https://otro.ejemplo.org/"
        self.leer({PORTAL: portal(f'<iframe src="{RECURSO}">'), RECURSO: portal(f'<iframe src="{otro}">')})
        self.assertIn(RECURSO, self.pedidas)
        self.assertNotIn(otro, self.pedidas)

    def test_un_marco_que_no_se_abre_no_impide_leer_la_pagina(self):
        texto, aviso = self.leer({PORTAL: portal(f'<iframe src="{RECURSO}">')})
        self.assertIsNone(aviso)
        self.assertTrue(catalogo.lectura_incompleta(texto))
        self.assertIn("Recursos", texto)


if __name__ == "__main__":
    unittest.main()
