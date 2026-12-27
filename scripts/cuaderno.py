# SPDX-License-Identifier: AGPL-3.0-or-later
"""El cuaderno de Vera: lo que no entiende y lo que va aprendiendo (ADR 0071).

Dos partes, las dos con tope. Las dudas, que investiga de una en una; y las fichas, una por cosa aprendida, con su fuente y
con lo segura que está. Si algo no sale como esperaba, la ficha queda en duda y se investiga lo primero (ADR 0072). Antes de
escribir solo lee el índice, que son los títulos; lo demás lo busca cuando le hace falta, por palabras y por significado.
Ninguna ficha se borra (ADR 0073): lo que no cabe pasa a un archivo donde también busca, y vuelve si lo usa. Las fichas que tratan de lo
mismo se juntan en una general, que ocupa una línea del índice en vez de varias.
Aquí no hay IA que escriba: se guarda, se busca y se cumplen los topes.
"""
import hashlib
import json
import re
from datetime import date, timedelta
from pathlib import Path

import buscador
import numpy as np

DUDAS, FICHAS, INDICE = 30, 250, 40        # dudas abiertas, fichas guardadas y títulos que lee siempre
CADUCA, INTENTOS = 60, 2                   # días que espera una duda y veces que se investiga antes de dejarla
REVISAR = {"comprobado": 120, "experiencia": 240, "suposicion": 45}   # días hasta volver a mirarla: las herramientas cambian
SORPRESAS, BASTAN = 40, 2                  # las que recuerda, y personas que hacen falta para que una ficha deje de estar comprobada
CERCA, FAMILIA = .28, .47                  # significado: desde cuánto se parece una ficha a lo que se busca, y las de un grupo entre sí (medido, ADR 0073)
JUNTAS = 3, 6                              # cuántas fichas hacen falta para sacar una general, y cuántas se miran de una vez
MOTIVOS = {"desmentir": "poner a prueba lo que cree", "experiencia": "saber qué les ha pasado", "criterio": "conocer su criterio", "necesidad": "saber qué necesitan",
           "fuente": "salir de un atasco"}      # por qué pregunta al grupo (ADR 0074)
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


def cuantas(n: int) -> str:
    return "una persona del grupo cuenta" if n == 1 else f"{n} personas del grupo cuentan"


