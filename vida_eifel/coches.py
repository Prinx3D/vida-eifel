"""Catálogo: asocia el nombre que da el juego con un coche y su precio."""
import json
import re
import unicodedata
from pathlib import Path

CATALOGO = json.loads((Path(__file__).parent / "data" / "coches.json").read_text("utf-8"))
POR_NOMBRE = {c["nombre"]: c for c in CATALOGO}
PRECIO_DESCONOCIDO = 40000


def _trozos(t: str) -> list[str]:
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.findall(r"[a-z0-9]+", t)


def identificar(crudo: str) -> str:
    """Nombre del catálogo, o el propio nombre del juego si no lo conocemos."""
    if crudo in POR_NOMBRE:
        return crudo
    trozos = _trozos(crudo)
    junto = "".join(trozos)
    mejor, puntos = crudo, 0
    for c in CATALOGO:
        # Las claves cortas ("8", "na") deben ser una palabra completa.
        if all((k in trozos) if len(k) <= 2 else (k in junto) for k in c["claves"]):
            p = sum(map(len, c["claves"]))
            if p > puntos:
                mejor, puntos = c["nombre"], p
    return mejor
