# SPDX-License-Identifier: AGPL-3.0-or-later
"""Los enlaces que dejan de abrirse (ADR 0080). Sin red ni Telegram: lo que responde cada enlace es de mentira.

    .venv/bin/python -m unittest pruebas/test_enlaces.py
"""
import asyncio
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "scripts"))
sys.path.insert(0, str(AQUI))
import bot  # noqa: E402
import catalogo  # noqa: E402
import enlaces  # noqa: E402
import plazos  # noqa: E402
import semaforo  # noqa: E402
import semaforo_auditar as auditar  # noqa: E402
from test_plazos import Hoja, fila  # noqa: E402
from test_revision import bot_sin_arrancar  # noqa: E402

JUANJO = 1000
DIA = date(2027, 1, 1)
ROTO, RECHAZO, LENTA, BIEN = "https://a.github.io/Roto/", "https://b.es/no-entras", "https://c.es/lenta", "https://d.es/bien"
NO_EXISTE = ("roto", "la página no existe, error 404")
NO_ENTRA = ("rechazo", "el servidor no deja entrar, error 403")


def app(url, titulo):
    return {"url": url, "titulo": titulo, "autor": "Ana Pérez"}


APPS = [app(ROTO, "Roto"), app(RECHAZO, "Rechazo"), app(LENTA, "Lenta")] + [app(f"{BIEN}/{n}", f"Bien {n}") for n in range(40)]
VISTAS = [{"http_status": 404}, {"http_status": 403}, {"http_status": 0, "error": "TimeoutError"}] + [{"http_status": 200}] * 40


