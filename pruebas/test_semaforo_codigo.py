# SPDX-License-Identifier: AGPL-3.0-or-later
"""Semáforo (ADR 0053): las firmas de rastreo y de servicios de datos en el código de la propia web, sin red."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from semaforo_auditar import firmas_en  # noqa: E402
from semaforo_reglas import GAS_REVISADOS, resumen  # noqa: E402

GTAG = """<script async src="https://www.googletagmanager.com/gtag/js?id=G-AB12CD34EF"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}
gtag('js', new Date()); gtag('config', 'G-AB12CD34EF');</script>"""

# Lo que hace un aviso de cookies: el código de Analytics, pero sin cargar hasta que se acepta.
TRAS_EL_AVISO = """function aceptar(){const s=document.createElement('script');
s.src='https://www.googletagmanager.com/gtag/js?id='+ID;document.head.appendChild(s);}"""

# Una biblioteca de avisos de cookies que solo nombra los servicios: no es rastreo.
SOLO_NOMBRA = """const categorias={analytics:['google-analytics.com','hotjar','clarity','mixpanel'],
marketing:['facebook pixel','fbq']};"""


class Firmas(unittest.TestCase):
    def test_analytics_de_google(self):
        self.assertEqual(firmas_en(GTAG)[0], {"Google Analytics"})

    def test_analytics_que_espera_al_aviso_de_cookies(self):
        self.assertIn("Google Analytics", firmas_en(TRAS_EL_AVISO)[0])

    def test_una_mencion_no_cuenta(self):
        self.assertEqual(firmas_en(SOLO_NOMBRA), (set(), set()))

    def test_otros_rastreadores(self):
        casos = {
            "Google Tag Manager": "(window,document,'script','dataLayer','GTM-K9X2ZQ7');",
            "Píxel de Facebook": "fbq('init', '1234567890'); fbq('track', 'PageView');",
            "Hotjar": "(function(h,o,t,j,a,r){h._hjSettings={hjid:3456789,hjsv:6};",
            "Microsoft Clarity": '(function(c,l,a,r,i,t,y){})(window, document, "clarity", "script", "abcdef1234");',
            "Mixpanel": 'mixpanel.init("0123456789abcdef0123456789abcdef");',
            "Yandex Metrica": 'ym(98765432, "init", {clickmap:true});',
        }
        for nombre, codigo in casos.items():
            with self.subTest(nombre):
                self.assertEqual(firmas_en(codigo)[0], {nombre})

    def test_servicios_de_datos(self):
        casos = {
            "Firebase": 'const firebaseConfig = { apiKey: "x", authDomain: "mi-app-1234.firebaseapp.com", projectId: "mi-app" };',
            "Supabase": 'createClient("https://abcdefghijklmnopqrst.supabase.co", clave)',
            "Formulario de Google": 'fetch("https://docs.google.com/forms/d/e/1FAIpQLSe/formResponse")',
            "Apps Script de Google": 'const API = "https://script.google.com/macros/s/AKfycbx1234567890abcdefghij/exec";',
        }
        for nombre, codigo in casos.items():
            with self.subTest(nombre):
                self.assertEqual(firmas_en(codigo), (set(), {nombre}))

    def test_codigo_limpio(self):
        self.assertEqual(firmas_en("<html><body><canvas id=c></canvas><script>dibujar()</script></body></html>"),
                         (set(), set()))


def vista(**extra) -> dict:
    """Lo que el examen ve de una aplicación estática que no conecta con nada al abrirla."""
    return {"url": "https://alguien.github.io/juego/", "url_final": "https://alguien.github.io/juego/", "titulo": "Juego",
            "http_status": 200, "terceros": {}, "envios_terceros": [], "fecha_auditoria": "2026-12-06"} | extra


class Color(unittest.TestCase):
    def test_sin_nada_es_verde(self):
        self.assertEqual(resumen(vista())["semaforo"], "VERDE")

    def test_servicio_de_datos_en_el_codigo_es_amarillo(self):
        x = resumen(vista(datos_en_codigo=["Apps Script de Google"]))
        self.assertEqual(x["semaforo"], "AMARILLO")
        self.assertIn("Al usar alguna de sus funciones, conecta con Apps Script de Google", x["motivo"])
        self.assertIn("amarillo por precaución", x["motivo"])

    def test_apps_script_revisado_a_mano_es_verde(self):
        gas = next(iter(GAS_REVISADOS))
        x = resumen(vista(datos_en_codigo=["Apps Script de Google"], apps_script=[gas]))
        self.assertEqual(x["semaforo"], "VERDE")
        self.assertIn("revisado a mano", x["motivo"])
        # visto por la red, como el visor con un enlace de Drive
        x = resumen(vista(terceros={"backend_api": ["script.google.com"]}, apps_script=[gas]))
        self.assertEqual(x["semaforo"], "VERDE")

    def test_apps_script_de_otro_sigue_en_amarillo(self):
        gas = next(iter(GAS_REVISADOS))
        x = resumen(vista(datos_en_codigo=["Apps Script de Google"], apps_script=[gas, "AKfycbOtroDespliegue1234567890"]))
        self.assertEqual(x["semaforo"], "AMARILLO")

    def test_no_se_repite_lo_que_ya_se_vio_por_la_red(self):
        x = resumen(vista(terceros={"backend_api": ["firestore.googleapis.com"]}, datos_en_codigo=["Firebase"]))
        self.assertEqual(x["semaforo"], "AMARILLO")
        self.assertEqual(x["motivo"].count("Firebase"), 1)

    def test_rastreador_en_el_codigo_es_rojo(self):
        x = resumen(vista(rastreo_en_codigo=["Google Analytics"]))
        self.assertEqual(x["semaforo"], "ROJO")
        self.assertIn("Lleva en su código analítica comercial", x["motivo"])

    def test_rastreador_por_la_red_sigue_igual(self):
        x = resumen(vista(terceros={"analitica": ["region1.google-analytics.com"]}, rastreo_en_codigo=["Google Analytics"]))
        self.assertEqual(x["semaforo"], "ROJO")
        self.assertTrue(x["motivo"].startswith("Carga analítica comercial"))


if __name__ == "__main__":
    unittest.main()
