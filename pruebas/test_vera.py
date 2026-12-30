# SPDX-License-Identifier: AGPL-3.0-or-later
"""Lo que frena a Vera (ADR 0070): sin red, sin Claude y sin Telegram."""
import os
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

os.environ["GRUPOS"] = "vce"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import numpy as np  # noqa: E402
import vera  # noqa: E402


class Temas:
    """Un modelo de significado de mentira: un eje para el sonido y otro para cada una de las demás cosas."""
    n, cae = 0, False

    def passage_embed(self, l):
        if self.cae: raise OSError("caído")
        self.n += len(l)
        return [np.array([1.0, 0, 0] if any(p in t.lower() for p in ("voz", "sonido", "alto")) else [0, 1.0, 0] if "tilde" in t.lower() else [0, 0, 1.0]) for t in l]

    def query_embed(self, l):
        n = self.n; r = self.passage_embed(l); self.n = n
        return r


class Falsa(vera.Vera):
    """Vera con un filtro y una respuesta fijos, y un Telegram que solo apunta."""
    def __init__(self, clase="duda"):
        self.dicho, self.n, self.opus = [], 100, 0
        super().__init__(None, vera.Cuentas(Path(tempfile.mkdtemp()) / "e.json"), self.apunta, "verabot", 7)
        self.clase = clase

    def apunta(self, metodo, **k):
        self.dicho.append((metodo, k))
        self.n += 1
        return {"message_id": self.n}

    def filtrar(self, texto, contexto):
        return {"clase": self.clase, "respuesta": "Yo estoy para lo de crear aplicaciones para clase."}

    def lo_ultimo(self, tema, antes, n=6):
        return super().lo_ultimo(tema, antes, n) if self._grupo else ""

    def responder(self, texto, contexto="", sola=False, nota=""):
        self.opus += 1
        return "Está en la guía."

    def del_indice(self, i):
        return None

    def elegir_grupo(self, c):
        return "vce"

    def llega(self, i, uid=1, texto="@VeraBot ¿cómo la publico?", responde=None, **de):
        m = {"message_id": i, "chat": {"id": vera.GRUPO.id, "type": "supergroup"}, "from": {"id": uid, **de}, "text": texto}
        if responde:
            m["reply_to_message"] = {"message_id": responde, "from": {"id": 7}, "text": "x"}
        self.mensaje(m)

    def al_grupo(self):
        return [k for m, k in self.dicho if m == "sendMessage" and k["chat_id"] == vera.GRUPO.id]


