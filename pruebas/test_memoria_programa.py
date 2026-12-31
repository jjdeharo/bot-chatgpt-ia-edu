# SPDX-License-Identifier: AGPL-3.0-or-later
"""Lo que el bot recuerda de lo que hizo, y rehacer el anuncio de «¡Comparte tu App!» (revisión de las
preguntas sin resolver del 21-11-2026, ADR 0052).

Sin red, sin Telegram y sin gastar API.

    .venv/bin/python -m unittest pruebas/test_memoria_programa.py
"""
import json
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "scripts"))
sys.path.insert(0, str(AQUI))
import bot  # noqa: E402
import campus  # noqa: E402
import consultar  # noqa: E402
import karla  # noqa: E402
import textos  # noqa: E402
from test_revision import bot_sin_arrancar  # noqa: E402

UID = 503
FICHA = {"titulo": "Simulador de máquinas simples", "url": "https://ejemplo.org/maquinas/", "autor": "Ana Pérez"}


class NotaDeBusquedas(unittest.TestCase):
    def test_sin_buscar(self):
        self.assertIn("sin hacer ninguna búsqueda", consultar.nota_busquedas([]))
        self.assertIn("sin hacer ninguna búsqueda", consultar.nota_busquedas(["ayuda_para_ensenar"]))

    def test_con_busquedas(self):
        nota = consultar.nota_busquedas(['buscar_mensajes({"consulta": "musicogramas", "n": 12})',
                                         'buscar_repositorio({"consulta": "música primaria"})', "preparar_incidencia"])
        self.assertIn("3 búsquedas", nota)
        self.assertIn("buscar_mensajes «musicogramas»", nota)
        self.assertIn("preparar_incidencia", nota)

    def test_larga_se_acorta(self):
        nota = consultar.nota_busquedas([f'buscar_mensajes({{"consulta": "tema {i} {"x" * 50}"}})' for i in range(20)])
        self.assertIn("20 búsquedas", nota)
        self.assertLess(len(nota), 520)

    def test_si_la_imita_se_quita(self):
        texto, marca, _ = consultar.quitar_marcas(
            "Esto es lo que hay.\n\n[Nota del programa: para esta respuesta se hicieron 2 búsquedas: x.]\n[[sin resultado]]")
        self.assertEqual(texto, "Esto es lo que hay.")
        self.assertEqual(marca, "sin resultado")

    def test_una_marca_inventada_no_llega(self):
        # Karla terminó una respuesta con «[[sin sentido]]» (02-12-2026): no es de las tres, y salía tal cual
        texto, marca, _ = consultar.quitar_marcas("Si tienes alguna duda sobre eXeLearning, dime.\n[[sin sentido]]")
        self.assertEqual(texto, "Si tienes alguna duda sobre eXeLearning, dime.")
        self.assertIsNone(marca)
        # una fuente con enlace no se toca
        texto, _, _ = consultar.quitar_marcas("Está en el manual. [[https://t.me/eXeLearning/1]]")
        self.assertIn("[[https://t.me/eXeLearning/1]]", texto)

    def test_los_dos_bots_saben_que_viven_en_vilamussol(self):
        self.assertIn("bilateria.org/vilamussol/index.html", karla.COMO)
        self.assertIn("Taller de eXeLearning", karla.COMO)
        self.assertIn("bilateria.org/vilamussol/index.html", consultar.SISTEMA)


