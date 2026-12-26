# SPDX-License-Identifier: AGPL-3.0-or-later
"""El cuaderno de Vera: lo que no entiende y lo que va aprendiendo (ADR 0071).

Dos partes, las dos con tope. Las dudas, que investiga de una en una; y las fichas, una por cosa aprendida, con su fuente y
con lo segura que está. Antes de escribir solo lee el índice, que son los títulos; lo demás lo busca cuando le hace falta.
Aquí no hay IA: se guarda, se busca y se cumplen los topes.
"""
import json
import re
from datetime import date, timedelta
from pathlib import Path

import buscador

DUDAS, FICHAS, INDICE = 30, 250, 40        # dudas abiertas, fichas guardadas y títulos que lee siempre
CADUCA, INTENTOS = 60, 2                   # días que espera una duda y veces que se investiga antes de dejarla
REVISAR = {"comprobado": 120, "experiencia": 240, "suposicion": 45}   # días hasta volver a mirarla: las herramientas cambian
LARGO_DUDA, LARGO_TITULO, LARGO_FICHA = 300, 200, 1400                # caracteres; al pedirlas se dice menos, porque se suele pasar


def limpia(t, largo: int) -> str:
    """Una línea sin usuarios ni enlaces, porque sale de lo que se lee en el grupo y en internet. Vacía si no vale."""
    t = " ".join(str(t or "").split())
    return "" if len(t) > largo or re.search(r"@\w|https?:|www\.", t) else t


def raices(t: str) -> set[str]:
    return {buscador.raiz(p) for p in buscador.palabras_de(t) if p not in buscador.VACIAS and len(p) > 2}


def parecido(a: str, b: str) -> float:
    a, b = raices(a), raices(b)
    return len(a & b) / len(a | b) if a and b else 0.0


