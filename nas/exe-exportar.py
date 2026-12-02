#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Exporta un proyecto de eXeLearning con el estilo que se pida, para probar una receta (ADR 0061).

Lo usa el mochuelo en la revisión semanal de las preguntas sin resolver, con la copia de la versión publicada de
eXeLearning que hay en el NAS (/volume1/docker/pruebas-exelearning/<versión>, preparada con
nas/pruebas-exelearning.sh).

    exe-exportar.py ENTRADA.elpx ESTILO SALIDA/ [--formato html5] [--css extra.css] [--version v4.0.6]

ESTILO es uno de los oficiales (base, cedec, educablue, etwinning, flux, intef, kids, neo, nova, universal, zen).
Con --css, ese CSS se añade al final del style.css del estilo, como haría quien lo pega en un estilo propio.

Por qué no basta con «--theme» de la orden de eXeLearning: en la 4.0.6 se ignora y todo sale con el estilo del
proyecto (comprobado el 02-12-2026: once exportaciones, once con Base). Aquí se cambia el estilo dentro del
proyecto, en content.xml (claves theme y pp_theme) y en su carpeta theme/, que es lo que lee la exportación.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

RAIZ = Path(os.environ.get("PRUEBAS_EXE", "/volume1/docker/pruebas-exelearning"))
BUN = shutil.which("bun") or str(Path.home() / ".local/bin/bun")


def cambiar_estilo(entrada: Path, salida: Path, estilo: str, temas: Path, css: str | None) -> None:
    origen = temas / estilo
    if not origen.is_dir():
        sys.exit(f"No existe el estilo «{estilo}». Hay: {', '.join(sorted(p.name for p in temas.iterdir()))}")
    with zipfile.ZipFile(entrada) as z, zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as w:
        for n in z.namelist():
            if n.startswith("theme/"):
                continue
            datos = z.read(n)
            if n == "content.xml":
                texto = datos.decode("utf-8")
                texto = re.sub(r"(<key>(?:pp_)?theme</key>\s*<value>)[^<]*(</value>)", rf"\g<1>{estilo}\g<2>", texto)
                datos = texto.encode("utf-8")
            w.writestr(n, datos)
        for f in sorted(origen.rglob("*")):
            if f.is_file():
                datos = f.read_bytes()
                if css and f.relative_to(origen).as_posix() == "style.css":
                    datos += b"\n/* receta en prueba */\n" + css.encode("utf-8")
                w.writestr("theme/" + f.relative_to(origen).as_posix(), datos)


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("entrada", type=Path)
    a.add_argument("estilo")
    a.add_argument("salida", type=Path, help="carpeta donde queda la exportación descomprimida")
    a.add_argument("--formato", default="html5", help="html5, html5-sp, scorm12, scorm2004, ims, epub3")
    a.add_argument("--css", type=Path, help="CSS que se añade al style.css del estilo")
    a.add_argument("--version", default=None, help="carpeta de la versión (por defecto, la más reciente)")
    o = a.parse_args()
    versiones = sorted((p for p in RAIZ.glob("v*") if (p / "dist/cli.js").exists()), key=lambda p: [int(x) for x in re.findall(r"\d+", p.name)])
    if not versiones:
        sys.exit(f"No hay ninguna versión preparada en {RAIZ}: nas/pruebas-exelearning.sh")
    exe = RAIZ / o.version if o.version else versiones[-1]
    css = o.css.read_text(encoding="utf-8") if o.css else None
    with tempfile.TemporaryDirectory() as tmp:
        proyecto, paquete = Path(tmp) / "proyecto.elpx", Path(tmp) / "salida.zip"
        cambiar_estilo(o.entrada, proyecto, o.estilo, exe / "public/files/perm/themes/base", css)
        r = subprocess.run([BUN, "run", "dist/cli.js", "elp:export", str(proyecto), str(paquete), o.formato],
                           cwd=exe, capture_output=True, text=True, timeout=600, check=False)
        if r.returncode or not paquete.exists():
            sys.exit(f"La exportación ha fallado:\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}")
        if o.salida.exists():
            shutil.rmtree(o.salida)
        o.salida.mkdir(parents=True)
        if o.formato == "epub3":
            shutil.copy(paquete, o.salida / "libro.epub")
        else:
            with zipfile.ZipFile(paquete) as z:
                z.extractall(o.salida)
    print(f"Exportado con eXeLearning {exe.name}, estilo {o.estilo}, formato {o.formato}: {o.salida}")


if __name__ == "__main__":
    main()
