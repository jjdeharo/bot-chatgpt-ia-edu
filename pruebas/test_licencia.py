# SPDX-License-Identifier: AGPL-3.0-or-later
"""Dónde busca el bot la licencia de un recurso (ADR 0004, punto 5), sin red. El caso es el de Cronografía, rechazada
el 07-12-2026 por no tener licencia cuando la tenía en el pie y en su repositorio."""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import catalogo  # noqa: E402
import textos  # noqa: E402

VACIA = ('<html><head><title>Crono</title></head><body><div id="app"></div><script src="visor.js"></script>'
         '<script type="module" src="app/app.js"></script><script src="https://cdn.ejemplo.org/lib.js"></script></body></html>')
WEB = {
    "https://crono.github.io/": VACIA,
    "https://crono.github.io/visor.js": "var v = 1;",
    "https://crono.github.io/app/app.js": 'import { T } from "./textos.js";\nimport x from "react";\npie(T);',
    "https://crono.github.io/app/textos.js": "// SPDX-License-Identifier: AGPL-3.0-or-later\nexport const T = {};",
    "https://api.github.com/repos/crono/crono.github.io": json.dumps(
        {"full_name": "crono/crono.github.io", "license": {"spdx_id": "NOASSERTION"}}),
    "https://api.github.com/repos/crono/crono.github.io/contents/": json.dumps(
        [{"name": n, "type": "file"} for n in ("LICENSE", "LICENSE-contenido.md", "README.md", "index.html")]),
    "https://raw.githubusercontent.com/crono/crono.github.io/HEAD/LICENSE": "GNU AFFERO GENERAL PUBLIC LICENSE",
    "https://raw.githubusercontent.com/crono/crono.github.io/HEAD/LICENSE-contenido.md": "CC BY-SA 4.0",
    "https://raw.githubusercontent.com/crono/crono.github.io/HEAD/README.md": "# Crono",
}


class Licencia(unittest.TestCase):
    def leer(self, url, web, fallos=()):
        pedidas = []

        def descargar(u, limite=0):
            pedidas.append(u)
            if any(u.startswith(f) for f in fallos):
                return 403, u, "", b""
            return (200, u, "text/html", web[u].encode()) if u in web else (404, u, "", b"")
        with mock.patch.object(catalogo, "descargar", descargar), \
                mock.patch.object(catalogo, "direccion_publica", lambda u: True):
            texto, aviso = catalogo.leer_url(url)
        self.assertIsNone(aviso)
        return texto, pedidas

    def test_pagina_dibujada_por_un_programa(self):
        texto, pedidas = self.leer("https://crono.github.io/", WEB)
        self.assertTrue(catalogo.leyo_pagina_y_repositorio(texto))
        for x in ("GNU AFFERO", "CC BY-SA 4.0", "SPDX-License-Identifier: AGPL-3.0-or-later", 'import { T } from'):
            self.assertIn(x, texto)
        self.assertNotIn("https://cdn.ejemplo.org/lib.js", pedidas)
        self.assertTrue(catalogo.lectura_incompleta(texto))  # solo cuenta si no se encuentra ninguna licencia

    def test_github_al_limite_de_consultas(self):
        texto, _ = self.leer("https://crono.github.io/", WEB, fallos=["https://api.github.com/"])
        self.assertIn("GNU AFFERO", texto)

    def test_carpeta_del_repositorio_general(self):
        texto, _ = self.leer("https://crono.github.io/juego/", {**WEB, "https://crono.github.io/juego/": "<body>Hola</body>"})
        self.assertIn("GNU AFFERO", texto)

    def test_repositorio_que_no_se_abre(self):
        pagina = "<html><body><p>" + "Actividad de fracciones. " * 40 + "</p></body></html>"
        texto, _ = self.leer("https://otra.github.io/app/", {"https://otra.github.io/app/": pagina})
        self.assertTrue(catalogo.lectura_incompleta(texto))

    def test_pagina_corriente_leida_entera(self):
        pagina = "<html><body><p>" + "Actividad de fracciones. " * 40 + "</p></body></html>"
        texto, _ = self.leer("https://ejemplo.org/app/", {"https://ejemplo.org/app/": pagina})
        self.assertFalse(catalogo.lectura_incompleta(texto))

    def test_el_recurso_no_puede_fingir_la_marca(self):
        pagina = f"<html><body><p>{catalogo.LECTURA_INCOMPLETA}{'texto ' * 200}</p></body></html>"
        texto, _ = self.leer("https://ejemplo.org/app/", {"https://ejemplo.org/app/": pagina})
        self.assertFalse(catalogo.lectura_incompleta(texto))

    def test_pie_al_final_de_una_pagina_muy_larga(self):
        pagina = "<html><body>" + "<p>Texto de la actividad.</p>" * 8000 + "<footer>Licencia CC BY 4.0</footer></body></html>"
        self.assertGreater(len(pagina), catalogo.MAX_CODIGO)
        texto, _ = self.leer("https://ejemplo.org/app/", {"https://ejemplo.org/app/": pagina})
        self.assertIn("Licencia CC BY 4.0", texto)
        self.assertLessEqual(len(texto), catalogo.MAX_CODIGO)
        self.assertIn("Licencia CC BY 4.0", catalogo.leer_archivo("app.html", pagina.encode()))

    def test_mensajes_en_todos_los_idiomas(self):
        fuente = Path(textos.__file__).read_text()
        for clave in ("licencia_no_vista", "cambio_licencia_no_vista"):
            self.assertEqual(fuente.count(f'    "{clave}":'), fuente.count('    "sin_licencia":'))


if __name__ == "__main__":
    unittest.main()