class NombresInternos(unittest.TestCase):
    NOMBRES = [h["name"] for h in consultar.HERRAMIENTAS]

    def test_con_herramienta_se_quita(self):
        t = consultar.sin_nombres_internos("Si vols canviar la llicència abans, digues-m'ho i ho farem amb `cambiar_ficha`.",
                                           self.NOMBRES, "ca")
        self.assertEqual(t, "Si vols canviar la llicència abans, digues-m'ho i ho farem.")

    def test_suelto_se_dice_con_palabras(self):
        t = consultar.sin_nombres_internos("Lo puedes pedir con tus palabras: cambiar_ficha lo hace.", self.NOMBRES, "es")
        self.assertEqual(t, "Lo puedes pedir con tus palabras: cambiar la ficha lo hace.")
        t = consultar.sin_nombres_internos("Según buscar_mensajes, no hay nada.", self.NOMBRES, "gl")
        self.assertEqual(t, "Según a busca, no hay nada.")

    def test_sin_nombres_no_cambia(self):
        t = "Para cambiar la ficha, dímelo con tus palabras."
        self.assertEqual(consultar.sin_nombres_internos(t, self.NOMBRES, "es"), t)

    def test_karla(self):
        nombres = [h["name"] for h in karla.HERRAMIENTAS + [karla.PREPARAR]]
        self.assertNotIn("preparar_incidencia", consultar.sin_nombres_internos("Lo hago con preparar_incidencia.", nombres))


class NotasDelPrograma(unittest.TestCase):
    def setUp(self):
        self.b = bot_sin_arrancar()
        self.b.token = "x"

    def test_entran_una_vez_y_caducan(self):
        b = self.b
        b.nota_programa(UID, "el bot ha enseñado una ficha.")
        b.notas_prog[UID].insert(0, (time.time() - bot.MEMORIA_MIN * 60 - 5, "una vieja."))
        notas = b.notas_pendientes(UID)
        self.assertEqual(notas, "[Nota del programa: el bot ha enseñado una ficha.]\n")
        self.assertEqual(b.notas_pendientes(UID), "")

    def test_como_mucho_cuatro(self):
        for i in range(6):
            self.b.nota_programa(UID, f"nota {i}.")
        self.assertEqual(self.b.notas_pendientes(UID).count("[Nota del programa:"), 4)



class NotasDeLaBiblioteca(unittest.TestCase):
    """El 11-12-2026, tras publicar el marco de la UNESCO, Juanjo preguntó «se habia hablado de este documento en
    las conversaciones?» y el bot contestó que no veía ningún documento: la biblioteca no dejaba notas."""
    FICHA = ("**MARCO DE COMPETENCIAS PARA ESTUDIANTES EN MATERIA DE IA**\n\nUNESCO. (2025). Marco… "
             "https://doi.org/10.54675/EKCU4552\n\n**Resumen**\nTexto.\n\n**Licencia**\nCC BY-SA 3.0 IGO")

    def setUp(self):
        b = self.b = bot_sin_arrancar()
        b.token = "x"
        b.apuntar = lambda *a, **k: None
        b.antispam.respuesta = lambda cq: False
        b.antispam.deshacer = lambda cq: False
        b.fijar_lengua = lambda uid, de: None
        b.en_hilo = lambda f, *a: f(*a)
        b.avisar_juanjo = lambda *a, **k: None
        b.grupos_de = lambda uid, al_dia=False: {bot.BIBLIOTECA.clave}
        b.repetido_biblioteca = lambda *a: None
        b.publicar = lambda p: ("https://t.me/ChatGPTedu/21753/55441", bot.BIBLIOTECA.id, [55440, 55441])
        b.pendientes[UID] = {"clave": "k1", "ficha": self.FICHA, "compartir": True, "autor": "Juanjo",
                             "momento": time.time(), "claves": ["x"]}

    def pulsar(self, data):
        self.b.boton({"id": "1", "from": {"id": UID}, "data": data, "message": {"chat": {"id": UID}, "message_id": 7}})

    def test_ficha_y_publicacion(self):
        b = self.b
        b.ensenar_documento(UID, UID)
        self.pulsar("publicar:k1")
        notas = b.notas_pendientes(UID)
        self.assertIn("la ficha de este documento", notas)
        self.assertIn("https://doi.org/10.54675/EKCU4552", notas)
        self.assertIn("ha publicado en la Biblioteca digital el documento «MARCO DE COMPETENCIAS", notas)
        self.assertIn("https://t.me/ChatGPTedu/21753/55441", notas)

    def test_cancelada(self):
        self.pulsar("cancelar:k1")
        self.assertIn("ha cancelado la ficha de «MARCO DE COMPETENCIAS", self.b.notas_pendientes(UID))