class Cuaderno:
    def __init__(self, ruta: Path, hoy=date.today):
        self.ruta, self.hoy = ruta, hoy
        try:
            self.d = json.loads(ruta.read_text())
        except FileNotFoundError:
            self.d = {}
        for k, v in (("n", 0), ("dudas", []), ("fichas", []), ("preguntar", []), ("traidas", [])):
            self.d.setdefault(k, v)

    def guardar(self) -> None:
        """Cumple los topes y guarda. Sobra antes lo que menos se ha usado y lo más viejo."""
        d, limite = self.d, (self.hoy() - timedelta(days=CADUCA)).isoformat()
        d["dudas"] = sorted((x for x in d["dudas"] if x["fecha"] >= limite), key=lambda x: (-x["interes"], x["fecha"]))[:DUDAS]
        d["preguntar"] = [x for x in d["preguntar"] if x["fecha"] >= limite][-10:]
        reciente = (self.hoy() - timedelta(days=30)).isoformat()
        d["fichas"] = sorted(d["fichas"], key=lambda x: (x["fecha"] >= reciente, x["usos"], x["fecha"]))[-FICHAS:]
        d["traidas"] = d["traidas"][-100:]
        self.ruta.parent.mkdir(exist_ok=True)
        tmp = self.ruta.with_suffix(".tmp")
        tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1))
        tmp.replace(self.ruta)

    def numero(self) -> int:
        self.d["n"] += 1
        return self.d["n"]

    # --- lo que no entiende
    def apuntar(self, duda: str, interes: int = 2) -> str:
        duda = limpia(duda, LARGO_DUDA)
        if not duda:
            raise ValueError(f"la duda va sin nombres de usuario ni enlaces y en {LARGO_DUDA} caracteres como mucho")
        for x in self.d["dudas"]:
            if parecido(x["duda"], duda) >= .6:            # le vuelve a salir: le interesa más
                x["interes"] = min(3, x["interes"] + 1)
                self.guardar()
                return "Ya la tenías apuntada."
        self.d["dudas"].append({"id": self.numero(), "fecha": self.hoy().isoformat(), "duda": duda, "interes": max(1, min(3, int(interes or 2))), "intentos": 0, "notas": []})
        self.guardar()
        return "Apuntada: la investigarás otro día."

    def traer(self, lista: list) -> None:
        """Las que deja la revisión del sábado, una sola vez cada una."""
        for x in lista:
            if x.get("id") not in self.d["traidas"] and limpia(x.get("duda"), LARGO_DUDA):
                self.d["traidas"].append(x["id"])
                self.apuntar(x["duda"], 3)

    def siguiente(self) -> dict | None:
        """La duda que toca hoy; si no hay, una ficha que haya que volver a comprobar."""
        if self.d["dudas"]:
            return min(self.d["dudas"], key=lambda x: (x["intentos"], -x["interes"], x["fecha"]))
        viejas = [x for x in self.d["fichas"] if x["revisar"] <= self.hoy().isoformat()]
        if not viejas:
            return None
        f = min(viejas, key=lambda x: (-x["usos"], x["revisar"]))
        return {"id": 0, "duda": f"Comprueba si esto sigue siendo así: {f['titulo']}", "notas": [f["texto"]], "ficha": f["id"], "interes": 1, "intentos": 0}

    def dudar(self, ficha: int) -> None:
        """No se ha podido volver a comprobar: deja de darse por segura y se mira más adelante."""
        for x in self.d["fichas"]:
            if x["id"] == ficha:
                x.update(seguridad="suposicion", revisar=(self.hoy() + timedelta(days=REVISAR["suposicion"])).isoformat())
        self.guardar()

    def cerrar(self, duda: dict, nota: str = "", resuelta: bool = False) -> None:
        for x in list(self.d["dudas"]):
            if x["id"] == duda["id"]:
                x["intentos"] += 1
                x["notas"] = (x["notas"] + [limpia(nota, 400)])[-INTENTOS:] if limpia(nota, 400) else x["notas"]
                if resuelta or x["intentos"] >= INTENTOS:
                    self.d["dudas"].remove(x)
        self.guardar()

    # --- lo que quiere preguntar
    def querer_preguntar(self, duda: str, para_que: str, sabe: str = "", fuentes=()) -> bool:
        duda, para_que = limpia(duda, 400), limpia(para_que, 400)
        if not duda or any(parecido(duda, x["duda"]) >= .6 for x in self.d["preguntar"]):
            return False
        self.d["preguntar"].append({"id": f"c{self.numero()}", "fecha": self.hoy().isoformat(), "duda": duda, "para_que": para_que or "Entenderlo mejor.", "pagina": "",
                                    "sabe": limpia(sabe, LARGO_FICHA), "fuentes": list(fuentes)[:3]})
        self.guardar()
        return True

    # --- lo que aprende
    def ficha(self, titulo: str, texto: str, seguridad: str, fuentes=(), sustituye=(), clave: str = "") -> int:
        """Guarda una ficha. Sustituye a las que se le digan, a la de la misma clave y a la que tenga casi el mismo título; lo que cuenta la gente
        no borra lo comprobado, ni al revés."""
        titulo, texto = limpia(titulo, LARGO_TITULO), limpia(texto, LARGO_FICHA)
        if not titulo or not texto or seguridad not in REVISAR:
            raise ValueError("la ficha necesita título, texto y seguridad, sin nombres de usuario ni enlaces en el texto")
        if seguridad == "comprobado" and not fuentes:
            seguridad = "suposicion"                       # sin una fuente que haya leído no está comprobado
        fuera = [x for x in self.d["fichas"] if x["id"] in sustituye or clave and x.get("clave") == clave or (x["seguridad"] == "experiencia") == (seguridad == "experiencia") and parecido(x["titulo"], titulo) >= .75]
        self.d["fichas"] = [x for x in self.d["fichas"] if x not in fuera]
        i, hoy = self.numero(), self.hoy()
        self.d["fichas"].append({"id": i, "fecha": hoy.isoformat(), "titulo": titulo, "texto": texto, "seguridad": seguridad, "fuentes": list(fuentes)[:3],
                                 "revisar": (hoy + timedelta(days=REVISAR[seguridad])).isoformat(), "usos": max([x["usos"] for x in fuera], default=0) + 1, **({"clave": clave} if clave else {})})
        self.guardar()
        return i

    def indice(self) -> str:
        """Lo único que lee siempre."""
        l = sorted(self.d["fichas"], key=lambda x: (x["usos"], x["fecha"]), reverse=True)[:INDICE]
        return "\n".join(f"- {x['titulo']}" for x in l)

    def buscar(self, consulta: str, n: int = 5) -> list[dict]:
        qs = raices(consulta)
        puntos = [(sum(3 * (q in a) + (q in b) for q in qs), x) for x in self.d["fichas"] for a, b in [(raices(x["titulo"]), raices(x["texto"]))]]
        sal = [x for p, x in sorted(puntos, key=lambda y: -y[0])[:n] if p > 0]
        for x in sal:
            x["usos"] += 1
        if sal:
            self.guardar()
        return [{k: x[k] for k in ("id", "titulo", "texto", "seguridad", "fuentes", "fecha")} for x in sal]
