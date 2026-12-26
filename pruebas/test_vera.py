# SPDX-License-Identifier: AGPL-3.0-or-later
"""Lo que frena a Vera (ADR 0070): sin red, sin Claude y sin Telegram."""
import os
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

os.environ["GRUPOS"] = "vce"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import vera  # noqa: E402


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

    def responder(self, texto, contexto="", sola=False):
        self.opus += 1
        return "Está en la guía."

    def del_indice(self, i):
        return None

    def llega(self, i, uid=1, texto="@VeraBot ¿cómo la publico?", responde=None, **de):
        m = {"message_id": i, "chat": {"id": vera.GRUPO.id, "type": "supergroup"}, "from": {"id": uid, **de}, "text": texto}
        if responde:
            m["reply_to_message"] = {"message_id": responde, "from": {"id": 7}, "text": "x"}
        self.mensaje(m)

    def al_grupo(self):
        return [k for m, k in self.dicho if m == "sendMessage" and k["chat_id"] == vera.GRUPO.id]


class Vera(unittest.TestCase):
    def setUp(self):
        vera.APROBAR = False

    def test_solo_contesta_si_le_hablan(self):
        v = Falsa(); v.llega(1, texto="¿Alguien sabe publicar?"); v.llega(2, is_bot=True); self.assertEqual(v.al_grupo(), [])
        v.llega(3); self.assertEqual(v.al_grupo()[0]["reply_parameters"], {"message_id": 3})

    def test_tres_por_conversacion(self):
        v = Falsa(); v.llega(1)
        for n in range(2, 7): v.llega(n, uid=n, responde=max(int(i) for i in v.cuentas.d["mias"]))
        self.assertEqual(len(v.al_grupo()), 3)

    def test_seis_por_persona_y_diez_por_dia(self):
        v = Falsa()
        for n in range(1, 10): v.llega(n)
        self.assertEqual(len(v.al_grupo()), 6); self.assertEqual(sum(k["chat_id"] == vera.JUANJO for _, k in v.dicho if "chat_id" in k), 1)
        for n in range(20, 40): v.llega(n, uid=n)
        self.assertEqual(len(v.al_grupo()), 10)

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

    def test_con_aprobacion_no_sale_sin_el_boton_de_juanjo(self):
        vera.APROBAR = True; v = Falsa(); v.llega(1); self.assertEqual(v.al_grupo(), [])
        q = {"id": "1", "from": {"id": 5}, "data": "si:" + next(iter(v.cuentas.d["propuestas"])), "message": {"message_id": 1, "text": "x"}}
        v.boton(q); self.assertEqual(v.al_grupo(), []); v.boton({**q, "from": {"id": vera.JUANJO}}); self.assertEqual(len(v.al_grupo()), 1)
        v.boton({**q, "from": {"id": vera.JUANJO}}); self.assertEqual(len(v.al_grupo()), 1)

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