class RehacerElAnuncio(unittest.TestCase):
    def setUp(self):
        # Sin red: el recurso ya está en la web, así que no hay aviso del campus.
        for nombre, valor in (("clave_de", lambda url: "20261211100000000"), ("publicados", lambda: {"20261211100000000"})):
            parche = mock.patch.object(campus, nombre, valor)
            parche.start()
            self.addCleanup(parche.stop)
        b = self.b = bot_sin_arrancar()
        b.token = "x"
        b.apuntar = lambda *a, **k: None
        b.compartir[UID] = {"ficha": FICHA, "usuario": "ana", "texto": "Ana Pérez ha compartido su simulador.",
                            "momento": time.time()}

    def botones(self, metodo="sendMessage"):
        llamada = [k for m, k in self.b.llamadas if m == metodo and k.get("reply_markup")][-1]
        return [x["callback_data"] for fila in llamada["reply_markup"]["inline_keyboard"] for x in fila]

    def test_publicar_quitar_y_rehacer(self):
        b = self.b
        b.boton_compartir(UID, "rcp")
        self.assertIn((UID, 99), b.anunciados)
        self.assertIn("ha publicado en «¡Comparte tu App!»", b.notas_pendientes(UID))
        quitar = next(c for c in self.botones() if c.startswith("rcq:"))
        b.boton_recurso(UID, quitar)
        self.assertIn(("deleteMessage", {"chat_id": bot.CATALOGO.id, "message_id": 99}), b.llamadas)
        self.assertEqual(b.llamadas[-1][1]["text"], textos.texto("es", "quitado_grupo"))
        self.assertEqual(self.botones(), ["rcr:99"])
        self.assertIn("ha quitado del grupo", b.notas_pendientes(UID))
        b.compartir.clear()
        b.boton_recurso(UID, "rcr:99")
        self.assertEqual(b.enviados[-1], textos.texto("es", "que_cambio_mensaje"))
        self.assertEqual(b.espera[UID]["que"], "cambio_compartir")
        self.assertEqual(b.compartir[UID]["texto"], "Ana Pérez ha compartido su simulador.")
        self.assertEqual(b.compartir[UID]["ficha"], FICHA)
        # El botón sirve una vez: el anuncio vuelve al circuito normal (Publicar, Cambiar…).
        b.boton_recurso(UID, "rcr:99")
        self.assertEqual(b.enviados[-1], textos.texto("es", "caducado_recurso"))

    def test_rehacer_caducado(self):
        b = self.b
        b.anunciados[(UID, 98)] = {**b.compartir.pop(UID), "momento": time.time() - 49 * 3600}
        b.boton_recurso(UID, "rcr:98")
        self.assertEqual(b.enviados[-1], textos.texto("es", "caducado_recurso"))
        self.assertNotIn(UID, b.compartir)

    def test_de_otra_persona_no(self):
        b = self.b
        b.anunciados[(UID + 1, 97)] = {**b.compartir[UID], "momento": time.time()}
        b.boton_recurso(UID, "rcr:97")
        self.assertEqual(b.enviados[-1], textos.texto("es", "caducado_recurso"))

    def test_quitado_tras_reiniciar_sin_boton(self):
        b = self.b
        n = "55"
        b.boton_recurso(UID, f"rcq:{n}:{b.firma(UID, n)}")
        self.assertEqual(b.enviados[-1], textos.texto("es", "quitado_grupo_sin_rehacer"))

    def test_textos_en_cinco_idiomas(self):
        for lengua in textos.LENGUAS:
            for clave in ("quitado_grupo", "quitado_grupo_sin_rehacer", "b_rehacer", "en_repositorio", "aviso_campus"):
                self.assertIn(clave, textos.TEXTOS[lengua], f"{clave} en {lengua}")


