# SPDX-License-Identifier: AGPL-3.0-or-later
"""La lista de cuentas expulsadas de un grupo a mano o por las fotos de una cuenta robada (ADR 0033), que no pueden estar en los demás durante seis meses (ADR 0066).

datos/vetados.json, que comparten el Bot de IA Educativa y Karla: id de la cuenta -> {"fecha", "hasta" (segundos),
"origen" (grupos de los que se la expulsó), "por" (id de quien la expulsó, «fotos» o «boton»), "callada" (cuenta robada: en vez de
expulsarla, se la deja sin poder escribir), "revisado" (grupos en que ya se ha
hecho lo que toca), "libres" (grupos en que un administrador la ha readmitido), "deshecho" (hay que readmitirla)}.
Sin nombres. Lo caducado se borra solo.
"""
from __future__ import annotations

import fcntl
import json
import time
from contextlib import contextmanager
from pathlib import Path

ARCHIVO = "vetados.json"
VETO_S = 183 * 24 * 3600     # seis meses (Juanjo, 07-12-2026: «No quiero que la lista crezca indefinidamente»)
DESHECHO_S = 24 * 3600       # lo que espera en la lista una readmisión a que la vea el otro bot


class Vetos:
    def __init__(self, ruta: Path | None):
        self.ruta = ruta
        self.marca = None
        self.lista: dict[str, dict] = {}

    def leer(self) -> dict[str, dict]:
        """Las cuentas de la lista que no han caducado. Solo vuelve a leer el archivo si ha cambiado."""
        if not self.ruta:
            return {}  # un bot sin grupos
        try:
            e = self.ruta.stat()
            marca = (e.st_mtime_ns, e.st_ino, e.st_size)
            if marca != self.marca:
                self.lista, self.marca = json.loads(self.ruta.read_text(encoding="utf-8")), marca
        except FileNotFoundError:
            self.lista, self.marca = {}, None
        except (OSError, ValueError):
            pass  # sigue valiendo la última que se pudo leer
        ahora = time.time()
        if any(p["hasta"] <= ahora for p in self.lista.values()):
            with self.cambiar():
                pass  # al guardar se borra lo caducado
            return {k: p for k, p in self.lista.items() if p["hasta"] > ahora}
        return self.lista

    @contextmanager
    def cambiar(self):
        """La lista para cambiarla; al salir se guarda. Con cerrojo, porque la escriben dos bots."""
        with open(self.ruta.with_suffix(".cerrojo"), "a") as cerrojo:
            fcntl.flock(cerrojo, fcntl.LOCK_EX)
            try:
                lista = json.loads(self.ruta.read_text(encoding="utf-8"))
            except FileNotFoundError:
                lista = {}
            yield lista
            ahora = time.time()
            lista = {k: p for k, p in lista.items() if p["hasta"] > ahora}
            tmp = self.ruta.with_suffix(".tmp")
            tmp.write_text(json.dumps(lista, indent=1), encoding="utf-8")
            tmp.replace(self.ruta)
            self.lista, self.marca = lista, None