class Cuaderno:
    def __init__(self, ruta: Path, hoy=date.today, modelo=None):
        """«modelo», el de significado; sin él, busca solo por palabras y no junta fichas."""
        self.ruta, self.hoy, self.modelo = ruta, hoy, modelo
        self.ruta_archivo, self.ruta_vectores = (ruta.with_name(ruta.stem + x) for x in ("-archivo.json", "-vectores.npz"))
        try:
            self.d = json.loads(ruta.read_text())
        except FileNotFoundError:
            self.d = {}
        for k, v in (("n", 0), ("dudas", []), ("fichas", []), ("preguntar", []), ("traidas", []), ("sorpresas", []), ("vistas", [])):
            self.d.setdefault(k, v)
        self.archivo = json.loads(self.ruta_archivo.read_text()) if self.ruta_archivo.exists() else []
        self.vectores = None                               # se leen la primera vez que hacen falta

    @staticmethod
    def escribir(ruta: Path, x) -> None:
        ruta.parent.mkdir(exist_ok=True)
        tmp = ruta.with_suffix(".tmp")
        tmp.write_text(json.dumps(x, ensure_ascii=False, indent=1))
        tmp.replace(ruta)

    def archivar(self, l: list[dict], motivo: str) -> None:
        """«sitio»: no cabía, y se sigue buscando en ella. «sustituida»: se guarda, pero ya no es lo que cree."""
        if l:
            self.archivo += [{**x, "motivo": motivo, "archivada": self.hoy().isoformat()} for x in l]
            self.escribir(self.ruta_archivo, self.archivo)

    def guardar(self) -> None:
        """Cumple los topes y guarda. Sobra antes lo que menos se ha usado y lo más viejo."""
        d, limite = self.d, (self.hoy() - timedelta(days=CADUCA)).isoformat()
        d["dudas"] = sorted((x for x in d["dudas"] if x["fecha"] >= limite), key=lambda x: (not x.get("sorpresa"), -x["interes"], x["fecha"]))[:DUDAS]
        d["preguntar"] = [x for x in d["preguntar"] if x["fecha"] >= limite][-10:]
        reciente = (self.hoy() - timedelta(days=30)).isoformat()
        l = sorted(d["fichas"], key=lambda x: (max(x["fecha"], x.get("abierta", "")) >= reciente, x["usos"], x["fecha"]))
        self.archivar(l[:-FICHAS], "sitio")                # antes de quitarlas: si se corta a medias, sobra una copia y no falta ninguna
        d["fichas"] = l[-FICHAS:]
        d["traidas"], d["sorpresas"] = d["traidas"][-100:], d["sorpresas"][-SORPRESAS:]
        d["vistas"] = d["vistas"][-60:]
        self.escribir(self.ruta, d)
        vivas = {x["id"] for x in d["fichas"]}
        if any(x["id"] in vivas for x in self.archivo):    # las que han vuelto
            self.archivo = [x for x in self.archivo if x["id"] not in vivas]
            self.escribir(self.ruta_archivo, self.archivo)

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
        """La duda que toca hoy, primero lo que no ha salido como esperaba; si no hay, una ficha que haya que volver a comprobar."""
        if self.d["dudas"]:
            return min(self.d["dudas"], key=lambda x: (not x.get("sorpresa"), x["intentos"], -x["interes"], x["fecha"]))
        viejas = [x for x in self.d["fichas"] if x["revisar"] <= self.hoy().isoformat()]
        if not viejas:
            return None
        f = min(viejas, key=lambda x: (-x["usos"], x["revisar"]))
        return {"id": 0, "duda": f"Comprueba si esto sigue siendo así: {f['titulo']}", "notas": [f["texto"]], "ficha": f["id"], "interes": 1, "intentos": INTENTOS - 1}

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

    # --- lo que no ha salido como esperaba
    def sorpresa(self, paso: str, personas: int, clave: str, esperaba: str = "", fichas=(), duda: str = "") -> None:
        """Lo que ha pasado no es lo que creía. Las fichas que lo decían quedan en duda, y averiguar por qué pasa delante de lo demás.
        Un caso no tumba lo comprobado: hacen falta varias personas. «clave» es la conversación: si crece, no cuenta dos veces."""
        paso, esperaba, duda, clave = limpia(paso, LARGO_DUDA), limpia(esperaba, LARGO_DUDA), limpia(duda, LARGO_DUDA), str(clave)
        tocadas = [x for x in self.d["fichas"] if x["id"] in fichas]
        if not paso or not (tocadas or duda):
            raise ValueError(f"di qué ha pasado, sin nombres de usuario ni enlaces y en {LARGO_DUDA} caracteres como mucho, y con qué ficha de tu cuaderno choca")
        for x in tocadas:
            c = x.setdefault("choques", {})
            c[clave] = {"paso": paso, "personas": max(personas, c.get(clave, {}).get("personas", 0))}
            if x["seguridad"] == "comprobado" and sum(y["personas"] for y in c.values()) >= BASTAN:
                x["seguridad"] = "suposicion"
        self.d["sorpresas"] = [x for x in self.d["sorpresas"] if x["clave"] != clave] + [
            {"clave": clave, "fecha": self.hoy().isoformat(), "esperaba": esperaba or tocadas[0]["titulo"], "paso": paso, "personas": personas}]
        self.remirar([x["id"] for x in tocadas])
        if tocadas:
            f = tocadas[0]
            nota = f"creías esto: {f['titulo']} {f['texto']} Pero " + "; ".join(f"{cuantas(y['personas'])} otra cosa: {y['paso']}" for y in f["choques"].values())
            duda = f"Revisa lo que creías sobre esto: {f['titulo']}"
        else:
            nota = f"esperabas esto: {esperaba} Pero {cuantas(personas)} otra cosa: {paso}"
        x = next((x for x in self.d["dudas"] if tocadas and x.get("ficha") == f["id"] or x.get("clave") == clave or parecido(x["duda"], duda) >= .6), None)
        if not x:
            x = {"id": self.numero(), "fecha": self.hoy().isoformat(), "duda": duda, "intentos": 0, "notas": []}
            self.d["dudas"].append(x)
        x["notas"] = [nota, *x["notas"][1 if x.get("sorpresa") else 0:]]
        x.update(interes=3, sorpresa=True, clave=clave, **({"ficha": f["id"]} if tocadas else {}))
        self.guardar()

    # --- lo que quiere preguntar
    def querer_preguntar(self, duda: str, para_que: str, sabe: str = "", fuentes=(), motivo: str = "") -> bool:
        duda, para_que = limpia(duda, 400), limpia(para_que, 400)
        if not duda or any(parecido(duda, x["duda"]) >= .6 for x in self.d["preguntar"]):
            return False
        self.d["preguntar"].append({"id": f"c{self.numero()}", "fecha": self.hoy().isoformat(), "duda": duda, "para_que": para_que or "Entenderlo mejor.", "pagina": "",
                                    "sabe": limpia(sabe, LARGO_FICHA), "fuentes": list(fuentes)[:3], "motivo": motivo if motivo in MOTIVOS else "experiencia"})
        self.guardar()
        return True

    def pista(self, duda: str, cuentan: str, clave: str) -> None:
        """Le han dicho dónde mirar lo que no encontraba: no es algo que ya sepa, sino por dónde volver a investigarlo."""
        x = next((x for x in self.d["dudas"] if x.get("clave") == str(clave) or parecido(x["duda"], duda) >= .6), None)
        if not x:
            x = {"id": self.numero(), "fecha": self.hoy().isoformat(), "duda": duda, "intentos": 0, "notas": []}
            self.d["dudas"].append(x)
        x.update(interes=3, clave=str(clave), notas=[f"no lo encontrabas y lo preguntaste en el grupo. Te dan esta pista, que hay que comprobar: {cuentan} Los mensajes, con buscar_grupo."])
        self.guardar()

    # --- lo que aprende
    def remirar(self, ids: list[int]) -> None:
        """Ha cambiado algo de lo que recoge una ficha general: toca volver a comprobarla."""
        for x in self.d["fichas"]:
            if set(ids) & set(x.get("de", [])):
                x["revisar"] = self.hoy().isoformat()

    def ficha(self, titulo: str, texto: str, seguridad: str, fuentes=(), sustituye=(), clave: str = "", de=()) -> int:
        """Guarda una ficha. «de»: las que recoge, si es una general; se quedan en el cuaderno, pero salen del índice. Sustituye a las que se le digan, a la de la misma clave y a la que tenga casi el mismo título; lo que cuenta la gente
        no borra lo comprobado, ni al revés."""
        titulo, texto = limpia(titulo, LARGO_TITULO), limpia(texto, LARGO_FICHA)
        if not titulo or not texto or seguridad not in REVISAR:
            raise ValueError("la ficha necesita título, texto y seguridad, sin nombres de usuario ni enlaces en el texto")
        if seguridad == "comprobado" and not fuentes:
            seguridad = "suposicion"                       # sin una fuente que haya leído no está comprobado
        fuera = [x for x in self.d["fichas"] if x["id"] in sustituye or clave and x.get("clave") == clave
                 or not de and not x.get("de") and (x["seguridad"] == "experiencia") == (seguridad == "experiencia") and parecido(x["titulo"], titulo) >= .75]
        recoge = {y for x in fuera for y in x.get("de", [])} | set(de)
        fuera = [x for x in fuera if x["id"] not in recoge]          # corregir la general no se lleva por delante las suyas
        ids = {x["id"] for x in fuera}
        recoge -= ids
        self.archivar([x for x in fuera if x["texto"] != texto], "sustituida")
        self.d["fichas"] = [x for x in self.d["fichas"] if x["id"] not in ids]
        i, hoy = self.numero(), self.hoy()
        general = next((x["en"] for x in fuera if x.get("en")), 0)
        self.remirar(list(ids))
        for x in self.d["dudas"]:                          # si la duda sigue abierta, ahora es sobre la nueva
            if x.get("ficha") in ids:
                x["ficha"] = i
        for x in self.d["fichas"]:
            if ids & set(x.get("de", [])):
                x["de"] = sorted(set(x["de"]) - ids | {i})
            if x["id"] in recoge:
                x["en"] = i
        self.d["fichas"].append({"id": i, "fecha": hoy.isoformat(), "titulo": titulo, "texto": texto, "seguridad": seguridad, "fuentes": list(fuentes)[:3],
                                 "revisar": (hoy + timedelta(days=REVISAR[seguridad])).isoformat(), "usos": max([x["usos"] for x in self.d["fichas"] + fuera if x["id"] in ids | recoge], default=0) + 1,
                                 **({"clave": clave} if clave else {}), **({"de": sorted(recoge)} if recoge else {}), **({"en": general} if general and not recoge else {})})
        self.guardar()
        return i

    # --- lo que relaciona
    def sueltas(self) -> list[dict]:
        """Las que no recoge ninguna general, y las generales."""
        ids = {x["id"] for x in self.d["fichas"]}
        return [x for x in self.d["fichas"] if x.get("en") not in ids]

    def familia(self) -> list[dict]:
        """El grupo de fichas que más se parecen entre sí y que aún no ha intentado juntar. Vacío si no hay o si falta el modelo."""
        l = [x for x in self.sueltas() if not x.get("choques")]
        V = self.vector(l) if len(l) >= JUNTAS[0] else None
        if V is None:
            return []
        S, vistas, mejor = V @ V.T, [set(x) for x in self.d["vistas"]], (0.0, [])
        for a in range(len(l)):
            g = [a]
            while len(g) < JUNTAS[1]:
                media, b = max(((float(S[b, g].mean()), b) for b in range(len(l)) if b not in g), default=(0.0, 0))
                if media < FAMILIA:
                    break
                g.append(b)
            if len(g) >= JUNTAS[0] and not any({l[b]["id"] for b in g} <= v for v in vistas):
                mejor = max(mejor, (float(S[np.ix_(g, g)].mean()), sorted(g)))
        return [l[b] for b in mejor[1]]

    def vista(self, l: list[dict]) -> None:
        self.d["vistas"].append(sorted(x["id"] for x in l))
        self.guardar()

    def general(self, titulo: str, texto: str, de: list[dict], caso: str) -> int:
        """Lo que explica varias fichas a la vez. Lo ha deducido ella, así que nace como suposición y con el encargo de intentar desmentirla."""
        viejas = [x["id"] for x in de if x.get("de")]      # una general más amplia sustituye a la que había
        i = self.ficha(titulo, texto, "suposicion", sustituye=viejas, de=[x["id"] for x in de if not x.get("de")])
        f = self.d["fichas"][-1] if self.d["fichas"][-1]["id"] == i else next(x for x in self.d["fichas"] if x["id"] == i)
        self.d["dudas"].append({"id": self.numero(), "fecha": self.hoy().isoformat(), "duda": limpia(f"¿Es verdad esto, que has deducido tú? {f['titulo']}", LARGO_DUDA), "interes": 2, "intentos": 0, "ficha": i,
                                "notas": [f"lo que has deducido al juntar varias fichas: {f['texto']} Sería falso si se cumple esto: {caso}"]})
        self.guardar()
        return i

    def indice(self) -> str:
        """Lo único que lee siempre."""
        l = sorted(self.sueltas(), key=lambda x: (x["usos"], x["fecha"]), reverse=True)[:INDICE]
        return "\n".join(f"- {x['titulo']}{' (general: reúne ' + str(len(x['de'])) + ' fichas)' if x.get('de') else ''}{' (en duda)' if x.get('choques') else ''}" for x in l)

    def vector(self, l: list[dict]):
        """Los vectores de estas fichas, una por fila; los que falten se piden y se guardan. None si no hay modelo o no responde."""
        if self.modelo is None or not l:
            return None
        try:
            if self.vectores is None:
                self.vectores = {}
                if self.ruta_vectores.exists():
                    with np.load(self.ruta_vectores) as z:
                        self.vectores = dict(zip(z["k"].tolist(), z["v"]))
            t = {hashlib.sha1(y.encode()).hexdigest(): y for x in l for y in [f"{x['titulo']}\n{x['texto']}"]}
            faltan = [k for k in t if k not in self.vectores]
            if faltan:
                for k, v in zip(faltan, self.modelo.passage_embed([t[k] for k in faltan])):
                    self.vectores[k] = np.asarray(v, dtype=np.float32) / np.linalg.norm(v)
                tmp = self.ruta_vectores.with_suffix(".tmp.npz")
                np.savez(tmp, k=np.array(list(self.vectores)), v=np.array(list(self.vectores.values())))
                tmp.replace(self.ruta_vectores)
            return np.array([self.vectores[hashlib.sha1(f"{x['titulo']}\n{x['texto']}".encode()).hexdigest()] for x in l])
        except Exception as e:  # noqa: BLE001 — sin significado, sigue buscando por palabras
            print(f"cuaderno: solo por palabras ({type(e).__name__}: {str(e)[:120]})", flush=True)
            return None

    def cerca(self, consulta: str, n: int = 5, l: list[dict] | None = None) -> list[dict]:
        """Las que más se parecen, por palabras y por significado, sumando los dos puestos."""
        l = self.d["fichas"] if l is None else l
        qs, puntos = raices(consulta), {}
        por_palabras = [(sum(3 * (q in a) + (q in b) for q in qs), i) for i, x in enumerate(l) for a, b in [(raices(x["titulo"]), raices(x["texto"]))]]
        listas = [[i for p, i in sorted(por_palabras, key=lambda y: -y[0]) if p > 0]]
        V = self.vector(l)
        q = buscador.vector_consulta(self.modelo, consulta) if V is not None else None
        if q is not None:
            s = V @ q
            listas.append([int(i) for i in np.argsort(-s) if s[i] >= CERCA])
        for orden in listas:
            for puesto, i in enumerate(orden):
                puntos[i] = puntos.get(i, 0) + 1 / (buscador.RRF + puesto)
        return [l[i] for i in sorted(puntos, key=lambda i: -puntos[i])[:n]]

    def buscar(self, consulta: str, n: int = 5) -> list[dict]:
        """También en el archivo: la que encuentra allí vuelve al cuaderno."""
        vivas, hoy = {x["id"] for x in self.d["fichas"]}, self.hoy().isoformat()
        sal = self.cerca(consulta, n, self.d["fichas"] + [x for x in self.archivo if x["motivo"] == "sitio" and x["id"] not in vivas])
        for k, x in enumerate(sal):
            if x["id"] not in vivas:
                sal[k] = x = {a: b for a, b in x.items() if a not in ("motivo", "archivada")}
                self.d["fichas"].append(x)
            x["usos"] += 1
            x["abierta"] = hoy
        if sal:
            self.guardar()
        titulos = {x["id"]: x["titulo"] for x in self.archivo + self.d["fichas"]}
        return [{k: x[k] for k in ("id", "titulo", "texto", "seguridad", "fuentes", "fecha")}
                | ({"reune": [titulos[i] for i in x["de"] if i in titulos]} if x.get("de") else {})
                | ({"hay_que_volver_a_comprobarla": True} if x["revisar"] <= hoy else {})
                | ({"en_duda": [y["paso"] for y in x["choques"].values()]} if x.get("choques") else {}) for x in sal]