class SitioEnElCampus(unittest.TestCase):
    """El anuncio lleva el recurso en la calle del campus y en la lista y, si la web aún no lo sirve, un aviso que se borra
    cuando ya lo sirve (Juanjo, 11-12-2026)."""
    CLAVE = "20261211100000000"

    def setUp(self):
        self.servidos = set()
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.avisos = Path(carpeta.name) / "avisos-campus"
        for objeto, nombre, valor in ((campus, "clave_de", lambda url: self.CLAVE), (campus, "publicados", lambda: self.servidos),
                                      (bot, "AVISOS_CAMPUS", self.avisos)):
            parche = mock.patch.object(objeto, nombre, valor)
            parche.start()
            self.addCleanup(parche.stop)
        b = self.b = bot_sin_arrancar()
        b.token = "x"
        b.apuntar = lambda *a, **k: None
        b.compartir[UID] = {"ficha": FICHA, "usuario": "ana", "texto": "Ana Pérez ha compartido su simulador.",
                            "momento": time.time()}

    def envios(self):
        return [k for m, k in self.b.llamadas if m == "sendMessage" and k.get("chat_id") == bot.CATALOGO.id]

    def test_el_anuncio_lleva_el_campus(self):
        texto = self.b.texto_compartir(UID, self.b.compartir[UID])
        self.assertTrue(texto.endswith(f"\n\n🏫 En el campus: {campus.WEB_CALLE}#{self.CLAVE}\n📋 En el catálogo: {campus.WEB_LISTA}?solo={campus.base36(self.CLAVE)}"))
        self.assertEqual(int(campus.base36(self.CLAVE), 36), int(self.CLAVE))
        self.assertNotIn(FICHA["url"], texto)

    def test_sin_clave_las_paginas_generales(self):
        with mock.patch.object(campus, "clave_de", side_effect=OSError("sin red")):
            texto = self.b.texto_compartir(UID, self.b.compartir[UID])
        self.assertTrue(texto.endswith(f"🏫 En el campus: {campus.WEB_CALLE}\n📋 En el catálogo: {campus.WEB_LISTA}?vista=catalogo"))

    def test_ya_publicado_sin_aviso(self):
        self.servidos.add(self.CLAVE)
        self.b.boton_compartir(UID, "rcp")
        self.assertEqual(len(self.envios()), 1)
        self.assertFalse(self.avisos.exists() and any(self.avisos.iterdir()))

    def test_aviso_que_se_borra_cuando_esta(self):
        b = self.b
        b.boton_compartir(UID, "rcp")
        anuncio, aviso = self.envios()
        self.assertIn("#" + self.CLAVE, anuncio["text"])
        self.assertEqual(aviso["text"], textos.texto("es", "aviso_campus"))
        self.assertEqual(aviso["reply_parameters"], {"message_id": 99})
        self.assertTrue((self.avisos / "99.json").exists())
        b.avisos_campus_si_toca()  # todavía no está: el aviso sigue
        self.assertTrue((self.avisos / "99.json").exists())
        self.servidos.add(self.CLAVE)
        b.avisos_campus_mirado = 0
        b.avisos_campus_si_toca()
        self.assertIn(("deleteMessage", {"chat_id": bot.CATALOGO.id, "message_id": 99}), b.llamadas)
        self.assertFalse((self.avisos / "99.json").exists())

    def test_a_las_47_horas_se_borra(self):
        self.avisos.mkdir()
        (self.avisos / "70.json").write_text(json.dumps({"mensaje": 71, "clave": self.CLAVE, "momento": time.time() - 47.5 * 3600}))
        self.b.avisos_campus_si_toca()
        self.assertIn(("deleteMessage", {"chat_id": bot.CATALOGO.id, "message_id": 71}), self.b.llamadas)

    def test_quitar_el_anuncio_quita_el_aviso(self):
        self.avisos.mkdir()
        (self.avisos / "55.json").write_text(json.dumps({"mensaje": 56, "clave": self.CLAVE, "momento": time.time()}))
        n = "55"
        self.b.boton_recurso(UID, f"rcq:{n}:{self.b.firma(UID, n)}")
        self.assertIn(("deleteMessage", {"chat_id": bot.CATALOGO.id, "message_id": 56}), self.b.llamadas)
        self.assertFalse((self.avisos / "55.json").exists())


if __name__ == "__main__":
    unittest.main()
