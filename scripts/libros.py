# SPDX-License-Identifier: AGPL-3.0-or-later
"""El texto de un documento de la Biblioteca digital, sea un PDF o un EPUB (ADR 0069).

Un EPUB es un ZIP con capítulos en HTML: se lee con lo que trae Python. Viene de fuera, así que se pone tope a lo que
se descomprime. Lo que no se puede leer (un archivo roto, uno con protección anticopia) da un texto vacío."""
import html
import posixpath
import re
import subprocess
import urllib.parse
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

MIMES = {"application/pdf": "pdf", "application/epub+zip": "epub"}
TOPE_CAPITULO = 10 * 1024 * 1024   # bytes ya descomprimidos
TOPE_TOTAL = 60 * 1024 * 1024
LETRAS_PAGINA = 1800               # un EPUB no tiene páginas: las mismas letras que cuenta la Sala de lectura


def tipo_anunciado(nombre: str | None, mime: str | None) -> str | None:
    """«pdf», «epub» o None, según lo que dice Telegram del archivo."""
    if mime in MIMES:
        return MIMES[mime]
    fin = Path(nombre or "").suffix.lower().lstrip(".")
    return fin if fin in MIMES.values() else None


def tipo(ruta: Path) -> str | None:
    """Lo que es de verdad, por su contenido."""
    try:
        with ruta.open("rb") as f:
            inicio = f.read(4)
        if inicio == b"%PDF":
            return "pdf"
        if inicio == b"PK\x03\x04":
            with zipfile.ZipFile(ruta) as z:
                return "epub" if "META-INF/container.xml" in z.namelist() else None
    except (OSError, zipfile.BadZipFile):
        pass
    return None


def _nombre(x) -> str:
    return x.tag.rsplit("}", 1)[-1] if isinstance(x.tag, str) else ""


def _leer(z: zipfile.ZipFile, nombre: str) -> bytes:
    with z.open(nombre) as f:
        datos = f.read(TOPE_CAPITULO + 1)
    if len(datos) > TOPE_CAPITULO:
        raise ValueError(f"{nombre} es demasiado grande")
    return datos


def _texto_html(datos: bytes) -> str:
    t = datos.decode("utf-16" if datos[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8", "replace")
    t = re.sub(r"(?is)<head\b.*?</head>|<(script|style|template)\b.*?</\1>|<!--.*?-->", " ", t)
    t = re.sub(r"(?i)</?(p|div|li|h[1-6]|tr|blockquote|section|br|figcaption|dt|dd)\b[^>]*>", "\n", t)
    t = html.unescape(re.sub(r"<[^>]+>", "", t))
    return re.sub(r"\n\s*\n+", "\n\n", re.sub(r"[ \t\r\f\v\u00a0]+", " ", t)).strip()


def _epub(ruta: Path, tope: int) -> tuple[str, dict]:
    with zipfile.ZipFile(ruta) as z:
        nombres = set(z.namelist())
        opf = next(x.get("full-path") for x in ET.fromstring(_leer(z, "META-INF/container.xml")).iter()
                   if _nombre(x) == "rootfile")
        paquete = ET.fromstring(_leer(z, opf))

        def camino(href: str) -> str:
            return posixpath.normpath(posixpath.join(posixpath.dirname(opf), urllib.parse.unquote(href)))
        piezas = {x.get("id"): camino(x.get("href") or "") for x in paquete.iter() if _nombre(x) == "item"}
        capitulos = [c for c in (piezas.get(x.get("idref")) for x in paquete.iter() if _nombre(x) == "itemref")
                     if c in nombres]
        if "META-INF/encryption.xml" in nombres:
            cifrado = {urllib.parse.unquote(x.get("URI") or "")
                       for x in ET.fromstring(_leer(z, "META-INF/encryption.xml")).iter() if _nombre(x) == "CipherReference"}
            if cifrado & set(capitulos):   # la letra cifrada es corriente y no estorba; los capítulos, sí
                raise ValueError("lleva protección anticopia")
        datos: dict[str, list[str]] = {}
        for x in paquete.iter():
            if _nombre(x) in ("title", "creator", "publisher", "date", "rights", "language", "description", "subject") and x.text:
                datos.setdefault(_nombre(x), []).append(" ".join(x.text.split())[:500])
        partes, letras, bytes_leidos = [], 0, 0
        for c in capitulos:
            crudo = _leer(z, c)
            bytes_leidos += len(crudo)
            if bytes_leidos > TOPE_TOTAL:
                raise ValueError("es demasiado grande")
            partes.append(_texto_html(crudo))
            letras += len(partes[-1])
            if letras >= tope:
                break
    return "\n\n".join(p for p in partes if p)[:tope], datos


def texto(ruta: Path, paginas: int | None = None, plazo: int = 120) -> str:
    """El texto de las primeras páginas, o el entero."""
    cual = tipo(ruta)
    if cual == "pdf":
        orden = ["pdftotext", *(["-l", str(paginas)] if paginas else []), "-enc", "UTF-8", str(ruta), "-"]
        return subprocess.run(orden, capture_output=True, text=True, timeout=plazo).stdout  # un PDF malicioso no cuelga el bot
    if cual == "epub":
        try:
            return _epub(ruta, paginas * LETRAS_PAGINA if paginas else TOPE_TOTAL)[0]
        except (ValueError, KeyError, StopIteration, SyntaxError, OSError, RuntimeError, NotImplementedError, EOFError,
                zipfile.BadZipFile, zipfile.zlib.error) as e:
            print(f"EPUB que no se puede leer: {e}", flush=True)
    return ""


def metadatos(ruta: Path) -> str:
    cual = tipo(ruta)
    if cual == "pdf":
        info = subprocess.run(["pdfinfo", str(ruta)], capture_output=True, text=True, timeout=60).stdout
        return "\n".join(l for l in info.splitlines()
                         if l.split(":")[0] in ("Title", "Author", "Subject", "Keywords", "Creator", "CreationDate", "Pages"))
    if cual == "epub":
        try:
            return "\n".join(f"{k}: {'; '.join(v[:10])}" for k, v in _epub(ruta, 1)[1].items())
        except Exception:  # noqa: BLE001 — sin metadatos se sigue: la ficha sale del texto
            pass
    return ""
