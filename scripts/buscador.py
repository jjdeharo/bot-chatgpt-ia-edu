# SPDX-License-Identifier: AGPL-3.0-or-later
"""Búsqueda en un grupo: por significado y por palabras, combinadas.

El índice lo construye indexar.py en datos/<grupo>/indice/. Este módulo solo lee.
"""
import difflib
import json
import os
import re
import sqlite3
import unicodedata
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np

import corpus
import significado
from grupos import Grupo

# Lo que da leer_hilo de un mensaje que no responde a nada (ADR 0060).
ANTERIORES = 3
HORAS_ANTERIORES = 6   # la respuesta suelta llega a veces una hora después o más
AVISO_ANTERIOR = "escrito antes en el mismo tema, hasta seis horas antes; quizá sin relación"

MODELO = significado.MODELO
RRF = 60  # constante de la fusión por rangos recíprocos (Cormack et al., 2009)


def sin_tildes(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def indice(g: Grupo) -> Path:
    return g.datos / os.environ.get("INDICE", "indice")


def modelo_significado():
    """En el NAS, el servicio compartido por los dos bots y el indexador (ADR 0012)."""
    return significado.modelo()


def vector_consulta(modelo, consulta: str):
    """El de la consulta, normalizado; None si el servicio no responde y solo queda buscar por palabras."""
    try:
        q = np.array(list(modelo.query_embed([consulta])), dtype=np.float32)[0]
    except OSError as e:
        print(f"significado: sin respuesta del servicio ({e}); busco solo por palabras", flush=True)
        return None
    return q / np.linalg.norm(q)


def consulta_fts(texto: str) -> str | None:
    palabras = {p for p in re.findall(r"\w+", sin_tildes(texto)) if len(p) > 2}
    return " OR ".join(f'"{p}"' for p in sorted(palabras)) or None


# Las palabras, por su raíz (ADR 0056): «aplicación» encuentra «aplicaciones», sin las que no distinguen nada y, si
# un nombre no sale en ningún mensaje, con los parecidos que sí salen («Vilella» → «Vilela»). El algoritmo es el
# Snowball del castellano de py_rust_stemmers, que ya trae fastembed; sin él, la palabra tal cual.
try:
    from py_rust_stemmers import SnowballStemmer
    _snowball = SnowballStemmer("spanish")

    def raiz(p: str) -> str:
        return _snowball.stem_word(p)
except ImportError:
    def raiz(p: str) -> str:
        return p

VACIAS = set("""a al algo algun alguna algunas alguno algunos ante antes aqui asi aun aunque bajo bien cada como con
contra cual cuales cuando de del desde donde dos e el ella ellas ellos en entre era eran es esa esas ese eso esos esta
estaba estan estar estas este esto estos fue fueron ha habia han hasta hay la las le les lo los mas me mi mientras mismo
mucho muy nada ni no nos o otra otras otro otros para pero poco por porque puede pueden que quien quienes se segun ser
si sin sobre solo son su sus tambien tan tanto te tiene tienen todo todos tras tu un una unas uno unos y ya alguien
grupo vez""".split())


PARECIDO = 0.8   # lo que tiene que parecerse un nombre al buscado (difflib) para darlo como posible


def parecido(buscado: str, nombre: str, usuario: str = "") -> float:
    """Cuánto se parece lo buscado (sin tildes) al nombre de una persona, a uno de sus tramos de tantas palabras como
    lo buscado («tores» frente a «torres» en «raul torres») o a su @usuario."""
    k = len(buscado.split())
    ws = nombre.split()
    tramos = [nombre, usuario] + [" ".join(ws[i:i + k]) for i in range(len(ws))]
    return max((difflib.SequenceMatcher(None, buscado, t).ratio() for t in tramos if t), default=0)


def palabras_de(texto: str) -> list[str]:
    return re.findall(r"\w+", sin_tildes(texto))


def raices_de(texto: str) -> str:
    return " ".join(raiz(p) for p in palabras_de(texto))


def crear_raices(db, nombre: str, filas) -> None:
    """Las tablas de raíces de una colección (ADR 0056): `{nombre}_raices`, para buscar, y `{nombre}_vocab`, para
    los nombres parecidos. filas: (id, texto). Las usan el índice de los grupos y los de la documentación, el
    repositorio y la hemeroteca."""
    filas = list(filas)
    db.execute(f"CREATE VIRTUAL TABLE {nombre}_raices USING fts5(id UNINDEXED, r, tokenize='unicode61')")
    db.executemany(f"INSERT INTO {nombre}_raices VALUES (?, ?)", [(i, raices_de(t)) for i, t in filas])
    db.execute(f"CREATE TABLE {nombre}_vocab (raiz TEXT, palabra TEXT, inicio TEXT, PRIMARY KEY (raiz, palabra)) WITHOUT ROWID")
    vocab = {(raiz(w), w) for _, t in filas for w in palabras_de(t)}
    db.executemany(f"INSERT INTO {nombre}_vocab VALUES (?, ?, ?)", [(r, w, w[:2]) for r, w in vocab])
    db.execute(f"CREATE INDEX {nombre}_vocab_inicio ON {nombre}_vocab (inicio)")


def tiene_raices(db, nombre: str) -> bool:
    tablas = {t for (t,) in db.execute("SELECT name FROM sqlite_master")}
    return f"{nombre}_raices" in tablas and f"{nombre}_vocab" in tablas


def raices_consulta(db, nombre: str, consulta: str) -> list[str]:
    """Las raíces de lo que distingue la consulta; de una palabra que no sale en nada, las de sus parecidas."""
    out = []
    for p in palabras_de(consulta):
        if p in VACIAS or len(p) <= 2:
            continue
        r = raiz(p)
        if db.execute(f"SELECT 1 FROM {nombre}_vocab WHERE raiz = ? LIMIT 1", (r,)).fetchone():
            out.append(r)
            continue
        cand = [x for (x,) in db.execute(f"SELECT palabra FROM {nombre}_vocab WHERE inicio = ?", (p[:2],))]
        out += sorted({raiz(x) for x in difflib.get_close_matches(p, cand, n=3, cutoff=0.8)})
    return list(dict.fromkeys(out))


def buscar_raices(db, nombre: str, consulta: str, limite: int = 400) -> list:
    """Los ids de la colección por raíces, del más pertinente (BM25) al menos."""
    rs = raices_consulta(db, nombre, consulta)
    if not rs:
        return []
    t = f"{nombre}_raices"
    return [i for (i,) in db.execute(f"SELECT id FROM {t} WHERE {t} MATCH ? ORDER BY bm25({t}) LIMIT ?",
                                     (" OR ".join(f'"{r}"' for r in rs), limite))]


class Buscador:
    def __init__(self, g: Grupo, modelo=None):
        self.g = g
        self.indice = indice(g)
        self.modelo = modelo or modelo_significado()
        self.firma = None
        self.al_dia()

    def _firma(self):
        return ((self.indice / "palabras.db").stat().st_ino, (self.g.datos / "mensajes.jsonl").stat().st_mtime)

    def al_dia(self) -> None:
        """Vuelve a cargar el índice si el proceso de la hora lo ha cambiado."""
        firma = self._firma()
        if firma != self.firma:
            self._cargar()
            self.firma = firma

    def _cargar(self) -> None:
        self.ms = corpus.cargar(self.g)
        self.temas = corpus.temas(self.g)
        self.db = sqlite3.connect(f"file:{self.indice / 'palabras.db'}?mode=ro", uri=True, check_same_thread=False)
        # Un índice hecho antes de las raíces (ADR 0056) no las tiene: se busca como antes hasta que se rehaga
        self.con_raices = {c for c in ("mensajes", "biblioteca") if tiene_raices(self.db, c)}
        self.col = {}
        for c in ("mensajes", "biblioteca"):
            ids = json.loads((self.indice / f"{c}-ids.json").read_text())
            self.col[c] = {"ids": np.array(ids, dtype=np.int64), "pos": {i: n for n, i in enumerate(ids)},
                           "v": np.load(self.indice / f"{c}.npy")}
        self.obras = {o["id"]: o for o in json.loads((self.indice / "biblioteca.json").read_text())}
        # De cada enlace, lo que dice: las citas de la ayuda para enseñar las escribe el programa (ADR 0011).
        self.por_enlace = {m["enlace"]: {"tipo": "mensaje", "b": self, "i": i, "autor": m["autor"] or "?",
                                         "grupo": self.g.nombre, "fecha": m["fecha"]}
                           for i, m in self.ms.items()}
        self.por_enlace.update({o["enlace"]: {"tipo": "documento", "autor": o["autor"] or "?", "fecha": o["fecha"],
                                              "archivo": o["archivo"], "texto": o["texto"][:2000]}
                                for o in self.obras.values()})

    # --- búsqueda base -------------------------------------------------
    def _semantica(self, c: str, consulta: str, mascara) -> list[int]:
        if not len(self.col[c]["ids"]):
            return []
        q = vector_consulta(self.modelo, consulta)
        if q is None:
            return []
        s = self.col[c]["v"] @ q
        if mascara is not None:
            s = np.where(mascara, s, -np.inf)
        orden = np.argsort(-s)[:200]
        return [int(self.col[c]["ids"][i]) for i in orden if np.isfinite(s[i])]

    def _palabras(self, c: str, consulta: str, permitidos) -> list[int]:
        if c in self.con_raices:
            ids = buscar_raices(self.db, c, consulta)
        else:
            q = consulta_fts(consulta)
            ids = [i for (i,) in self.db.execute(
                f"SELECT id FROM {c} WHERE {c} MATCH ? ORDER BY bm25({c}) LIMIT 400", (q,))] if q else []
        return [i for i in ids if permitidos is None or i in permitidos][:200]

    def _mascara(self, c, autor_ids, desde, hasta):
        if not (autor_ids or desde or hasta):
            return None, None
        ok = set()
        for i in self.col[c]["ids"].tolist():
            m = self.ms[i]
            if autor_ids and m["autor_id"] not in autor_ids:
                continue
            f = m["fecha"][:10]
            if desde and f < desde or hasta and f > hasta:
                continue
            ok.add(i)
        mascara = np.array([i in ok for i in self.col[c]["ids"].tolist()])
        return mascara, ok

    def puntuar(self, c, consulta, autor_ids=None, desde=None, hasta=None) -> dict[int, float]:
        """Puntos de fusión de cada resultado; sirven para mezclar los de varios grupos."""
        mascara, permitidos = self._mascara(c, autor_ids, desde, hasta)
        puntos = {}
        for lista in (self._semantica(c, consulta, mascara), self._palabras(c, consulta, permitidos)):
            for r, i in enumerate(lista):
                puntos[i] = puntos.get(i, 0) + 1 / (RRF + r + 1)
        return puntos

    def buscar(self, c, consulta, autor_ids=None, desde=None, hasta=None, n=12) -> list[int]:
        puntos = self.puntuar(c, consulta, autor_ids, desde, hasta)
        return sorted(puntos, key=puntos.get, reverse=True)[:n]

    # --- lo que ve Claude ------------------------------------------------
    def autores(self, nombre: str, parecidos: bool = False) -> list[dict]:
        """Las personas cuyo nombre contiene lo buscado, o cuyo @usuario es ese. Con `parecidos`, las de nombre o
        usuario parecido, para un nombre mal escrito («Raul Tores» → Raül Torres, ADR 0057), marcadas con
        «aproximado»: quien pregunta tiene que confirmar que es la persona."""
        n = sin_tildes(nombre.lstrip("@")).strip()
        vistos, notas = {}, {}   # notas: lo que se parece cada nombre distinto, calculado una sola vez
        for m in self.ms.values():
            a = sin_tildes(m["autor"] or "")
            u = sin_tildes(m["usuario"] or "")
            if parecidos and (a, u) not in notas:
                notas[(a, u)] = bool(n) and parecido(n, a, u) >= PARECIDO
            if (n in a or n == u) if not parecidos else notas[(a, u)]:
                d = vistos.setdefault(m["autor_id"], {"autor_id": m["autor_id"], "nombre": m["autor"],
                                                      "usuario": m["usuario"], "mensajes": 0})
                d["mensajes"] += 1
        if parecidos:
            for d in vistos.values():
                d["aproximado"] = "nombre parecido al buscado, no igual: confirma que es esta persona"
        return sorted(vistos.values(), key=lambda d: -d["mensajes"])[:8]

    def ficha(self, i: int, largo=600) -> dict:
        m = self.ms[i]
        d = {"id": f"{self.g.clave}:{i}", "grupo": self.g.nombre,
             "fecha": m["fecha"].replace("T", " "), "autor": m["autor"],
             "tema": self.temas.get(m["tema"], m["tema"]), "enlace": m["enlace"],
             "texto": corpus.contenido(m)[:largo]}
        if m["responde_a"] and m["responde_a"] in self.ms:
            p = self.ms[m["responde_a"]]
            d["responde_a"] = {"id": f"{self.g.clave}:{p['id']}", "autor": p["autor"],
                               "texto": corpus.contenido(p)[:200]}
        return d

    def mensajes(self, consulta, autor_ids=None, desde=None, hasta=None, n=12) -> list[dict]:
        return [self.ficha(i) for i in self.buscar("mensajes", consulta, autor_ids, desde, hasta, n)]

    def hilo(self, i: int) -> list[dict]:
        """El mensaje, aquello a lo que responde y lo que le respondieron.

        Si no responde a nada, van delante los mensajes anteriores del mismo tema de las horas previas, marcados
        como tales: en Telegram se contesta a menudo con un mensaje seguido, sin «responder», y uno corto no se
        entiende solo. El 29-11-2026 el bot citó «La api va de pago por uso» como si hablara de Claude, y contestaba
        a una pregunta sobre Google AI Studio escrita una hora antes (ADR 0060)."""
        if i not in self.ms:
            return []
        cadena, r = [], self.ms[i]
        while r["responde_a"] in self.ms and len(cadena) < 4:
            r = self.ms[r["responde_a"]]
            cadena.insert(0, r["id"])
        respuestas = [m["id"] for m in self.ms.values() if m["responde_a"] == i][:15]
        previos = [] if cadena else self.anteriores(i)
        fichas = [dict(self.ficha(x, 400), anterior=AVISO_ANTERIOR) for x in previos]
        return fichas + [self.ficha(x, 900) for x in cadena + [i] + respuestas]

    def anteriores(self, i: int) -> list[int]:
        """Hasta ANTERIORES mensajes del mismo tema escritos en las HORAS_ANTERIORES previas a «i», en orden."""
        m = self.ms[i]
        try:
            fin = datetime.fromisoformat(m["fecha"])
        except (TypeError, ValueError):
            return []
        inicio = (fin - timedelta(hours=HORAS_ANTERIORES)).isoformat(timespec="minutes")  # como «fecha»
        previos = [x["id"] for x in self.ms.values()
                   if x["id"] < i and x.get("tema") == m.get("tema") and inicio <= x["fecha"] <= m["fecha"]]
        return sorted(previos)[-ANTERIORES:]

    def biblioteca(self, consulta, desde=None, hasta=None, n=8) -> list[dict]:
        salida = []
        for i in self.buscar("biblioteca", consulta, None, desde, hasta, n):
            o = self.obras[i]
            # Sin el id de la obra: Claude llegó a construir un enlace con él en vez de copiar «enlace».
            salida.append({"grupo": self.g.nombre, "fecha": o["fecha"][:10], "aportado_por": o["autor"],
                           "archivo": o["archivo"], "enlace": o["enlace"], "texto": o["texto"][:900]})
        return salida

    def ultimo_dia(self) -> str:
        return max(m["fecha"] for m in self.ms.values())[:10]

    def ultimo_momento(self) -> str:
        """La última puesta al día (la marca nas/bucle.sh), o la fecha del último mensaje si no consta."""
        f = corpus.DATOS / "ultima-pasada"
        try:
            return f.read_text().strip()[:16]
        except OSError:
            return max(m["fecha"] for m in self.ms.values())[:16].replace("T", " ")


def hoy() -> str:
    return date.today().isoformat()
