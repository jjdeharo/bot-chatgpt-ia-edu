# SPDX-License-Identifier: AGPL-3.0-or-later
"""El texto llano de un mensaje enriquecido de Telegram (Bot API 10.1, junio de 2026).

Un mensaje enriquecido (encabezados, listas, tablas) no trae su texto en `message`, que llega vacío, sino en
`rich_message`, como bloques. Desde el 29-11-2026 el aviso diario del diario sale así; sin esto, el archivo lo
guardaba vacío. Los puntos de una lista salen como «• …» y los de una numerada, «1. …», como en un mensaje normal.
"""


def _texto(x) -> str:
    """Un RichText (TextPlain, TextBold, TextConcat, TextUrl…) como texto llano."""
    if x is None:
        return ""
    if isinstance(x, str):
        return x
    if isinstance(x, dict):
        if "texts" in x:
            return "".join(_texto(y) for y in x["texts"])
        return _texto(x.get("text"))
    return ""


def _bloque(b: dict) -> str:
    tipo = b.get("_", "")
    if "items" in b:   # listas: PageBlockList, PageBlockOrderedList
        lineas = []
        for i, item in enumerate(b["items"], 1):
            marca = f"{item.get('num') or i}. " if "Ordered" in tipo else "• "
            cuerpo = _texto(item["text"]) if item.get("text") is not None else \
                "\n".join(filter(None, (_bloque(x) for x in item.get("blocks") or [])))
            lineas.append(marca + cuerpo)
        return "\n".join(lineas)
    if "rows" in b:    # tablas: una fila por línea, las celdas separadas por « | »
        return "\n".join(" | ".join(_texto(c.get("text")) for c in fila.get("cells") or []) for fila in b["rows"])
    if "blocks" in b:  # citas, bloques plegables…
        return "\n\n".join(filter(None, (_bloque(x) for x in b["blocks"])))
    for campo in ("text", "title"):
        if b.get(campo) is not None:
            return _texto(b[campo])
    return ""


def texto_rico(mensaje) -> str:
    """El texto llano del mensaje enriquecido de un mensaje de Telethon, o "" si no lo es."""
    rico = getattr(mensaje, "rich_message", None)
    if rico is None:
        return ""
    try:
        bloques = rico.to_dict().get("blocks") or []
    except Exception:  # noqa: BLE001 — un tipo nuevo que Telethon aún no conoce: mejor vacío que romper el archivo
        return ""
    return "\n\n".join(filter(None, (_bloque(b).strip() for b in bloques)))   # sin los saltos de línea que dejan hueco
