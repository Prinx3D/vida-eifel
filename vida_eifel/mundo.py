"""Mapa del Eifel que viene de serie: carreteras, límites, lugares, radares y tramos de tierra.

Los datos no los publica el juego, así que el motor comprueba al conducir que coinciden con
la posición real antes de fiarse de ellos (ver Motor._comprobar_mapa).
"""
from __future__ import annotations

import functools
import json
import math
from pathlib import Path

from .carreteras import Red

ARCHIVO = Path(__file__).parent / "data" / "eifel" / "mapa.json"
TIERRA, LARGA = 1, 2
V_MEDIA = {100: 78, 70: 62, 50: 45, 0: 42}      # km/h de una conducción normal según el límite
ROMANOS = ("I", "II", "III", "IV", "V", "VI", "VII", "VIII")


class Mundo:
    def __init__(self, datos: dict):
        self.red = Red()
        for x, z, v in datos["nudos"]:
            self.red._nuevo(x, z, 0.0, v)
        self.tipo: dict[tuple[int, int], int] = {}
        for a, c, d, t in datos["aristas"]:
            self.red._unir(a, c, d)
            self.red._unir(c, a, d)
            self.tipo[a, c] = self.tipo[c, a] = t
        self.sitios = datos["sitios"]
        self.por_id = {s["id"]: s for s in self.sitios}
        for s in self.sitios:
            s["nudo"] = self.red.cercano(s["x"], s["z"], radio=250)
        self.camaras = datos["camaras"]
        self.asfalto = [i for i, v in enumerate(n[3] for n in self.red.nudos)
                        if v and len(self.red.aristas[i]) == 2
                        and not any(self.tipo[i, j] for j in self.red.aristas[i])]
        self.tramos = self._tramos()

    # ---- consultas
    def en_calzada(self, x, z, margen=12.0) -> bool:
        i = self.red.cercano(x, z, radio=30)
        if i is None:
            return False
        return any(_a_segmento(x, z, self.red.nudos[i], self.red.nudos[j]) < margen for j in self.red.aristas[i])

    def limite(self, x, z) -> int:
        """Límite de la carretera más próxima; 0 si no hay ninguna o es un camino."""
        i = self.red.cercano(x, z, radio=30)
        return 0 if i is None else self.red.nudos[i][3]

    def es_tierra(self, x, z) -> bool:
        i = self.red.cercano(x, z, radio=20)
        return i is not None and not self.red.nudos[i][3]

    def segundos(self, ruta) -> float:
        t = 0.0
        for a, c in zip(ruta, ruta[1:]):
            v = 0 if self.tipo[a, c] & TIERRA else min(self.red.nudos[a][3], self.red.nudos[c][3])
            t += self.red.aristas[a][c] / (V_MEDIA.get(v, 60) / 3.6)
        return t

    def metros(self, ruta) -> float:
        return sum(self.red.aristas[a][c] for a, c in zip(ruta, ruta[1:]))

    def vende(self, coche: str) -> dict:
        """Concesionario que lleva la marca; el que tiene "*" vende todo lo demás."""
        for s in self.sitios:
            if any(coche.startswith(m) for m in s.get("marcas", ())):
                return s
        return next(s for s in self.sitios if "*" in s.get("marcas", ()))

    def ofrece(self, s: dict, servicio: str) -> bool:
        if servicio == "gasolinera":
            return s["tipo"] == servicio
        if servicio == "taxi":
            return s["tipo"] == "encuentro"
        return bool(s.get("marcas" if servicio == "compra" else servicio))

    def mas_cerca(self, x, z, servicio: str) -> dict:
        return min((s for s in self.sitios if (s["tipo"] == servicio or self.ofrece(s, servicio))),
                   key=lambda s: math.hypot(s["x"] - x, s["z"] - z))

    # ---- rally
    def _tramos(self) -> list[dict]:
        """Recorridos largos hechos solo de camino de tierra con la forma bien conocida."""
        ady: dict[int, dict[int, float]] = {}
        for (a, c), t in self.tipo.items():
            if t == TIERRA:
                ady.setdefault(a, {})[c] = self.red.aristas[a][c]
        rutas, libres = [], set(ady)
        while libres:
            lejos = self._lejos(ady, libres, min(libres))
            ruta = self._lejos(ady, libres, lejos[-1])
            largo = sum(ady[a][c] for a, c in zip(ruta, ruta[1:]))
            if largo < 1000:
                libres -= self._grupo(ady, libres, ruta[0])
                continue
            libres -= set(ruta)
            partes = max(1, round(largo / 3500))
            corte = math.ceil(len(ruta) / partes)
            for k in range(partes):
                trozo = ruta[k * corte:(k + 1) * corte + 1]
                m = sum(ady[a][c] for a, c in zip(trozo, trozo[1:]))
                if m >= 1000:
                    rutas.append((trozo, m))
        cuenta: dict[str, int] = {}
        fin = []
        for trozo, m in sorted(rutas, key=lambda r: r[1]):
            x, z, *_ = self.red.nudos[trozo[0]]
            pueblo = min(self.sitios, key=lambda s: math.hypot(s["x"] - x, s["z"] - z))["pueblo"]
            n = cuenta[pueblo] = cuenta.get(pueblo, 0) + 1
            if n > len(ROMANOS):
                continue
            # El identificador sale de la posición: no cambia si se añaden otros tramos.
            fin.append({"id": f"r{x}_{z}", "nombre": f"{pueblo} {ROMANOS[n - 1]}", "m": round(m),
                        "puntos": [self.red.nudos[i][:2] for i in trozo]})
        return fin

    @staticmethod
    def _grupo(ady, libres, i):
        visto, pila = {i}, [i]
        while pila:
            for j in ady[pila.pop()]:
                if j in libres and j not in visto:
                    visto.add(j)
                    pila.append(j)
        return visto

    @staticmethod
    def _lejos(ady, libres, i) -> list[int]:
        """Camino desde i hasta el punto más alejado de su grupo."""
        import heapq
        dist, prev, cola = {i: 0.0}, {}, [(0.0, i)]
        while cola:
            d, a = heapq.heappop(cola)
            if d > dist[a]:
                continue
            for c, w in ady[a].items():
                if c in libres and d + w < dist.get(c, 1e18):
                    dist[c], prev[c] = d + w, a
                    heapq.heappush(cola, (d + w, c))
        r = [max(dist, key=dist.get)]
        while r[-1] != i:
            r.append(prev[r[-1]])
        return r[::-1]


def _a_segmento(x, z, a, b) -> float:
    dx, dz = b[0] - a[0], b[1] - a[1]
    l2 = dx * dx + dz * dz
    k = 0.0 if not l2 else max(0.0, min(1.0, ((x - a[0]) * dx + (z - a[1]) * dz) / l2))
    return math.hypot(a[0] + dx * k - x, a[1] + dz * k - z)


@functools.lru_cache(1)
def eifel() -> Mundo:
    return Mundo(json.loads(ARCHIVO.read_text("utf-8")))