class Vera(unittest.TestCase):
    def test_solo_contesta_si_le_hablan(self):
        v = Falsa(); v.llega(1, texto="¿Alguien sabe publicar?"); v.llega(2, is_bot=True); self.assertEqual(v.al_grupo(), [])
        v.llega(3); self.assertEqual(v.al_grupo()[0]["reply_parameters"], {"message_id": 3})

    def test_una_conversacion_legitima_sigue(self):
        v = Falsa(); v.llega(1)
        for n in range(2, 13): v.llega(n, responde=max(int(i) for i in v.cuentas.d["mias"]))
        self.assertEqual(len(v.al_grupo()), 12)

    def test_con_el_gasto_justo_tres_por_conversacion(self):
        v = Falsa(); v.cuentas.d["usd_hoy"] = vera.JUSTO_DIA; v.llega(1)
        for n in range(2, 7): v.llega(n, responde=max(int(i) for i in v.cuentas.d["mias"]))
        self.assertEqual(len(v.al_grupo()), 3)

    def test_con_el_gasto_justo_seis_por_persona(self):
        v = Falsa(); v.cuentas.d["usd_mes"] = vera.JUSTO_MES
        for n in range(1, 10): v.llega(n)
        self.assertEqual(len(v.al_grupo()), vera.POR_PERSONA); v.llega(20, uid=2); self.assertEqual(len(v.al_grupo()), vera.POR_PERSONA + 1)

    def test_hablar_por_hablar_se_contesta_una_vez_y_sin_opus(self):
        for clase in ("charla", "encargo", "fuera"):
            v = Falsa(clase)
            for n in range(1, 6): v.llega(n)
            self.assertEqual((len(v.al_grupo()), v.opus), (1, 0), clase)
            v.clase = "duda"; v.llega(9); self.assertEqual(v.opus, 0); v.llega(10, uid=2); self.assertEqual(v.opus, 1)

    def test_gasto(self):
        v = Falsa(); v.cuentas.d["usd_hoy"] = vera.TOPE_DIA; v.llega(1); v.llega(2, uid=2); self.assertEqual((v.al_grupo(), v.opus), ([], 0)); self.assertEqual(len(v.dicho), 1)
        v.cuentas.d.update(usd_hoy=0, usd_mes=vera.A_SONNET); self.assertEqual(v.cuentas.modelo(), vera.SONNET)

    def test_por_privado_un_texto_fijo(self):
        v = Falsa()
        for n in range(4): v.mensaje({"message_id": n, "chat": {"id": 1, "type": "private"}, "from": {"id": 1}, "text": "hola"})
        self.assertEqual((len(v.dicho), v.opus), (1, 0))

    def test_nombrarla_basta_y_entra_sabiendo_de_que_se_habla(self):
        v = Falsa(); v._grupo = type("G", (), {"ms": {}, "al_dia": lambda s: None})(); visto = []
        v.filtrar = lambda t, c: visto.append(c) or {"clase": "duda", "respuesta": ""}
        v.llega(1, texto="No me va el sonido en la tableta"); v.llega(2, uid=2, texto="a ver qué dice Vera"); v.llega(3, uid=3, texto="¿verano o primavera?")
        self.assertEqual((len(v.al_grupo()), len(visto)), (1, 1)); self.assertIn("sonido en la tableta", visto[0])

    def test_saludos_y_nada(self):
        v = Falsa("saludo")
        for n in range(1, 7): v.llega(n, uid=n)
        self.assertEqual((len(v.al_grupo()), v.opus, v.cuentas.d["calladas"], sum(m == "setMessageReaction" for m, _ in v.dicho)), (3, 0, [], 3))
        v = Falsa("nada"); v.llega(1); self.assertEqual(v.dicho, [])

    def test_a_una_persona_se_le_dan_doce_horas(self):
        from datetime import timedelta
        ahora = datetime(2026, 12, 26, 20, tzinfo=vera.ZONA); real, vera.ahora = vera.ahora, lambda: ahora
        try:
            for horas, sale in ((6, []), (13, [5])):
                v = Falsa(); m = {"id": 5, "autor_id": 1, "fecha": (ahora - timedelta(hours=horas)).isoformat()[:16], "texto": "Ana, ¿con qué la hiciste, si se puede saber?", "responde_a": None}
                v._grupo = type("G", (), {"ms": {5: m}, "al_dia": lambda s: None})(); v.en_json = lambda *a: {"pendientes": [5], "a_persona": [5]}
                self.assertEqual(v.pendientes(), sale); self.assertEqual(v.pendientes(), sale); self.assertEqual(v.cuentas.d["tratadas"], [])
        finally: vera.ahora = real

    def test_algo_propio_una_vez_y_solo_si_no_ha_escrito(self):
        real = vera.ahora; hora = [9]; vera.ahora = lambda: real().replace(hour=hora[0], minute=0)
        try:
            v = Falsa(); v._grupo = type("G", (), {"ms": {}, "al_dia": lambda s: None})(); v.pensar = lambda *a: "Mirad esto."
            v.algo_propio(); self.assertEqual(v.dicho, [])
            hora[0] = 21; v.algo_propio(); v.algo_propio(); self.assertEqual(len(v.al_grupo()), 1); self.assertNotIn("reply_parameters", v.al_grupo()[0])
            v = Falsa(); v.llega(1); v.algo_propio(); self.assertEqual(len(v.al_grupo()), 1)
            v = Falsa(); v._grupo = type("G", (), {"ms": {}, "al_dia": lambda s: None})(); veces = []; v.pensar = lambda *a: veces.append(1)
            for _ in range(6): v.algo_propio()
            self.assertEqual((len(veces), v.al_grupo()), (vera.INTENTOS, []))
        finally: vera.ahora = real

    def test_pregunta_lo_que_no_sabe_y_recoge_lo_que_contestan(self):
        real, antes, dia = vera.ahora, vera.CURIOSIDADES, [4]; vera.ahora = lambda: datetime(2027, 1, dia[0], 20, tzinfo=vera.ZONA)
        try:
            v = Falsa(); v._grupo = type("G", (), {"ms": {}, "al_dia": lambda s: None})(); vera.CURIOSIDADES = v.cuentas.ruta.with_name("curiosidades.json")
            c = lambda i: {"id": i, "duda": f"duda {i}", "pagina": "publicar", "para_que": "x"}; vera.CURIOSIDADES.write_text(vera.json.dumps([c(1), c(2), c(3)]))
            v.pensar = lambda e, t, *a: ("" if "duda 1" in t else "¿Cómo lo hacéis?" if "<duda>" in t else "Mirad esto.")
            v.algo_propio(); self.assertEqual([k["text"] for k in v.al_grupo()], ["Mirad esto."])          # la 1 ya estaba contestada: publica otra cosa
            dia[0] = 5; v.algo_propio(); q = v.n; self.assertEqual(v.al_grupo()[-1]["text"], "¿Cómo lo hacéis?")
            self.assertFalse(v.puede_preguntar()); dia[0] = 6; self.assertTrue(v.puede_preguntar())          # una al día
            self.assertFalse(v.experiencias.exists()); v.recoger(); l = lambda: vera.json.loads(v.experiencias.read_text())
            self.assertEqual([(x["id"], x["personas"], x["preguntada"]) for x in l()], [(q, 0, "2027-01-05")])
            m = lambda i, uid, f="2027-01-05T21:00", r=None, tema=1: {"id": i, "autor_id": uid, "fecha": f, "texto": "Con Archivos", "responde_a": r, "tema": tema}
            v._grupo.ms = {x["id"]: x for x in (m(q, 7), m(q + 1, 1, r=q), m(q + 2, 1), m(q + 3, 2), m(q + 4, 3, tema=9), m(q + 5, 3, f="2027-01-08T21:00"), m(q + 6, 4, f="2027-01-08T21:00", r=q + 1), m(q + 7, 7))}
            self.assertEqual([x["id"] - q for x in v.contestado(q)], [1, 2, 3, 6]); veces = []
            v.sorprenderse = lambda *a: ""; v.en_json = lambda *a: veces.append(a[1]) or {"contestan": [q + 1, q + 2, q + 3, 999], "resumen": "Usan Archivos"}
            v.recoger(); self.assertEqual(veces, [])                                                        # una vez al día
            dia[0] = 7; v.recoger(); dia[0] = 8; v.recoger(); self.assertEqual(len(veces), 1)                # sin nada nuevo no se vuelve a preguntar
            self.assertEqual([(x["personas"], x["respuesta"]) for x in l()], [(2, "Usan Archivos")]); self.assertEqual(set(l()[0]), {"id", "fecha", "duda", "pagina", "respuesta", "personas", "preguntada", "motivo"})
            self.assertTrue(v.puede_preguntar()); self.assertIn("Usan Archivos", v.mis_datos()); f = v.cuaderno.d["fichas"]
            self.assertEqual([(x["seguridad"], x["texto"]) for x in f], [("experiencia", "Lo que contaron 2 personas del grupo: Usan Archivos")])      # y lo aprende
            n = len(v.al_grupo()); v.cuentas.d["hoy"] = 3; v.algo_propio(); self.assertEqual((len(v.al_grupo()), v.al_grupo()[-1]["text"]), (n + 1, "¿Cómo lo hacéis?"))      # pregunta aunque ya haya contestado
            for c in v.cuentas.d["curiosas"]: c["personas"] = 0
            dia[0] = 11; self.assertFalse(v.puede_preguntar()); dia[0] = 13; self.assertTrue(v.puede_preguntar())      # si nadie contesta, espera más
        finally: vera.ahora, vera.CURIOSIDADES = real, antes

    def test_investiga_lo_que_no_entiende_y_lo_guarda(self):
        real, antes, dia = vera.ahora, vera.PORQUES, [4]; vera.ahora = lambda: datetime(2027, 1, dia[0], 10, tzinfo=vera.ZONA)
        try:
            v = Falsa(); q = v.cuaderno; vera.PORQUES = v.cuentas.ruta.with_name("porques.json"); vera.PORQUES.write_text(vera.json.dumps([{"id": 1, "duda": "¿Por qué funciona mejor pedir un solo archivo?"}]))
            v.herramienta("apuntar_duda", {"duda": "¿Por qué se pierde lo hecho en una conversación larga?", "interes": 2}); v.herramienta("apuntar_duda", {"duda": "¿Qué pasa con Safari?", "interes": 1})
            with self.assertRaises(ValueError): v.herramienta("apuntar_duda", {"duda": "otra", "interes": 1})
            r = {"resuelta": True, "titulo": "Por qué un solo archivo", "texto": "No hay rutas que se rompan (https://a.example/x), según @media." + " Más." * 200, "seguridad": "comprobado", "fuentes": ["https://a.example/x", "https://inventada.example"], "preguntar": "", "nueva_duda": ""}
            pedidas = []
            def pensar(e, t, **k): pedidas.append(t); v.vistos = "https://a.example/x"; return "```json\n" + vera.json.dumps(r) + "\n```"
            v.pensar = pensar; v.investigar(); v.investigar(); self.assertEqual(len(pedidas), 1); self.assertIn("un solo archivo", pedidas[0])      # una al día, primero la más interesante
            self.assertIn("se rompan , según media.", q.d["fichas"][0]["texto"])
            self.assertEqual([(x["seguridad"], x["fuentes"]) for x in q.d["fichas"]], [("comprobado", ["https://a.example/x"])]); self.assertEqual(len(q.d["dudas"]), 2)
            dia[0] = 5; r.update(resuelta=False, titulo="", texto="", nota="No está en la ayuda", preguntar="¿Os pasa en conversaciones largas?", para_que="Avisar", fuentes=[]); v.investigar()
            self.assertEqual([x["duda"] for x in v.curiosidades()], ["¿Os pasa en conversaciones largas?"]); self.assertEqual(len(q.d["dudas"]), 1); self.assertEqual(v.dicho, [])
            r.update(preguntar="")
            for n in (6, 7): dia[0] = n; v.investigar()
            self.assertEqual(q.d["dudas"], []); self.assertIn("No está en la ayuda", pedidas[-1])      # dos intentos y la deja
            v.pensar = lambda *a, **k: "no sé"; vera.ahora = lambda: datetime(2027, 9, 1, 10, tzinfo=vera.ZONA); v.investigar(); self.assertEqual(q.d["fichas"][0]["seguridad"], "suposicion")      # no pudo volver a comprobarla
            self.assertIn("Por qué un solo archivo", v.ver_cuaderno())
        finally: vera.ahora, vera.PORQUES = real, antes

    def test_pregunta_por_varios_motivos(self):
        real, antes, dia = vera.ahora, vera.CURIOSIDADES, [4]; vera.ahora = lambda: datetime(2027, 1, dia[0], 20, tzinfo=vera.ZONA)
        try:
            v = Falsa(); q = v.cuaderno; v._grupo = type("G", (), {"ms": {}, "al_dia": lambda s: None})(); vera.CURIOSIDADES = v.cuentas.ruta.with_name("curiosidades-motivos.json"); pedidas, previstas = [], []
            q.querer_preguntar("¿Dónde se explica el límite de la memoria?", "Aclararlo", motivo="fuente"); q.querer_preguntar("¿Se rompe la aplicación en un chat corto?", "Ver si es falso", motivo="desmentir")
            q.querer_preguntar("¿Preferís enseñar la puntuación o los fallos?", "Elegir", motivo="criterio"); q.querer_preguntar("¿Probáis en el móvil?", "Verlo", motivo="inventado")
            self.assertEqual([x["motivo"] for x in q.d["preguntar"]], ["fuente", "desmentir", "criterio", "experiencia"]); self.assertEqual(v.curiosidades()[0]["motivo"], "desmentir")
            q.querer_preguntar("¿Alguien ha publicado sin cuenta de GitHub?", "Ver si es falso", motivo="desmentir")
            v.pensar = lambda e, t, *a: pedidas.append(t) or "¿Y a vosotros?"; v.en_json = lambda p, *a: previstas.append(p) or {"espero": "Que no"}
            v.algo_propio(); self.assertIn(vera.PREGUNTA_ASI["desmentir"], pedidas[-1]); self.assertEqual((len(previstas), v.cuentas.d["curiosas"][-1]["espero"]), (1, "Que no"))
            dia[0] = 5; self.assertEqual(v.curiosidades()[0]["motivo"], "fuente"); v.algo_propio(); m = v.n                       # dos seguidas para desmentirse, no
            self.assertIn(vera.PREGUNTA_ASI["fuente"], pedidas[-1]); self.assertEqual((len(previstas), v.cuentas.d["curiosas"][-1]["espero"]), (1, "")); self.assertEqual(v.curiosidades()[0]["motivo"], "desmentir")
            v._grupo.ms = {i: {"id": i, "autor_id": a, "fecha": "2027-01-05T21:00", "texto": "En la ayuda de Google", "responde_a": r, "tema": 1} for i, a, r in ((m, 7, None), (m + 1, 1, m))}
            v.sorprenderse = lambda *a: self.fail("una pista no contradice nada"); v.en_json = lambda *a: {"contestan": [m + 1], "resumen": "Está en la ayuda de Google"}
            dia[0] = 6; v.recoger(); self.assertEqual(q.d["fichas"], [])                                                     # una pista se investiga, no se da por sabida
            d = q.siguiente(); self.assertIn("límite de la memoria", d["duda"]); self.assertIn("la ayuda de Google", d["notas"][0]); q.pista(d["duda"], "Otra", f"p{m}"); self.assertEqual(len(q.d["dudas"]), 1)
            self.assertIn("poner a prueba lo que cree", v.ver_cuaderno())
        finally: vera.ahora, vera.CURIOSIDADES = real, antes

    def test_se_sorprende_si_no_pasa_lo_que_esperaba(self):
        real, antes, dia = vera.ahora, (vera.CURIOSIDADES, vera.PORQUES), [4]; vera.ahora = lambda: datetime(2027, 1, dia[0], 20, tzinfo=vera.ZONA)
        try:
            v = Falsa(); q = v.cuaderno; nada = v.cuentas.ruta.with_name("nada.json"); vera.CURIOSIDADES = vera.PORQUES = nada; v._grupo = type("G", (), {"ms": {}, "al_dia": lambda s: None})()
            a = q.ficha("¿Por qué se rompe la aplicación en un chat largo?", "Porque el chat es largo", "comprobado", ["https://a.example/x"]); q.apuntar("¿Qué pasa con Safari?", 3); q.querer_preguntar("¿Se rompe la aplicación tras muchos mensajes?", "Entenderlo")
            pedidas, orden = [], []; r = {"espero": "Dirán que tras muchos mensajes", "contestan": [], "resumen": "También en un chat nuevo", "encaje": "no", "fichas": [a, 999], "paso": "Les pasa en un chat nuevo (https://x.example)", "por_que": "¿Por qué se rompe en un chat nuevo?"}
            v.en_json = lambda s, t, *x: pedidas.append(t) or orden.append(s) or r
            v.tg = lambda m, **k: orden.append(m) or Falsa.apunta(v, m, **k); v.pensar = lambda *x, **k: "¿Cuándo se os rompe?"; v.algo_propio(); i = v.n
            self.assertEqual(orden, [vera.ESPERA, "sendMessage"]); self.assertNotIn("Dirán", v.al_grupo()[-1]["text"]); self.assertEqual(v.cuentas.d["curiosas"][-1]["espero"], r["espero"])      # lo apunta antes, y no lo cuenta
            m = lambda n, uid: {"id": n, "autor_id": uid, "fecha": "2027-01-04T21:00", "texto": "En uno nuevo", "responde_a": i if n > i else None, "tema": 1}
            f = lambda: next(x for x in q.d["fichas"] if x["id"] == a); v._grupo.ms = {i: m(i, 7), i + 1: m(i + 1, 1)}; r["contestan"] = [i + 1]; dia[0] = 5; v.recoger()
            self.assertEqual(f()["seguridad"], "comprobado"); self.assertIn("(en duda)", q.indice()); self.assertEqual(q.buscar("chat largo")[0]["en_duda"], ["Les pasa en un chat nuevo"])      # un caso no la tumba
            self.assertEqual((q.siguiente()["ficha"], len(q.d["dudas"])), (a, 2)); self.assertIn("No me lo esperaba", str(q.d["fichas"][-1])); self.assertIn("fallé 1", v.ver_cuaderno()); self.assertIn("chat nuevo", v.mis_datos())      # y pasa delante
            v._grupo.ms[i + 2] = m(i + 2, 2); r["contestan"] = [i + 1, i + 2]; dia[0] = 6; v.recoger()
            self.assertEqual((f()["seguridad"], len(q.d["dudas"]), len(q.d["sorpresas"])), ("suposicion", 2, 1)); self.assertNotIn("experiencia", pedidas[-1])      # dos personas, sí; y no se compara con lo que acaba de apuntar
            encargos = []; bien = {"resuelta": True, "titulo": "¿Por qué se rompe la aplicación?", "texto": "Por el chat largo y por reescribir el archivo", "seguridad": "suposicion", "sustituye": []}
            v.pensar = lambda e, t, **k: encargos.append(t) or vera.json.dumps(bien); v.vistos = ""; dia[0] = 7; vera.ahora = lambda: datetime(2027, 1, dia[0], 10, tzinfo=vera.ZONA); v.investigar()
            self.assertIn("No defiendas lo que creías", encargos[0]); self.assertIn("2 personas del grupo cuentan otra cosa", encargos[0]); self.assertNotIn(a, [x["id"] for x in q.d["fichas"]]); self.assertNotIn("(en duda)", q.indice()); self.assertEqual([x["duda"] for x in q.d["dudas"]], ["¿Qué pasa con Safari?"])
            r.update(encaje="sí", fichas=[]); self.assertEqual(v.sorprenderse({"duda": "x", "mensaje": 9, "espero": "y"}, "z", 5), ""); self.assertEqual(len(q.d["sorpresas"]), 1)
            v.en_json = lambda *x: 1 / 0; self.assertEqual((v.esperar({"duda": "x"}, "y"), v.sorprenderse({"duda": "x", "mensaje": 9}, "z", 5)), ("", ""))      # si falla, sigue sin ella
        finally: vera.ahora, (vera.CURIOSIDADES, vera.PORQUES) = real, antes

    def test_lo_que_le_cuentan_en_una_conversacion_tambien_la_sorprende(self):
        v = Falsa(); q = v.cuaderno; a = q.ficha("¿Por qué falla la voz?", "La pone el navegador", "comprobado", ["https://a.example/x"]); s = {"ficha": a, "paso": "Falla con un audio grabado"}
        with self.assertRaises(ValueError): v.herramienta("apuntar_sorpresa", {**s, "ficha": 99})
        with self.assertRaises(ValueError): v.herramienta("apuntar_sorpresa", {**s, "paso": "lo dice @pepe"})
        for i in (5, 6, 6): v.dudas_hoy, v.atiende = 0, i; v.vivos[i] = {"uid": 1, "texto": "x", "responde_a": 5 if i == 6 else None}; v.herramienta("apuntar_sorpresa", s)
        self.assertEqual((q.d["fichas"][0]["seguridad"], len(q.d["dudas"])), ("comprobado", 1))      # insistir en la misma conversación no suma
        v.dudas_hoy, v.atiende = 0, 8; v.herramienta("apuntar_sorpresa", s); self.assertEqual((q.d["fichas"][0]["seguridad"], len(q.d["dudas"])), ("suposicion", 1))
        v.pensar = lambda *x, **k: "no sé"; q.hoy = lambda: vera.ahora().date(); q.cerrar(q.siguiente()); self.assertEqual(q.siguiente()["ficha"], a); q.cerrar(q.siguiente()); self.assertEqual(q.d["dudas"], [])

    def test_la_curiosidad_tiene_presupuesto(self):
        real, dia = vera.ahora, [1]; vera.ahora = lambda: datetime(2027, 1, dia[0], 10, tzinfo=vera.ZONA)
        try:
            v = Falsa(); hechas = []
            for n in range(20): v.cuaderno.d["dudas"].append({"id": n, "fecha": "2027-01-01", "duda": f"d{n}", "interes": 1, "intentos": 0, "notas": []})
            def averigua(duda): hechas.append(dia[0]); v.cuentas.d["usd_mes"] += .5; return None
            v.averiguar = averigua
            for dia[0] in range(1, 32): v.cuentas.al_dia(); v.investigar()
            self.assertLessEqual(v.cuentas.d["usd_curiosidad"], vera.TOPE_CURIOSIDAD + .5); self.assertGreater(len(hechas), 10); self.assertGreater(hechas[-1], 27)      # llega a fin de mes
        finally: vera.ahora = real

    def test_el_cuaderno_no_crece_sin_limite(self):
        c = vera.cuaderno; hoy = [date(2027, 1, 1)]; q = c.Cuaderno(Path(tempfile.mkdtemp()) / "c.json", lambda: hoy[0]); nombre = lambda n: "".join(chr(97 + int(x)) * 3 for x in f"{n:03}")
        for n in range(300): hoy[0] += timedelta(days=n % 2); q.ficha(f"Sobre {nombre(n)}", f"Cosa {nombre(n)}", "suposicion"); q.apuntar(f"¿Por qué {nombre(n)}?")
        self.assertEqual((len(q.d["fichas"]), len(q.d["dudas"]), len(q.indice().splitlines())), (c.FICHAS, c.DUDAS, c.INDICE)); self.assertEqual(q.d["fichas"][-1]["texto"], f"Cosa {nombre(299)}")
        self.assertEqual(q.buscar(nombre(299))[0]["titulo"], f"Sobre {nombre(299)}"); self.assertEqual(q.buscar("zzz"), [])
        n = len(q.d["fichas"]); q.ficha(f"Sobre {nombre(299)}", "Otra cosa", "comprobado", ["https://a.example"]); self.assertEqual(len(q.d["fichas"]), n)      # la sustituye
        self.assertEqual(c.Cuaderno(q.ruta).d["fichas"][-1]["texto"], "Otra cosa")
        for mal in ("lo dice @pepe", "mira https://x.example", ""):
            with self.assertRaises(ValueError): q.ficha("Un título", mal, "suposicion")

    def test_lo_que_no_cabe_se_archiva_y_vuelve_si_hace_falta(self):
        c = vera.cuaderno; antes = c.FICHAS; c.FICHAS = 3; hoy = [date(2027, 1, 1)]
        try:
            q = c.Cuaderno(Path(tempfile.mkdtemp()) / "c.json", lambda: hoy[0]); nombres = ("tildes", "sonido", "guardado", "enlaces", "imprimir")
            for n in nombres: hoy[0] += timedelta(days=40); q.ficha(f"Sobre {n}", f"Cosa de {n}", "suposicion")
            self.assertEqual([x["titulo"] for x in q.archivo], ["Sobre tildes", "Sobre sonido"]); self.assertNotIn("tildes", q.indice())
            q = c.Cuaderno(q.ruta, lambda: hoy[0]); r = q.buscar("tildes"); self.assertEqual(r[0]["titulo"], "Sobre tildes"); self.assertTrue(r[0]["hay_que_volver_a_comprobarla"])
            for d in (q, c.Cuaderno(q.ruta)): self.assertIn("Sobre tildes", [x["titulo"] for x in d.d["fichas"]]); self.assertEqual(len(d.d["fichas"]), 3)
            self.assertEqual(sorted(x["titulo"].split()[1] for x in q.archivo + q.d["fichas"]), sorted(nombres))      # ni sobra ni falta ninguna
            q.ficha("Sobre tildes", "Era otra cosa", "suposicion"); self.assertEqual([x["texto"] for x in q.archivo if x["motivo"] == "sustituida"], ["Cosa de tildes"])
            self.assertEqual([x["texto"] for x in q.buscar("tildes")], ["Era otra cosa"])      # lo que ya no cree no vuelve
        finally: c.FICHAS = antes

    def test_busca_por_significado_y_sin_el_por_palabras(self):
        q = vera.cuaderno.Cuaderno(Path(tempfile.mkdtemp()) / "c.json", modelo=Temas()); q.ficha("¿Por qué falla la voz?", "La pone el navegador", "suposicion"); q.ficha("¿Por qué salen mal las tildes?", "La codificación", "suposicion")
        self.assertEqual([x["titulo"] for x in q.buscar("lectura en alto")], ["¿Por qué falla la voz?"]); self.assertEqual(q.buscar("tortilla"), []); self.assertTrue(q.ruta_vectores.exists())
        n = q.modelo.n; otro = vera.cuaderno.Cuaderno(q.ruta, modelo=q.modelo); otro.buscar("lectura en alto"); self.assertEqual(q.modelo.n, n)      # los vectores se guardan
        q.modelo.cae = True; self.assertEqual(q.buscar("lectura en alto"), []); self.assertEqual(len(q.buscar("tildes")), 1)

    def test_relaciona_lo_que_sabe(self):
        real, dia = vera.ahora, [4]; vera.ahora = lambda: datetime(2027, 1, dia[0], 10, tzinfo=vera.ZONA)
        try:
            v = Falsa(); q = v.cuaderno; q.modelo = Temas(); pedidas = []; r = {"hay": True, "titulo": "¿Por qué la voz depende del aparato?", "texto": "La pone el sistema, no la página", "caso": "Que suene igual en dos aparatos (https://x.example)"}
            v.en_json = lambda s, t, *x: pedidas.append(t) or r
            ids = [q.ficha(t, f"Texto {n}", "comprobado", ["https://a.example"]) for n, t in enumerate(("La voz en iPad", "Un audio sin sonido", "Leer en alto en Android"))]; q.ficha("Las tildes", "Codificación", "suposicion")
            r["de"] = [*ids, 999]; v.relacionar(); v.relacionar(); self.assertEqual(len(pedidas), 1); self.assertNotIn("tildes", pedidas[0])      # una vez por semana, y solo las que se parecen
            g = next(x for x in q.d["fichas"] if x.get("de")); self.assertEqual((g["de"], g["seguridad"], len(q.d["fichas"])), (ids, "suposicion", 5))
            self.assertEqual(q.indice().count("\n"), 1); self.assertIn("(general: reúne 3 fichas)", q.indice()); self.assertEqual([len(x["reune"]) for x in q.buscar("La voz depende del aparato") if "reune" in x], [3])      # siguen en el cuaderno, fuera del índice
            duda = q.siguiente(); self.assertEqual(duda["ficha"], g["id"]); self.assertIn("Sería falso si", duda["notas"][0]); self.assertIn("reúne 3", v.ver_cuaderno())
            n = q.ficha("La voz según el aparato", "Mejor explicada", "comprobado", ["https://a.example"], [g["id"], ids[0]]); f = {x["id"]: x for x in q.d["fichas"]}      # corregirla no se lleva las suyas
            self.assertEqual((f[n]["de"], {f[i]["en"] for i in ids}, q.siguiente()["ficha"]), (ids, {n}, n)); self.assertGreater(f[n]["revisar"], "2027-01-04")
            m = q.ficha("La voz en iPad", "Ha cambiado", "comprobado", ["https://a.example"]); f = {x["id"]: x for x in q.d["fichas"]}; self.assertEqual((f[n]["de"], f[m]["en"], f[n]["revisar"]), ([*ids[1:], m], n, "2027-01-04"))      # si cambia una, se vuelve a mirar
            for t in ("Oír un sonido", "Un sonido corto"): q.ficha(t, f"Nada {t}", "suposicion")
            r.update(hay=False); dia[0] = 11; v.relacionar(); self.assertEqual(len(pedidas), 2); dia[0] = 18; v.relacionar(); self.assertEqual(len(pedidas), 2)      # lo que ya miró sin éxito no lo repite
            q.ficha("Otro sonido", "Nuevo", "suposicion"); v.en_json = lambda *x: 1 / 0; v.relacionar(); self.assertEqual(sum(1 for x in q.d["fichas"] if x.get("de")), 1)
        finally: vera.ahora = real

    def test_cada_leccion_vale_donde_dice(self):
        antes, vera.LECCIONES = vera.LECCIONES, Path(tempfile.mkdtemp()) / "l.json"
        try:
            v = Falsa(); v._grupo = type("G", (), {"ms": {}, "al_dia": lambda s: None})(); guia = lambda: [x["texto"] for x in vera.json.loads(v.sugerencias.with_name("lecciones-guia.json").read_text())]
            vera.LECCIONES.write_text(vera.json.dumps([{"id": 1, "fecha": "2026-12-26", "texto": "Sé breve.", "dicho": "x"}]))                  # las de antes no lo decían: son del grupo
            def di(n, texto, donde, quita=()):
                v.en_json = lambda *a: {"tipo": "leccion", "leccion": texto, "donde": donde, "quita": list(quita), "respuesta": "Vale."}
                v.mensaje({"message_id": n, "chat": {"id": vera.JUANJO, "type": "private"}, "from": {"id": vera.JUANJO}, "text": texto})
            di(2, "Más ejemplos.", "guia"); self.assertIn("Apuntado para la guía (2)", v.dicho[-1][1]["text"]); self.assertEqual(guia(), ["Más ejemplos."])
            self.assertIn("Sé breve.", vera.persona()); self.assertNotIn("Más ejemplos.", vera.persona())
            di(3, "Sin siglas.", "ambos"); self.assertEqual(guia(), ["Más ejemplos.", "Sin siglas."]); self.assertIn("Sin siglas.", vera.persona())
            di(4, "Más ejemplos.", "grupo", [2]); self.assertEqual(guia(), ["Sin siglas."]); self.assertIn("Más ejemplos.", vera.persona())              # la cambia de sitio
            l = [{"id": n, "fecha": "2027-01-01", "texto": "palabra " * 300, "donde": d} for n, d in ((1, "grupo"), (2, "guia"))]
            v.en_json = lambda *a: {"lecciones": [{"texto": "corta", "de": [1, 2]}]}; self.assertEqual(v.aligerar(l), l)                               # no junta las de sitios distintos
        finally: vera.LECCIONES = antes

    def test_la_libreta_se_aligera_sin_perder_ninguna(self):
        antes = vera.LECCIONES; vera.LECCIONES = Path(tempfile.mkdtemp()) / "l.json"
        try:
            v = Falsa(); l = [{"id": n, "fecha": "2027-01-01", "texto": "palabra " * 200, "dicho": f"d{n}"} for n in (1, 2, 3)]; self.assertEqual(v.aligerar(l[:2]), l[:2])
            v.en_json = lambda *a: {"lecciones": [{"texto": "corta", "de": [1, 2]}]}; self.assertEqual(v.aligerar(l), l); self.assertEqual(v.dicho, [])      # perdía la 3
            v.en_json = lambda *a: {"lecciones": [{"texto": "corta", "de": [1, 3]}, {"texto": "otra", "de": [2]}]}
            self.assertEqual([(x["id"], x["texto"]) for x in v.aligerar(l)], [(3, "corta"), (2, "otra")]); self.assertEqual(len(v.dicho), 1)
            self.assertEqual(len(vera.json.loads(vera.LECCIONES.with_name("l-archivo.json").read_text())[0]["lecciones"]), 3)
        finally: vera.LECCIONES = antes

    def test_quien_le_contesta_no_acaba_en_silencio(self):
        v = Falsa(); v.filtrar = lambda *a: {"clase": "experiencia", "reaccion": "", "respuesta": ""}
        for n in (1, 2, 3): v.llega(n, texto="con Archivos", responde=50)
        self.assertEqual((v.cuentas.d["calladas"], v.al_grupo(), sum(m == "setMessageReaction" for m, _ in v.dicho)), ([], [], 3))

    def test_a_quien_le_explica_algo_le_contesta_con_palabras_y_una_vez(self):
        largo, reloj, t = "Eso se hacía antes, cuando la IA perdía el hilo de la conversación y había que darle todo de golpe", vera.time.time, [1000.0]
        vera.time.time = lambda: t[0]
        try:
            v = Falsa("experiencia"); v.hilo = lambda *a: "Alguien: a mí no"; pedido = []; v.cuentas.d["curiosas"] = [{"id": "c1", "mensaje": 50, "espero": "que nadie lo note"}]
            def responde(texto, contexto="", sola=False, nota=""): pedido.append((texto, contexto, nota)); return "Pues eso me lo aclara."
            v.responder = responde; v.llega(1, texto=largo, responde=50); t[0] += 60; v.llega(2, texto=largo + " B", responde=50); t[0] += 60; v.llega(3, texto="Y otra cosa"); v.llega(4, uid=2, texto="Otro tema")
            v.contestar_a_quien_explica(); self.assertEqual((v.al_grupo(), sum(m == "setMessageReaction" for m, _ in v.dicho)), ([], 2))      # aún puede estar escribiendo
            self.assertEqual(vera.Cuentas(v.cuentas.ruta).d["esperan"]["50:1"]["ids"], [1, 2, 3])                                              # un reinicio no lo pierde
            t[0] += vera.CALMA; v.contestar_a_quien_explica(); v.contestar_a_quien_explica()
            self.assertEqual([k["reply_parameters"]["message_id"] for k in v.al_grupo()], [3]); self.assertEqual(len(pedido), 1)
            self.assertIn("Y otra cosa", pedido[0][0]); self.assertNotIn("Otro tema", pedido[0][0]); self.assertIn("a mí no", pedido[0][1]); self.assertIn("que nadie lo note", pedido[0][2])
            v.llega(5, texto=largo, responde=50); v.clase = "duda"; v.llega(6, responde=50); self.assertIn(largo, pedido[-1][1]); self.assertEqual(v.cuentas.d["esperan"], {})      # si pregunta, una sola respuesta
            v.clase = "experiencia"; v.responder = lambda *a, **k: None; v.llega(7, texto=largo, responde=50); n = len(v.al_grupo())
            for _ in range(vera.INTENTOS): t[0] += vera.CALMA_MAX; v.contestar_a_quien_explica()
            self.assertEqual((v.cuentas.d["esperan"], len(v.al_grupo())), ({}, n))                                                              # no lo intenta sin fin
        finally: vera.time.time = reloj

    def test_mira_si_sobra_lo_que_va_a_decir(self):
        v = Falsa(); visto = []; v.hilo = lambda *a, **k: ""; falta = [False]
        def juzgar(hilo, lleva, dicho, texto): visto.append(lleva); return {"aporta": "poco", "falta": falta[0], "resuelta": False, "duda": "¿Estorba lo descartado?"}
        v.juzgar = juzgar; v.conversacion = lambda i: ("50", "Vera: x"); di = lambda i, t: v.llega(i, texto=t, responde=50)
        di(1, "no me sale"); self.assertEqual((len(v.al_grupo()), visto), (1, []))                          # la primera sale siempre
        di(2, "ya, pero así va bien"); self.assertEqual((len(v.al_grupo()), visto), (1, [1])); self.assertEqual(v.dicho[-1][0], "setMessageReaction")
        self.assertEqual([x["duda"] for x in v.cuaderno.d["dudas"]], ["¿Estorba lo descartado?"])            # la duda, a su cuaderno
        di(3, "¿y cómo lo hago?"); self.assertEqual((len(v.al_grupo()), visto), (2, [1]))                    # si le preguntan, contesta
        falta[0] = True; di(4, "sigue sin salirme"); self.assertEqual((len(v.al_grupo()), visto), (3, [1, 2]))  # no hay un número
        v.clase = "experiencia"; falta[0] = False; v.llega(5, texto="palabra " * 20, responde=50); v.cuentas.d["esperan"]["50:1"]["ultimo"] = 0
        v.contestar_a_quien_explica(); self.assertEqual((len(v.al_grupo()), v.cuentas.d["esperan"]), (3, {}))
        def cae(*a): raise OSError("caído")
        v.juzgar = cae; v.clase = "duda"; di(6, "bueno"); self.assertEqual(len(v.al_grupo()), 3)

    def test_agradece_una_vez_que_le_aclaren_lo_que_pregunto(self):
        v = Falsa(); v.hilo = lambda *a, **k: ""; v.conversacion = lambda i: ("50", "Vera: x"); frases = ["Gracias, ¿y tú?", "Aclarado, gracias, no sabía lo del mismo chat.", "Otra vez gracias."]
        v.juzgar = lambda *a: {"aporta": "poco", "falta": False, "resuelta": True, "duda": ""}; v.cerrar = lambda *a: frases.pop(0)
        for i in range(1, 5): v.llega(i, texto="en el mismo chat", responde=50)
        self.assertEqual([k["text"] for k in v.al_grupo()][1:], ["Aclarado, gracias, no sabía lo del mismo chat."])          # con otra pregunta no vale, y no lo repite
        self.assertEqual((frases, sum(m == "setMessageReaction" for m, _ in v.dicho)), (["Otra vez gracias."], 2))

    def test_una_conversacion_larga_sigue_siendo_la_misma(self):
        v = Falsa(); v.vivos = {n: {"uid": 1, "texto": f"m{n}", "responde_a": n - 1 if n > 1 else None, "tema": 1} for n in range(1, 31)}
        raiz, dicho = v.conversacion(30); self.assertEqual((raiz, dicho.count("\n")), ("1", 9)); self.assertIn("m30", dicho)

    def test_una_sugerencia_se_apunta_sin_nombre_y_solo_si_ella_quiere(self):
        v = Falsa("sugerencia"); notas = []; v.llega(1); self.assertFalse(v.sugerencias.exists()); self.assertEqual(len(v.al_grupo()), 1)
        s = {"sugerencia": "Añadir un ejemplo de música", "pagina": "ideas.html", "motivo": "No hay ninguno"}
        def responde(texto, contexto="", sola=False, nota=""): notas.append(nota); v.herramienta("apuntar_sugerencia", s); return "Me lo apunto."
        v.responder = responde; v.llega(2, uid=99); v.llega(2, uid=99); l = vera.json.loads(v.sugerencias.read_text())
        self.assertEqual([x["id"] for x in l], [2]); self.assertEqual(set(l[0]), {"id", "fecha", "sugerencia", "pagina", "motivo"}); self.assertIn(vera.SUGERENCIA, notas[0])
        with self.assertRaises(ValueError): v.herramienta("apuntar_sugerencia", s)          # nadie propone nada ahora
        v.atiende = 3
        with self.assertRaises(ValueError): v.herramienta("apuntar_sugerencia", {**s, "motivo": "lo pide @pepe"})

    def test_lo_que_nota_al_contestar_una_duda_se_apunta_aparte(self):
        v = Falsa("duda"); notas = []; s = {"dificultad": "No sabe dónde queda el archivo", "que_pasa": "no se entiende", "pagina": "ideas"}
        def responde(texto, contexto="", sola=False, nota=""): notas.append(nota); v.herramienta("apuntar_dificultad", s); return "Está en Descargas."
        v.responder = responde; v.llega(2, uid=99); l = vera.json.loads(v.dificultades.read_text())
        self.assertEqual([(x["id"], x["que_pasa"]) for x in l], [(2, "no se entiende")]); self.assertNotIn("99", str(l)); self.assertFalse(v.sugerencias.exists())
        self.assertIn(vera.DUDA, notas[0]); self.assertEqual(len(v.al_grupo()), 1); self.assertIn("No sabe dónde queda", v.mis_datos())
        with self.assertRaises(ValueError): v.herramienta("apuntar_dificultad", s)          # no contesta a nadie ahora
        v.atiende = 3
        for mal in ({"dificultad": "a @pepe no le va"}, {"que_pasa": "otra"}, {"dificultad": ""}):
            with self.assertRaises(ValueError): v.herramienta("apuntar_dificultad", {**s, **mal})

    def test_cuenta_una_vez_que_una_sugerencia_ya_esta(self):
        real, antes, vera.ahora = vera.ahora, vera.PUBLICADAS, lambda: datetime(2026, 12, 26, 12, tzinfo=vera.ZONA)
        try:
            v = Falsa(); vera.PUBLICADAS = v.cuentas.ruta.with_name("publicadas.json"); v.ya_esta(); hace = int(vera.time.time())
            s = {"titulo": "música", "pagina": "ideas.html", "ahora_dice": "Hay un ejemplo"}
            vera.PUBLICADAS.write_text(vera.json.dumps([{**s, "id": 5, "cuando": hace - 3600}, {**s, "id": 6, "cuando": hace}, {**s, "id": 8, "cuando": hace - 3600}]))
            v.del_indice = lambda i: {"uid": 1, "texto": "Pon música"} if i != 8 else None; v.pensar = lambda *a: "Ya está."
            v.ya_esta(); v.ya_esta(); self.assertEqual([k["reply_parameters"]["message_id"] for k in v.al_grupo()], [5])
        finally: vera.ahora, vera.PUBLICADAS = real, antes

    def test_emoticonos(self):
        pone = lambda v: [(k["message_id"], k["reaction"][0]["emoji"]) for m, k in v.dicho if m == "setMessageReaction"]
        v = Falsa(); v.filtrar = lambda *a: {"clase": "charla", "reaccion": "😁", "respuesta": ""}
        for n in (1, 2, 3): v.llega(n)
        self.assertEqual((pone(v), v.al_grupo(), v.cuentas.d["calladas"]), ([(1, "😁"), (2, "😁"), (3, "😁")], [], []))      # una broma amable no cuenta como insistir
        real, vera.ahora = vera.ahora, lambda: datetime(2026, 12, 26, 12, tzinfo=vera.ZONA)
        try:
            v = Falsa(); m = lambda i, **k: {"id": i, "fecha": "2026-12-26T11:00", "autor_id": 1, "usuario": "ana", "responde_a": None, "texto": "Mirad mi app", **k}
            v._grupo = type("G", (), {"ms": {x["id"]: x for x in (m(1), m(2, usuario="OtroBot"), m(3, autor_id=7), m(4, texto="Vera, mira"), m(5, fecha="2026-12-24T11:00"), m(6))}, "al_dia": lambda s: None})()
            vistos = []; v.elegir_emoticonos = lambda ms, nuevos: vistos.append(set(nuevos)) or {1: "👏"}
            v.emoticonos(); v.emoticonos(); v.mirado = 0; v.emoticonos(); self.assertEqual((vistos, pone(v)), ([{1, 6}], [(1, "👏")]))
        finally: vera.ahora = real

    def test_libreta_de_lecciones(self):
        antes, vera.LECCIONES = vera.LECCIONES, Path(tempfile.mkdtemp()) / "l.json"
        try:
            v = Falsa(); v._grupo = type("G", (), {"ms": {}, "al_dia": lambda s: None})(); pide = []
            di = lambda n, t, uid=vera.JUANJO, **k: v.mensaje({"message_id": n, "chat": {"id": uid, "type": "private"}, "from": {"id": uid}, "text": t, **k})
            def sale(tipo, leccion="", quita=()): v.en_json = lambda s, t, *a: pide.append(t) or {"tipo": tipo, "leccion": leccion, "quita": list(quita), "respuesta": "Vale."}
            sale("leccion", "Escribe más corto."); di(1, "sé más corta", uid=5); self.assertEqual((vera.lecciones(), pide), ([], []))          # otra persona no la cambia
            self.assertEqual(vera.corregido(), "")
            di(2, "sé más corta"); self.assertIn("Escribe más corto.", vera.persona()); self.assertIn("Apuntado para el grupo (1)", v.dicho[-1][1]["text"])
            di(3, "¿Buena respuesta?", forward_origin={"type": "user"}); self.assertEqual(len(pide), 1); sale("leccion", "Una frase.", [1]); di(4, "esto en una frase")
            self.assertIn("¿Buena respuesta?", pide[-1]); self.assertEqual([(x["id"], x["texto"]) for x in vera.lecciones()], [(2, "Una frase.")])
            sale("pregunta"); v.pensar = lambda e, t, privado=False: "Soy Vera." if privado else None; di(5, "¿quién eres?"); self.assertEqual(v.dicho[-1][1]["text"], "Soy Vera."); self.assertIn("Vera: Soy Vera.", v.cuentas.d["privado"])
            di(10, "¿quién eres?", uid=6); self.assertIn("Por privado no contesto", v.dicho[-1][1]["text"]); self.assertIn("pongas «Vera»", v.dicho[-1][1]["text"]); sale("quitar", "", [9]); di(6, "quita la 9"); self.assertEqual(len(vera.lecciones()), 1)
            sale("quitar", "", [2]); di(7, "quita la 2"); self.assertEqual(vera.lecciones(), []); sale("leccion", "Otra."); di(8, "otra"); self.assertEqual(vera.lecciones()[0]["id"], 3)
            sale("guia", "Añadir música"); di(9, "en la guía falta música"); self.assertEqual([x["id"] for x in vera.json.loads(v.sugerencias.read_text())], [-9])
            self.assertEqual(v.al_grupo(), [])
        finally: vera.LECCIONES = antes

    def test_publica_en_el_grupo_solo_si_se_lo_manda_juanjo(self):
        v = Falsa(); v._grupo = type("G", (), {"ms": {}, "al_dia": lambda s: None})(); v.vivos[50] = {"uid": 7, "texto": "¿Cómo lo hacéis?", "responde_a": None, "tema": 1}
        v.cuentas.d["curiosas"] = [{"id": "c1", "mensaje": 50, "fecha": v.cuentas.d["dia"]}]; pon = lambda t="Rescato esta.", c=50: v.herramienta("publicar_en_grupo", {"texto": t, "cita": c})
        self.assertFalse([h for h in vera.DE_JUANJO if h in vera.HERRAMIENTAS])
        with self.assertRaises(ValueError): pon()                                      # sin una orden suya, no
        v.en_json = lambda *a: {"tipo": "pregunta", "leccion": "", "donde": "grupo", "quita": [], "respuesta": ""}; fallos = []
        def piensa(e, t, privado=False):
            for x in (("Mira https://malo.example",), ("Hola", 999), (), ()):          # un enlace sin leer, una cita que no existe, bien y otra vez
                try: pon(*x)
                except ValueError as f: fallos.append(str(f))
        v.pensar = piensa
        v.mensaje({"message_id": 1, "chat": {"id": vera.JUANJO, "type": "private"}, "from": {"id": vera.JUANJO}, "text": "hazlo tú ahora"})
        self.assertEqual(([(k["text"], k["reply_parameters"]) for k in v.al_grupo()], len(fallos)), ([("Rescato esta.", {"message_id": 50})], 3))
        self.assertIn("Publicado: ", v.dicho[-1][1]["text"]); self.assertTrue(v.cuentas.d["curiosas"][0]["insistida"]); self.assertFalse(v.orden)
        with self.assertRaises(ValueError): pon()

    def test_encarga_cambios_de_la_guia_por_orden_de_juanjo(self):
        antes, vera.ENCARGOS = vera.ENCARGOS, Path(tempfile.mkdtemp()) / "e.json"
        try:
            v = Falsa(); v._grupo = type("G", (), {"ms": {}, "al_dia": lambda s: None})(); borrador = "Sin datos. https://www.aepd.es/x.pdf " * 100
            pon = lambda **k: v.herramienta("encargar_cambio", {"cambio": "Datos del alumnado", "borrador": borrador, "pagina": "publicar", "ahora": True, "sustituye": 0, **k})
            hay = lambda: [(x["id"], x.get("ahora"), len(x.get("borrador", ""))) for x in vera.json.loads(v.sugerencias.read_text())]
            with self.assertRaises(ValueError): pon()                                  # sin una orden suya, no
            v.en_json = lambda *a: {"tipo": "guia", "leccion": "Datos", "donde": "grupo", "quita": [], "respuesta": "El sábado."}
            di = lambda n, t: v.mensaje({"message_id": n, "chat": {"id": vera.JUANJO, "type": "private"}, "from": {"id": vera.JUANJO}, "text": t})
            di(47, "haz un apartado de datos"); self.assertEqual(hay(), [(-47, None, 0)])
            v.en_json = lambda s, t, *a: textos.append(t) or {"tipo": "pregunta", "leccion": "", "donde": "grupo", "quita": [], "respuesta": ""}; textos, fallos = [], []
            def piensa(e, t, privado=False):
                for k in ({"sustituye": -1}, {"cambio": " "}, {"borrador": "a" * 8001}, {"sustituye": -47}):
                    try: pon(**k)
                    except ValueError as f: fallos.append(str(f))
                return borrador
            v.pensar = piensa; di(48, "no, ahora")
            self.assertEqual((hay(), len(fallos)), ([(-48, True, len(borrador.strip()))], 3))      # el borrador, entero, y en lugar del primero
            self.assertIn("número -48", v.mis_datos()); self.assertIn("en marcha", v.mis_datos()); vera.ENCARGOS.write_text('{"-48": "hecho: datos"}'); self.assertIn("hecho: datos", v.mis_datos())
            v.pensar = lambda *a, **k: "Vale."; di(49, "publícalo"); self.assertIn(borrador.strip(), textos[-1])      # se acuerda de todo lo que él está aprobando
            di(50, "gracias"); self.assertNotIn(borrador.strip(), textos[-1] if len(textos) > 2 else ""); self.assertEqual(v.al_grupo(), [])
        finally: vera.ENCARGOS = antes

    def test_todo_lo_de_la_guia_pasa_por_ella(self):
        d = Path(tempfile.mkdtemp()); antes = vera.AVISOS, vera.CAMBIOS; vera.AVISOS, vera.CAMBIOS = d / "avisos", d / "cambios.json"
        try:
            v = Falsa(); v._grupo = type("G", (), {"ms": {}, "al_dia": lambda s: None})(); v.dar_avisos(); self.assertEqual(v.dicho, [])      # sin buzón, nada
            vera.AVISOS.mkdir(); pon = lambda n: (vera.AVISOS / f"{n}.json").write_text(vera.json.dumps({"tipo": "hecho", "texto": f"Aviso {n}" + "x" * 2000}))
            v.cuentas.d["privado"] = ["Juanjo: a", "Vera: el borrador"]; pon(1); pon(2); v.dar_avisos(); v.dar_avisos()
            self.assertEqual([(m, k["chat_id"], k["text"][:7]) for m, k in v.dicho], [("sendMessage", vera.JUANJO, f"Aviso {n}") for n in (1, 2)])      # una sola vez
            p = v.cuentas.d["privado"]; self.assertEqual((len(p), p[-1]), (4, "Vera: el borrador")); self.assertIn("Aviso 1", p[1])
            tg, v.tg = v.tg, lambda *a, **k: None; pon(3); v.dar_avisos(); v.tg = tg; v.dar_avisos(); self.assertEqual(v.dicho[-1][1]["text"][:7], "Aviso 3")      # si Telegram falla, se reintenta
            vera.CAMBIOS.write_text('[{"numero": 25, "titulo": "Fotos", "deshecho": true}, {"numero": 26, "titulo": "Datos", "deshecho": false}]'); self.assertIn("26, Datos", v.mis_datos())
            with self.assertRaises(ValueError): v.herramienta("deshacer_cambio", {"numero": 26, "motivo": ""})                                           # sin una orden suya, no
            v.manda, v.pide = True, 70
            with self.assertRaises(ValueError): v.herramienta("deshacer_cambio", {"numero": 25, "motivo": ""})
            for _ in (1, 2): v.herramienta("deshacer_cambio", {"numero": 26, "motivo": "complica"})
            v.herramienta("quitar_leccion_agentes", {"numero": 2, "motivo": ""})
            self.assertEqual([(x["id"], x["que"], x["numero"], x["motivo"]) for x in vera.json.loads(v.sugerencias.with_name("ordenes.json").read_text())], [("70-deshacer-26", "deshacer", 26, "complica"), ("70-leccion-2", "leccion", 2, "")])
        finally: vera.AVISOS, vera.CAMBIOS = antes

    def test_corrige_y_borra_solo_lo_suyo_y_por_orden(self):
        v = Falsa(); hoy = vera.ahora(); f = lambda h: f"{hoy - timedelta(hours=h):%FT%H:%M}"
        v._grupo = type("G", (), {"ms": {}, "al_dia": lambda s: None})()
        v.vivos = {i: {"uid": u, "texto": f"t{i}", "responde_a": None, "tema": 1, "fecha": f(h)} for i, u, h in ((50, 7, 1), (51, 7, 60), (52, 1, 1), (53, 7, 1))}
        v.cuentas.d.update(suyos=["t50", "t53"], curiosas=[{"id": "c1", "mensaje": 53, "fecha": "2026-01-01", "personas": 0}])
        hace = lambda n, **x: v.herramienta(n, x)
        for n, x in (("corregir_mensaje", {"mensaje": 50, "texto": "a"}), ("borrar_mensaje", {"mensaje": 50})):
            with self.assertRaises(ValueError): hace(n, **x)                           # sin orden, no
        v.orden = v.manda = True
        for i in (51, 52, 99):                                                          # viejo, ajeno y desconocido
            with self.assertRaises(ValueError): hace("borrar_mensaje", mensaje=i)
        with self.assertRaises(ValueError): hace("corregir_mensaje", mensaje=52, texto="a")
        with self.assertRaises(ValueError): hace("corregir_mensaje", mensaje=50, texto="https://malo.example")
        self.assertEqual(v.dicho, [])
        hace("corregir_mensaje", mensaje=51, texto="mejor"); hace("corregir_mensaje", mensaje=50, texto="nuevo")
        self.assertEqual(([m for m, _ in v.dicho], v.cuentas.d["suyos"], v.vivos[50]["texto"]), (["editMessageText"] * 2, ["nuevo", "t53"], "nuevo"))
        hace("borrar_mensaje", mensaje=53); c = v.cuentas.d["curiosas"][0]; self.assertEqual((c["mensaje"], v.cuentas.d["suyos"]), (0, ["nuevo"]))
        hace("publicar_en_grupo", texto="¿Otra vez?", cita=0); self.assertEqual((c["mensaje"], c["fecha"]), (v.n, v.cuentas.d["dia"]))      # rehecha, sigue siendo su pregunta
        v.tg = lambda *a, **k: None
        with self.assertRaises(ValueError): hace("borrar_mensaje", mensaje=50)
        self.assertIn(50, v.vivos)
        w = vera.Vera(None, vera.Cuentas(v.cuentas.ruta), None, "verabot", 7)          # tras reiniciarse, los sigue conociendo
        self.assertEqual((w.vivos[50]["texto"], w.vivos[c["mensaje"]]["texto"], 53 in w.vivos), ("nuevo", "¿Otra vez?", False))

    def test_cambia_su_perfil_solo_por_orden(self):
        v = Falsa(); hay, puestos = {("ShortDescription", ""): "Soy Vera."}, []
        def tg(metodo, language_code, **k):
            que = metodo[5:]
            if metodo.startswith("get"): return {"short_description" if que == "ShortDescription" else "description": hay.get((que, language_code), "")}
            puestos.append(metodo); hay[que, language_code] = next(iter(k.values())); return True
        v.tg = tg; pon = lambda t, cual="perfil", idioma="": v.herramienta("cambiar_perfil", {"cual": cual, "texto": t, "idioma": idioma})
        for f in (lambda: pon("a"), lambda: v.herramienta("ver_perfil", {"idioma": ""})):
            with self.assertRaises(ValueError): f()                                     # sin orden, no
        v.manda = True
        for x in (("a" * 121,), ("a" * 513, "inicio"), ("Mira https://malo.example",), ("Escribe a @alguien",), ("a", "perfil", "español")):
            with self.assertRaises(ValueError): pon(*x)
        self.assertEqual(puestos, [])
        self.assertEqual(pon("Estoy en @vceduca"), {"antes": "Soy Vera.", "ahora": "Estoy en @vceduca"}); pon("a" * 512, "inicio"); pon("Sóc la Vera.", idioma="ca")
        self.assertEqual(v.herramienta("ver_perfil", {"idioma": ""}), {"perfil": "Estoy en @vceduca", "inicio": "a" * 512}); self.assertEqual(hay["ShortDescription", "ca"], "Sóc la Vera.")
        pon("", idioma="ca"); self.assertEqual(hay["ShortDescription", "ca"], "")
        v.tg = lambda m, **k: {} if m.startswith("get") else None
        with self.assertRaises(ValueError): pon("b")
        self.assertNotIn("cambiar_perfil", [h.get("name") for h in vera.HERRAMIENTAS])   # en los grupos ni la tiene

    def test_insiste_una_vez_en_lo_que_nadie_contesta(self):
        real, dia = vera.ahora, [6]; vera.ahora = lambda: datetime(2027, 1, dia[0], 20, tzinfo=vera.ZONA)
        try:
            def nueva(**k):
                v = Falsa(); q = {"id": 50, "autor_id": 7, "fecha": "2027-01-05T15:00", "texto": "¿Cómo lo hacéis?", "responde_a": None, "tema": 1}
                v._grupo = type("G", (), {"ms": {50: q}, "al_dia": lambda s: None})(); v.pensar = lambda *a: "Rescato esta."
                v.cuentas.d["curiosas"] = [{"id": "c1", "duda": "x", "para_que": "y", "mensaje": 50, "fecha": "2027-01-05", "personas": 0} | k]
                return v
            v = nueva(); v.insistir(); self.assertEqual(v.al_grupo(), [])               # al día siguiente es pronto
            dia[0] = 7; v.insistir(); v.insistir(); self.assertEqual([k["reply_parameters"] for k in v.al_grupo()], [{"message_id": 50}]); self.assertTrue(v.cuentas.d["propio"])
            dia[0] = 8; v.insistir(); self.assertEqual(len(v.al_grupo()), 1)             # una vez por pregunta
            m = lambda i, uid, f, r=None: {"id": i, "autor_id": uid, "fecha": f, "texto": "Con voz", "responde_a": r, "tema": 1}
            v._grupo.ms.update({x["id"]: x for x in (m(60, 1, "2027-01-07T19:00"), m(61, 7, "2027-01-07T20:00", 50), m(62, 1, "2027-01-08T10:00"), m(63, 2, "2027-01-08T11:00", 61))})
            self.assertEqual([x["id"] for x in v.contestado(50)], [62, 63])             # y recoge lo que le digan después
            v = nueva(personas=1); v.insistir(); self.assertEqual(v.al_grupo(), [])
            v = nueva(); v._grupo.ms[51] = m(51, 1, "2027-01-08T19:00", 50); v.insistir(); self.assertEqual(v.al_grupo(), [])
            v = nueva(); v.pensar = lambda *a: ""; v.insistir(); self.assertEqual((v.al_grupo(), v.cuentas.d["curiosas"][0]["insistida"], v.cuentas.d["propio"]), ([], "2027-01-08", False))
            v = nueva(); dia[0] = 12; v.insistir(); self.assertEqual(v.al_grupo(), [])   # ya es vieja
        finally: vera.ahora = real

    def test_cada_grupo_lleva_lo_suyo(self):
        v = Falsa(); d = v.cuentas.d; edu, ia = vera.GRUPOS["edumedia"], vera.GRUPOS["chatgpt"]
        di = lambda g, i, t="@VeraBot ¿y esto?", r=None: v.mensaje({"message_id": i, "chat": {"id": g.id, "type": "supergroup"}, "from": {"id": 1}, "text": t} | ({"reply_to_message": {"message_id": r, "from": {"id": 7}, "text": "x"}} if r else {}))
        en = lambda g: [k for m, k in v.dicho if m == "sendMessage" and k["chat_id"] == g.id]
        v.llega(5); di(edu, 5); di(ia, 5); di(edu, 6, "nada que ver"); v.mensaje({"message_id": 1, "chat": {"id": -5, "type": "supergroup"}, "from": {"id": 1}, "text": "Vera"})
        self.assertEqual([len(en(g)) for g in (vera.GRUPO, edu, ia)], [1, 1, 1]); self.assertEqual((v.g, d["en"], len(d["mias"])), (vera.GRUPO, "vce", 1))      # el mismo número en tres grupos, sin mezclarse
        self.assertEqual((len(d["otros"]["edumedia"]["mias"]), d["hoy"], d["fuera"]), (1, 3, 2)); self.assertTrue(v.ha_escrito())
        with v.en("edumedia"): self.assertEqual((sorted(v.vivos)[:2], v.enlace(v.clave(5)), v.de_clave(v.clave(5))), ([5, 6], f"{edu.enlace}/5", ("edumedia", 5))); self.assertIn("EduMedia-IAG", v.aqui()); self.assertNotIn("Todavía no", v.aqui()); v.cuentas.d["publicados"] = {}; self.assertIn("Todavía no has escrito", v.aqui())
        self.assertEqual((v.aqui(), v.clave(5), v.clave(-5)), ("", 5, -5))
        d["en"], v.cuentas.d["otros"]["vce"] = "edumedia", {k: d.pop(k) for k in vera.DE_CADA_GRUPO}; d.update(d["otros"].pop("edumedia")); v.cuentas.guardar()      # se paró a medias en otro grupo
        w = vera.Cuentas(v.cuentas.ruta); self.assertEqual((w.d["en"], len(w.d["mias"]), sorted(w.d["otros"])), ("vce", 1, ["chatgpt", "edumedia"]))
        with self.assertRaises(ZeroDivisionError):
            with vera.Vera(None, w).en("chatgpt"): 1 / 0
        self.assertEqual(w.d["en"], "vce")

    def test_quien_insiste_en_otro_grupo_no_pierde_las_respuestas_en_el_suyo(self):
        v = Falsa("fuera"); di = lambda i: v.mensaje({"message_id": i, "chat": {"id": vera.GRUPOS["chatgpt"].id, "type": "supergroup"}, "from": {"id": 1}, "text": "Vera, ¿quién ganará la liga?"})
        for i in (1, 2, 3): di(i)
        self.assertEqual((sum(k.get("chat_id") == vera.GRUPOS["chatgpt"].id for m, k in v.dicho if m == "sendMessage"), v.opus), (1, 0))
        v.clase = "duda"; v.llega(4); self.assertEqual(len(v.al_grupo()), 1)
        v.cuentas.d["dia"] = "2020-01-01"; v.cuentas.al_dia(); self.assertEqual(v.cuentas.d["otros"]["chatgpt"]["calladas"], [])

    def test_pregunta_en_el_grupo_que_encaja(self):
        real, antes, dia = vera.ahora, vera.CURIOSIDADES, [5]; vera.ahora = lambda: datetime(2027, 1, dia[0], 20, tzinfo=vera.ZONA); edu = vera.GRUPOS["edumedia"]
        try:
            v = Falsa(); G = lambda: type("G", (), {"ms": {}, "al_dia": lambda s: None})(); v._grupo, g = G(), G(); v.aparte["edumedia"] = (g, {}, {}); vera.CURIOSIDADES = v.cuentas.ruta.with_name("c.json")
            vera.CURIOSIDADES.write_text(vera.json.dumps([{"id": 1, "duda": "¿voz?", "pagina": "x", "para_que": "x"}])); v.elegir_grupo = lambda c: "edumedia"; v.esperar = lambda *a: ""
            v.pensar = lambda e, t, *a: "¿Qué voz usáis?" if "<duda>" in t else "Os insisto." if "<pregunta>" in t else "Mirad esto."
            v.algo_propio(); q = v.n; self.assertEqual((v.dicho[-1][1]["chat_id"], v.al_grupo()), (edu.id, [])); c = v.cuentas.d["curiosas"][-1]; self.assertEqual((c["grupo"], c["mensaje"]), ("edumedia", q))
            v.algo_propio(); self.assertEqual([k["text"] for k in v.al_grupo()], ["Mirad esto."])          # en su grupo también escribe ese día
            v.algo_propio(); self.assertEqual(len(v.al_grupo()), 1)
            m = lambda i, uid, r=None: {"id": i, "autor_id": uid, "fecha": "2027-01-05T21:00", "texto": "Con ElevenLabs", "responde_a": r, "tema": 1}
            g.ms = {q: m(q, 7)}; dia[0] = 7; v.insistir(); self.assertEqual((v.dicho[-1][1]["chat_id"], v.dicho[-1][1]["reply_parameters"]), (edu.id, {"message_id": q})); self.assertFalse(v.puede_preguntar())
            g.ms[q + 50] = m(q + 50, 1, q); v.sorprenderse = lambda *a: ""; v.en_json = lambda *a: {"contestan": [q + 50], "resumen": "ElevenLabs"}; dia[0] = 8; v.recoger()
            x = vera.json.loads(v.experiencias.read_text())[0]; self.assertEqual((x["personas"], v.enlace(x["id"])), (1, f"{edu.enlace}/{q}")); self.assertIn(f"{edu.enlace}/{q}", v.mis_datos()); self.assertEqual(v.cuaderno.d["fichas"][-1]["fuentes"], [f"{edu.enlace}/{q}"])
            v.orden = v.manda = True; v.herramienta("publicar_en_grupo", {"grupo": "edumedia", "texto": "Hola", "cita": 0}); self.assertEqual(v.dicho[-1][1]["chat_id"], edu.id); self.assertIn(edu.enlace, v.publicado); self.assertIs(v.g, vera.GRUPO)
        finally: vera.ahora, vera.CURIOSIDADES = real, antes

    def test_lo_que_no_puede_salir(self):
        for mal in ("", "a" * 1300, "```js\nx```", "Mira https://malo.example/x", "Pregunta a @alguien_mas"): self.assertTrue(vera.comprobar(mal, "https://bueno.example/a"), mal[:30])
        self.assertEqual(vera.comprobar("Está en https://bueno.example/a. O en @IAEducativa_bot", "https://bueno.example/a"), "")

    def test_al_encargo_le_da_la_guia(self):
        v = Falsa("encargo"); v.llega(1); self.assertTrue(v.al_grupo()[0]["text"].endswith(vera.WEB))

    def test_ninguna_pregunta_sin_respuesta(self):
        class G: ms = {}
        for salida, dicho in (("Mira esto.", vera.GRUPO.id), ("", None), (None, vera.JUANJO)):
            v = Falsa(); v._grupo = G(); G.al_dia = lambda s: None
            v.pendientes = lambda v=v: [i for i in (1, 2) if i not in v.cuentas.d["tratadas"]]
            v.del_indice = lambda i: {"uid": 1, "texto": "¿?", "responde_a": None}; v.responder = lambda *a, salida=salida, **k: salida
            real, vera.ahora = vera.ahora, lambda: real().replace(hour=12)
            try:
                for _ in range(5): v.por_su_cuenta()
            finally: vera.ahora = real
            self.assertEqual([k["chat_id"] for m, k in v.dicho], [dicho] * 2 if dicho else [], salida); self.assertEqual(v.cuentas.d["hoy"], 0)

    def test_la_noche_no_cuenta(self):
        d = lambda *a: datetime(2026, 12, *a, tzinfo=vera.ZONA)
        self.assertEqual(vera.horas_de_dia(d(26, 20), d(27, 11)), 5); self.assertEqual(vera.horas_de_dia(d(26, 23), d(27, 7)), 0); self.assertEqual(vera.horas_de_dia(d(26, 9), d(26, 14)), 5)

    def test_no_ve_quien_lo_dijo(self):
        self.assertEqual(vera.Vera.sin_nombre({"autor": "Ana", "texto": "x", "responde_a": {"autor": "Pau", "id": 1}}), {"texto": "x", "responde_a": {"id": 1}})


if __name__ == "__main__":
    unittest.main()
