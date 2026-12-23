"""Red de carreteras aprendida al conducir.

No necesitamos los mapas de Kunos: cada tramo recorrido se guarda como un nudo cada
~20 m, y los encargos solo usan carretera que el jugador ya ha pisado.
"""
from __future__ import annotations

import heapq
import json
import math
import os
from pathlib import Path

PASO = 20.0
FUSION = 11.0       # distancia para considerar que es la misma calzada
FUSION_ALT = 4.0    # separa puentes de la carretera de debajo
CELDA = 25.0
PENAL_INVERSO = 2.5  # recorrer un tramo en el sentido que nunca se ha conducido


def escribir_json(ruta: Path, datos):
    """Escritura atómica con copia .bak: un corte de luz no debe borrar la partida."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(datos, fh, ensure_ascii=False, separators=(",", ":"))
        fh.flush()
        os.fsync(fh.fileno())
    if ruta.exists():
        os.replace(ruta, ruta.with_suffix(".bak"))
    os.replace(tmp, ruta)


def leer_json(ruta: Path):
    """Lee la ruta y, si falta o está dañada, su copia. None si no hay ninguna."""
    for r in (ruta, ruta.with_suffix(".bak")):
        try:
            return json.loads(r.read_text("utf-8"))
        except (OSError, ValueError):
            continue
    return None


class Red:
    def __init__(self):
        self.nudos: list[list[float]] = []      # [x, z, alt, vel_max]
        self.aristas: list[dict[int, float]] = []
        self.entrantes: list[dict[int, float]] = []
        self.km = 0.0
        self._celdas: dict[tuple[int, int], list[int]] = {}
        self._ultimo: int | None = None

    # ---- aprendizaje
    def _celda(self, x, z):
        return int(x // CELDA), int(z // CELDA)

    def _nuevo(self, x, z, alt, v=0.0) -> int:
        i = len(self.nudos)
        self.nudos.append([x, z, alt, v])
        self.aristas.append({})
        self.entrantes.append({})
        self._celdas.setdefault(self._celda(x, z), []).append(i)
        return i

    def cercano(self, x, z, alt=None, radio=60.0) -> int | None:
        cx, cz = self._celda(x, z)
        n = int(radio // CELDA) + 1
        mejor, dm = None, radio
        for a in range(cx - n, cx + n + 1):
            for c in range(cz - n, cz + n + 1):
                for i in self._celdas.get((a, c), ()):
                    p = self.nudos[i]
                    if alt is not None and abs(p[2] - alt) > FUSION_ALT:
                        continue
                    d = math.hypot(p[0] - x, p[1] - z)
                    if d < dm:
                        mejor, dm = i, d
        return mejor

    def cortar(self):
        """Tras un teletransporte: el siguiente nudo no se une al anterior."""
        self._ultimo = None

    def _unir(self, a, c, d):
        self.aristas[a][c] = d
        self.entrantes[c][a] = d

    def registrar(self, x, z, alt, kmh) -> float:
        """Apunta la posición. Devuelve los metros de carretera nueva descubiertos."""
        u = self._ultimo
        if u is not None:
            pu = self.nudos[u]
            d = math.hypot(pu[0] - x, pu[1] - z)
            if d < PASO:
                pu[3] = max(pu[3], round(kmh, 1))
                return 0.0
            if d > 80.0:
                u = None
        i = self.cercano(x, z, alt, FUSION)
        nuevo = i is None
        if nuevo:
            i = self._nuevo(round(x, 1), round(z, 1), round(alt, 1), round(kmh, 1))
        else:
            self.nudos[i][3] = max(self.nudos[i][3], round(kmh, 1))
        self._ultimo = i
        if u is None or u == i:
            return 0.0
        d = round(math.dist(self.nudos[u][:2], self.nudos[i][:2]), 1)
        conocida = i in self.aristas[u] or u in self.aristas[i]
        self._unir(u, i, d)
        if nuevo and not conocida:
            self.km += d / 1000
            return d
        return 0.0

    # ---- rutas
    def _vecinos(self, i):
        yield from self.aristas[i].items()
        for j, d in self.entrantes[i].items():
            if j not in self.aristas[i]:
                yield j, d * PENAL_INVERSO

    def distancias(self, origen: int, tope=1e9):
        dist, prev = {origen: 0.0}, {}
        cola = [(0.0, origen)]
        while cola:
            d, i = heapq.heappop(cola)
            if d > dist[i]:
                continue
            for j, w in self._vecinos(i):
                nd = d + w
                if nd <= tope and nd < dist.get(j, 1e18):
                    dist[j], prev[j] = nd, i
                    heapq.heappush(cola, (nd, j))
        return dist, prev

    def ruta(self, a: int, c: int) -> list[int]:
        _, prev = self.distancias(a)
        if a != c and c not in prev:
            return []
        r = [c]
        while r[-1] != a:
            r.append(prev[r[-1]])
        return r[::-1]

    def longitud(self, ruta: list[int]) -> float:
        return sum(math.dist(self.nudos[a][:2], self.nudos[c][:2]) for a, c in zip(ruta, ruta[1:]))

    # ---- disco
    def guardar(self, ruta: Path):
        escribir_json(ruta, {"v": 1, "km": round(self.km, 3), "nudos": self.nudos,
                             "aristas": [[a, c, d] for a, s in enumerate(self.aristas) for c, d in s.items()]})

    @classmethod
    def cargar(cls, ruta: Path) -> "Red":
        r, datos = cls(), leer_json(ruta)
        if datos:
            for n in datos["nudos"]:
                r._nuevo(*n)
            for a, c, d in datos["aristas"]:
                r._unir(a, c, d)
            r.km = datos["km"]
        return r
