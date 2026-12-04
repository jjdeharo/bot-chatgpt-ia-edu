# SPDX-License-Identifier: AGPL-3.0-or-later
"""La revisión semanal del spam que se cuela (nas/spam.py, ADR 0064), con un registro de administradores falso.

    python -m unittest pruebas/test_spam.py
"""
import importlib.util
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent


def cargar(datos: Path, registro: Path):
    os.environ["REGISTRO_ADMIN"] = str(registro)
    spec = importlib.util.spec_from_file_location("spam", AQUI.parent / "nas" / "spam.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.DATOS, m.ESTADO, m.EN_CURSO = datos, datos / "spam.json", datos / "spam-en-curso.json"
    return m


def fila(**d):
    return json.dumps(d, ensure_ascii=False) + "\n"


JUANJO = "Juanjo de Haro (@jjdeharo)"
BOT = "Bot de IA Educativa (@IAEducativa_bot)"


class Spam(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        base = Path(self.dir.name)
        self.datos, self.registro = base / "datos", base / "registro"
        (self.datos / "vce").mkdir(parents=True)
        self.registro.mkdir()
        # Cristóbal llevaba escritos seis mensajes: lo que se le quite es moderación
        (self.datos / "vce" / "mensajes.jsonl").write_text("".join(
            fila(autor_id=50, fecha=f"2026-11-0{d}T10:00+01:00") for d in range(1, 7)))
        (self.registro / "vceduca.jsonl").write_text(
            fila(fecha_utc="2026-12-03T13:40:00+00:00", admin_id=1, admin=JUANJO, accion="DeleteMessage",
                 autor_id=90, autor="Kenneth Miller (@kennethmill)", autor_es_bot=False,
                 mensaje_fecha_utc="2026-12-03T13:30:00+00:00", texto="💰 GPT x0.03\n💰 Claude x0.05", adjunto=None)
            + fila(fecha_utc="2026-12-03T13:40:01+00:00", admin_id=1, admin=JUANJO, accion="ParticipantToggleBan",
                   afectado_id=90)
            + fila(fecha_utc="2026-12-03T14:00:00+00:00", admin_id=1, admin=JUANJO, accion="DeleteMessage",
                   autor_id=91, autor="David Diaz", autor_es_bot=False, mensaje_fecha_utc="2026-12-03T13:59:00+00:00",
                   texto="Te dejo mi código de invitación de Muse", adjunto=None)
            + fila(fecha_utc="2026-12-03T15:00:00+00:00", admin_id=1, admin=JUANJO, accion="DeleteMessage",
                   autor_id=50, autor="Cristóbal", autor_es_bot=False, mensaje_fecha_utc="2026-12-03T14:59:00+00:00",
                   texto="Desaparecerá html con la IA", adjunto=None)
            + fila(fecha_utc="2026-12-03T16:00:00+00:00", admin_id=2, admin=BOT, accion="DeleteMessage",
                   autor_id=92, autor="Tubai", autor_es_bot=False, mensaje_fecha_utc="2026-12-03T15:59:00+00:00",
                   texto="大家好", adjunto=None))
        self.s = cargar(self.datos, self.registro)

    def tearDown(self):
        os.environ.pop("REGISTRO_ADMIN", None)
        self.dir.cleanup()

    def salida(self, f, *args):
        b = io.StringIO()
        with redirect_stdout(b):
            f(*args)
        return b.getvalue()

    def test_solo_lo_quitado_a_mano_a_cuentas_nuevas(self):
        """Ni lo que quitó el bot (Tubai) ni la moderación de quien ya escribía (Cristóbal)."""
        self.assertEqual(self.s.cuantas()[0], 2)
        texto = self.salida(self.s.ver_nuevas)
        self.assertIn("Kenneth Miller", texto)
        self.assertIn("El antispam de hoy ya la quitaría: vende créditos", texto)
        self.assertIn("David Diaz", texto)
        self.assertIn("El antispam de hoy NO la quitaría", texto)
        self.assertNotIn("Cristóbal", texto)
        self.assertNotIn("Tubai", texto)

    def test_hecha_no_vuelve_a_salir(self):
        self.salida(self.s.ver_nuevas)
        self.salida(self.s.marcar_hecha)
        self.assertEqual(self.s.cuantas()[0], 0)

    def apuntar(self, regla, dias):
        with open(self.datos / "antispam-reglas.jsonl", "a") as f:
            fecha = (datetime.now().astimezone() - timedelta(days=dias)).isoformat(timespec="seconds")
            f.write(fila(fecha=fecha, grupo="vce", regla=regla))

    def test_reglas_sin_actuar(self):
        """Con registro de más de 90 días, se propone retirar las que no han actuado en ese tiempo."""
        self.apuntar("rafaga", 120)
        self.apuntar("tanteo", 10)
        retirar = self.s.retirables({})
        self.assertIn("rafaga", retirar)
        self.assertIn("credito", retirar)       # nunca ha actuado
        self.assertNotIn("tanteo", retirar)

    def test_sin_registro_bastante_largo_no_se_retira_nada(self):
        self.apuntar("tanteo", 30)
        self.assertEqual(self.s.retirables({}), [])

    def test_mantener(self):
        self.apuntar("tanteo", 120)
        self.salida(self.s.mantener, "rafaga")
        self.assertNotIn("rafaga", self.s.retirables(self.s.leer(self.s.ESTADO, {})))
        self.assertIn("credito", self.s.retirables(self.s.leer(self.s.ESTADO, {})))


if __name__ == "__main__":
    unittest.main()