class Enlaces(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        self.responde = {ROTO: NO_EXISTE, RECHAZO: NO_ENTRA}   # lo demás se abre
        self.mandados, self.correos = [], []
        self.duenos = {"recursos": {catalogo.normalizar(ROTO): 7}, "correos": {}, "nombres": {}}
        for p in (mock.patch.object(enlaces, "ESTADO", d / "enlaces.json"),
                  mock.patch.object(enlaces, "mirar", lambda u: self.responde.get(u)),
                  mock.patch.object(semaforo, "DUENOS", d / "catalogo.json"),
                  mock.patch.object(semaforo, "JUANJO", JUANJO), mock.patch.object(bot, "JUANJO", JUANJO),
                  mock.patch.object(semaforo, "AVISOS_ENLACES", "autores"),
                  mock.patch.object(semaforo, "registrar", lambda t: None),
                  mock.patch.object(semaforo, "telegram", self.telegram),
                  mock.patch.object(semaforo.catalogo_datos, "filas", lambda: [fila(ROTO, "Roto", self.correo)]),
                  mock.patch.object(semaforo.catalogo_datos, "correo_de", lambda u: self.correo),
                  mock.patch.object(semaforo.catalogo_datos, "enviar_correo", self.enviar_correo),
                  mock.patch.object(catalogo, "DUENOS", d / "catalogo.json"),
                  mock.patch.object(catalogo, "AVISOS", d / "avisos.json"),
                  mock.patch.object(plazos, "RETIRADOS", d / "retirados.json")):
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(self.tmp.cleanup)
        self.correo = ""
        catalogo.guardar_duenos(self.duenos)

    def telegram(self, chat, texto, botones=None):
        self.mandados.append((chat, texto, botones))
        return True

    def enviar_correo(self, correo, asunto, texto):
        self.correos.append((correo, asunto, texto))
        return True

    def noches(self, n, desde=DIA, vistas=VISTAS):
        for k in range(n):
            d = enlaces.anotar(APPS, vistas, desde + timedelta(days=k), mirar=enlaces.mirar, registrar=lambda t: None)
        return d

    def manana(self, dia):
        class Reloj(semaforo.datetime):
            @classmethod
            def now(cls, tz=None):
                return cls(dia.year, dia.month, dia.day, 9, 0)
        with mock.patch.object(semaforo, "datetime", Reloj):
            return semaforo.avisos_de_enlaces()

    # --- la cuenta ---
    def test_codigos(self):
        self.assertIsNone(enlaces.de_codigo(200))
        for codigo, clase in ((404, "roto"), (410, "roto"), (503, "roto"), (401, "rechazo"), (403, "rechazo"), (429, "rechazo")):
            self.assertEqual(enlaces.de_codigo(codigo)[0], clase)

    def test_cuenta_noches_y_solo_lo_que_tampoco_se_abre_de_forma_sencilla(self):
        d = self.noches(3)
        self.assertEqual({f["titulo"]: f["noches"] for f in d["fallos"].values()}, {"Roto": 3, "Rechazo": 3})

    def test_dos_pasadas_el_mismo_dia_son_una_noche(self):
        self.noches(1)
        self.assertEqual(self.noches(1)["fallos"][catalogo.normalizar(ROTO)]["noches"], 1)

    def test_si_se_abre_una_noche_vuelve_a_empezar(self):
        self.noches(6)
        del self.responde[ROTO]
        self.assertNotIn(catalogo.normalizar(ROTO), self.noches(1, DIA + timedelta(days=6))["fallos"])
        self.responde[ROTO] = NO_EXISTE
        self.assertEqual(self.noches(1, DIA + timedelta(days=7))["fallos"][catalogo.normalizar(ROTO)]["noches"], 1)

    def test_sin_conexion_en_el_nas_la_noche_no_cuenta(self):
        self.noches(6)
        self.responde.update({a["url"]: ("roto", "el servidor no responde") for a in APPS})
        d = self.noches(1, DIA + timedelta(days=6), [{"http_status": 0}] * len(APPS))
        self.assertEqual(d["fallos"][catalogo.normalizar(ROTO)]["noches"], 6)
        self.assertEqual(len(d["fallos"]), 2)

    def test_una_descarga_o_una_pagina_sin_leer_no_son_fallos(self):
        self.assertFalse(enlaces.en_la_pasada({"descarga": True, "http_status": 0, "error": "x"}))
        self.assertFalse(enlaces.en_la_pasada({"http_status": 200, "dom_sin_leer": True}))

    # --- los avisos ---
    def test_a_las_seis_noches_nada_y_a_las_siete_una_vez(self):
        self.noches(6)
        self.assertEqual(self.manana(DIA + timedelta(days=5)), {"avisados": 0, "preguntados": 0})
        self.noches(1, DIA + timedelta(days=6))
        self.assertEqual(self.manana(DIA + timedelta(days=6))["avisados"], 2)
        # El autor recibe solo el del enlace roto; Juanjo, ese y el del rechazo.
        self.assertEqual([c for c, _, _ in self.mandados], [7, JUANJO, JUANJO])
        self.assertIn("7 noches seguidas", self.mandados[0][1])
        self.assertIn("Aviso a su autor: Telegram", self.mandados[1][1])
        self.assertIn("No he avisado a su autor", self.mandados[2][1])
        self.noches(1, DIA + timedelta(days=7))
        self.assertEqual(self.manana(DIA + timedelta(days=7))["avisados"], 0)

    def test_si_por_la_manana_ya_se_abre_no_se_avisa(self):
        self.noches(7)
        self.responde.clear()
        self.assertEqual(self.manana(DIA + timedelta(days=6))["avisados"], 0)
        self.assertEqual(self.mandados, [])

    def test_por_correo_y_sin_ninguna_via(self):
        catalogo.guardar_duenos({"recursos": {}, "correos": {}, "nombres": {}})
        self.correo = "ana@x.es"
        self.noches(7)
        self.manana(DIA + timedelta(days=6))
        self.assertEqual(self.correos[0][0], "ana@x.es")
        self.assertIn("Aviso a su autor: correo", self.mandados[0][1])

    def test_sin_forma_de_avisar_al_autor_lo_sabe_juanjo_una_vez(self):
        catalogo.guardar_duenos({"recursos": {}, "correos": {}, "nombres": {}})
        self.noches(7)
        self.manana(DIA + timedelta(days=6))
        self.manana(DIA + timedelta(days=7))
        self.assertEqual(sum("nadie, no hay forma" in t for _, t, _ in self.mandados), 1)

    def test_en_prueba_solo_lo_ve_juanjo_una_vez_y_despues_sale(self):
        self.noches(7)
        with mock.patch.object(semaforo, "AVISOS_ENLACES", "juanjo"):
            self.manana(DIA + timedelta(days=6))
            self.manana(DIA + timedelta(days=7))
        self.assertEqual({c for c, _, _ in self.mandados}, {JUANJO})
        self.assertEqual(sum("[Prueba" in t for _, t, _ in self.mandados), 1)
        self.manana(DIA + timedelta(days=8))
        self.assertIn(7, [c for c, _, _ in self.mandados])

    # --- lo compartido en Gemini ---
    def test_gemini_se_reconoce(self):
        for u in ("https://gemini.google.com/share/1721b0fa918c", "https://g.co/gemini/share/e132c71d26bd"):
            self.assertTrue(auditar.es_gemini(u))
        for u in ("https://gemini.google.com/app", "https://g.co/otra", "https://a.github.io/share/x", ""):
            self.assertFalse(auditar.es_gemini(u))

    def gemini(self, respuestas):
        """respuestas: lo que da cada visita, en orden; la última se repite."""
        async def visita(_, u):
            r = respuestas[u]
            return r.pop(0) if len(r) > 1 else r[0]
        return asyncio.run(auditar.gemini_caidos([u for u in respuestas if u != auditar.GEMINI_INVENTADO], visita, "navegador"))

    def test_gemini_caido_solo_si_se_ve_dos_veces_y_la_senal_vale(self):
        a, b, c, x = "https://g.co/gemini/share/a", "https://g.co/gemini/share/b", "https://g.co/gemini/share/c", auditar.GEMINI_INVENTADO
        self.assertEqual(self.gemini({x: [True], a: [None, True, True], b: [True, False], c: [None]}), {a: True, b: False, c: None})
        self.assertEqual(self.gemini({x: [None], a: [True], b: [False]}), {a: True, b: False})   # hay de los dos: vale
        self.assertIsNone(self.gemini({x: [False], a: [True], b: [False]}))  # la inventada parece viva: no es de fiar
        self.assertIsNone(self.gemini({x: [True], a: [True], b: [True]}))    # todos a la vez: tampoco
        self.assertIsNone(self.gemini({x: [True], a: [True], b: [None]}))
        self.assertEqual(self.gemini({x: [True], a: [True]}), {a: True})     # uno solo: manda la inventada
        self.assertIsNone(self.gemini({x: [None], a: [True]}))

    def test_gemini_se_cuenta_y_una_noche_en_duda_ni_suma_ni_borra(self):
        g = "https://g.co/gemini/share/ABC"
        apps, vistas = APPS + [app(g, "Gema")], VISTAS + [{"http_status": 200}]
        def noche(k, gemini):
            return enlaces.anotar(apps, vistas, DIA + timedelta(days=k), mirar=enlaces.mirar, registrar=lambda t: None,
                                  gemini=gemini)["fallos"].get(catalogo.normalizar(g), {}).get("noches")
        noches = [{g: True}, {g: True}, None, {g: None}, {g: True}, {g: False}]
        self.assertEqual([noche(k, n) for k, n in enumerate(noches)], [1, 2, 2, 2, 3, None])

    def test_varios_de_una_persona_van_en_un_solo_mensaje(self):
        gs = [f"https://gemini.google.com/share/{k}" for k in "abc"]
        apps, vistas = APPS + [app(g, f"Gema {g[-1]}") for g in gs], VISTAS + [{"http_status": 200}] * 3
        filas = [fila(ROTO, "Roto")] + [fila(g, "Gema", "maite@x.es") for g in gs]
        for k in range(7):
            enlaces.anotar(apps, vistas, DIA + timedelta(days=k), mirar=enlaces.mirar, registrar=lambda t: None, gemini=dict.fromkeys(gs, True))
        with mock.patch.object(semaforo.catalogo_datos, "filas", lambda: filas), \
                mock.patch.object(semaforo.catalogo_datos, "correo_de", lambda u: "maite@x.es" if u in gs else ""):
            self.assertEqual(self.manana(DIA + timedelta(days=6))["avisados"], 5)
        self.assertEqual(len(self.correos), 1)
        self.assertIn("3 recursos tuyos", self.correos[0][1])
        for g in gs:
            self.assertIn(g, self.correos[0][2])
        self.assertEqual([c for c, _, _ in self.mandados], [7, JUANJO, JUANJO, JUANJO])   # Ana; y Roto, Rechazo y las Gemas

    # --- la pregunta y los botones ---
    def hasta_la_pregunta(self):
        self.noches(7)
        self.manana(DIA + timedelta(days=6))
        self.noches(30, DIA + timedelta(days=7))
        self.mandados.clear()
        self.assertEqual(self.manana(DIA + timedelta(days=35))["preguntados"], 0)
        self.assertEqual(self.manana(DIA + timedelta(days=36))["preguntados"], 1)   # el rechazo no se pregunta
        self.assertEqual(self.manana(DIA + timedelta(days=37))["preguntados"], 0)
        chat, texto, botones = self.mandados[-1]
        self.assertEqual(chat, JUANJO)
        self.assertIn("¿Lo retiro?", texto)
        return [x["callback_data"] for x in botones["inline_keyboard"][0]]

    def el_bot(self):
        b = bot_sin_arrancar()
        b.hoja = Hoja([fila(ROTO, "Roto")])
        self.dicho = []
        b.enviar = lambda chat, texto, *a, **k: self.dicho.append((chat, texto))
        b.tg = lambda *a, **k: {}
        return b

    def test_retirarlo_guarda_la_ficha_y_se_puede_devolver(self):
        si, _ = self.hasta_la_pregunta()
        self.assertLessEqual(len(si.encode()), 64)
        b = self.el_bot()
        b.boton_enlace(si, {})
        self.assertEqual(b.hoja.borrados, [ROTO])
        copia = plazos.leer_retirados()[catalogo.normalizar(ROTO)]
        self.assertEqual(copia["dueno_uid"], 7)
        self.assertNotIn(catalogo.normalizar(ROTO), catalogo.leer_duenos()["recursos"])
        b.boton_enlace(si, {})   # un segundo toque
        self.assertEqual(b.hoja.borrados, [ROTO])
        self.assertEqual(plazos.restaurar(ROTO, b.hoja), "Restaurado.")
        self.assertEqual(catalogo.leer_duenos()["recursos"][catalogo.normalizar(ROTO)], 7)

    def test_dejarlo_o_que_ya_se_abra_no_retira_nada(self):
        si, no = self.hasta_la_pregunta()
        b = self.el_bot()
        b.boton_enlace(no, {})
        self.responde.clear()
        b.boton_enlace(si, {})
        self.assertEqual(b.hoja.borrados, [])
        self.assertIn("ahora sí se abre", self.dicho[-1][1])

    def test_solo_juanjo_puede_tocar_los_botones(self):
        si, _ = self.hasta_la_pregunta()
        b = self.el_bot()
        b.en_hilo = lambda f, *a: f(*a)
        b.antispam = mock.Mock(respuesta=lambda cq: False, deshacer=lambda cq: False)
        b.fijar_lengua = lambda *a: None
        for uid, borrados in ((7, []), (JUANJO, [ROTO])):
            b.boton({"id": "1", "from": {"id": uid}, "data": si, "message": {"chat": {"id": uid}, "message_id": 1}})
            self.assertEqual(b.hoja.borrados, borrados)


if __name__ == "__main__":
    unittest.main()
