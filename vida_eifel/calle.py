"""La vida en la carretera: gasolina, carnet por puntos, persecuciones y zonas de velocidad media."""
from __future__ import annotations

import functools
import math

from . import reglas as R
from .aviso import Aviso
from .mundo import Mundo


@functools.lru_cache(1)
def zonas(mundo: Mundo) -> list[dict]:
    """Trozos de carretera sin cruces ni radares donde medir la velocidad media."""
    red, buenas, visto = mundo.red, [], set()
    sirve = {i for i in mundo.asfalto if red.nudos[i][3] >= 70}
    for i in sorted(sirve):
        if i in visto:
            continue
        cadena = [i]
        visto.add(i)
        for _ in range(2):                              # crece por una punta y luego por la otra
            while True:
                j = next((j for j in red.aristas[cadena[-1]] if j in sirve and j not in visto), None)
                if j is None:
                    break
                visto.add(j)
                cadena.append(j)
            cadena.reverse()
        while len(cadena) > 2:
            m, k = 0.0, 0
            while k + 1 < len(cadena) and m < 1500:
                m += red.aristas[cadena[k]][cadena[k + 1]]
                k += 1
            if m < 900:
                break
            pts = [red.nudos[n][:2] for n in cadena[:k + 1]]
            if all(math.dist(p, (c["x"], c["z"])) > 200 for p in pts for c in mundo.camaras):
                buenas.append((m, pts))
            cadena = cadena[k:]
    fin, cuenta = [], {}
    for m, pts in sorted(buenas, key=lambda b: (-b[0], b[1][0])):
        medio = pts[len(pts) // 2]
        if any(math.dist(medio, z["puntos"][len(z["puntos"]) // 2]) < 1800 for z in fin):
            continue
        pueblo = min(mundo.sitios, key=lambda s: math.dist(medio, (s["x"], s["z"])))["pueblo"]
        n = cuenta[pueblo] = cuenta.get(pueblo, 0) + 1
        v = _ritmo(pts)
        fin.append({"id": f"z{pts[0][0]}_{pts[0][1]}", "nombre": pueblo + (f" {n}" if n > 1 else ""), "m": round(m),
                    "puntos": pts, "marcas": [round(v * k) for k in (0.72, 0.86, 1.0)]})
        if len(fin) == 10:
            break
    return fin


def _ritmo(pts) -> float:
    """Media (km/h) de un paso rápido, según lo cerrado de las curvas."""
    t = m = 0.0
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        d = math.dist(a, b)
        giro = abs(math.atan2((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]),
                              (b[0] - a[0]) * (c[0] - b[0]) + (b[1] - a[1]) * (c[1] - b[1])))
        radio = (d + math.dist(b, c)) / 2 / max(giro, 1e-3)
        t += d / max(14, min(36, math.sqrt(7.5 * radio)))
        m += d
    return m / t * 3.6 if t else 90


class Calle:
    def _iniciar_calle(self):
        self.zona: dict | None = None
        self.busca: dict | None = None
        self._enfriar_zona: dict[str, float] = {}
        self._t_curso = -1e9

    def _calle(self, m, avance, dt, dano):
        self._tick_puntos(m, avance)
        if self.busca:
            self._tick_huida(m, dt)
        self._tick_zona(m, dt, dano)

    # ------------------------------------------------------------ gasolina
    def _quemar(self, c, litros):
        antes = c.setdefault("deposito", R.DEPOSITO / 2)
        ahora = c["deposito"] = max(0.0, antes - litros * R.CONSUMO * (R.SED if c.get("tara") == "sed" else 1))
        for tope, texto in ((R.RESERVA, "Entras en reserva: busca una gasolinera"),
                            (0, "Depósito vacío: sin gasolina no hay trabajo")):
            if ahora <= tope < antes:
                self.avisar(texto, "mal")

    def coste_lleno(self, c) -> int:
        return math.ceil((R.DEPOSITO - c.get("deposito", R.DEPOSITO / 2)) * R.PRECIO_LITRO)

    def hacer_repostar(self, coche):
        c = self._mio(coche)
        self._aqui(coche)
        self._exigir("gasolinera", "a una gasolinera")
        coste = self.coste_lleno(c)
        if coste < 2:
            raise Aviso("El depósito está lleno")
        if self.e["dinero"] < 2:
            raise Aviso("No te llega ni para un litro")
        paga = min(coste, self.e["dinero"])
        self.cobrar(-paga, "Gasolina")
        c["deposito"] = min(R.DEPOSITO, c.get("deposito", R.DEPOSITO / 2) + paga / R.PRECIO_LITRO)
        self.avisar(f"Depósito a {c['deposito']:.0f} litros. En el juego, reposta también desde su menú", "bien")

    # ------------------------------------------------------------ puntos
    @property
    def sin_pasajeros(self) -> bool:
        return self.e["puntos"]["retirado"]

    def _quitar_puntos(self, n):
        p = self.e["puntos"]
        if not n:
            return
        p["km"] = self.e["stats"]["km"]
        p["n"] = max(0, p["n"] - n)
        if p["n"]:
            self.avisar(f"Pierdes {n} puntos: te quedan {p['n']}", "mal")
        elif not p["retirado"]:
            p["retirado"] = True
            self.avisar("Sin puntos: ni pasajeros ni compras de coches hasta que recuperes "
                        f"{R.PUNTOS_VUELTA}. Haz el curso en Carnets", "mal")
        self.ofertas = [o for o in self.ofertas if not self.sin_pasajeros or o.get("tipo") not in R.CON_PASAJEROS]

    def _dar_puntos(self, n):
        p = self.e["puntos"]
        p["n"] = min(R.PUNTOS, p["n"] + n)
        if p["retirado"] and p["n"] >= R.PUNTOS_VUELTA:
            p["retirado"] = False
            self.ofertas = []
            self.avisar("Carnet recuperado: ya puedes llevar pasajeros", "bien")

    def _tick_puntos(self, m, avance):
        p, km = self.e["puntos"], self.e["stats"]["km"]
        if p["n"] < R.PUNTOS and km - p["km"] >= R.PUNTOS_KM:
            p["km"] = km
            self._dar_puntos(1)
            self.avisar(f"{R.PUNTOS_KM} km sin infracciones: recuperas un punto ({p['n']} de {R.PUNTOS})", "bien")
        if p["curso"] is None or self.rally or not self.limite or not self.e["mapa"]["ok"]:
            return
        if m.kmh > self.limite + R.MARGEN_RADAR:
            if p["curso"] > 50 and self._reloj - self._t_curso > 8:
                self._t_curso = self._reloj
                self.avisar("Demasiado rápido: el curso vuelve a empezar", "mal")
            p["curso"] = 0.0
            return
        p["curso"] += avance
        if p["curso"] >= R.CURSO_M:
            p["curso"] = None
            self._dar_puntos(R.CURSO_PUNTOS)
            self.avisar(f"Curso superado: tienes {p['n']} puntos", "bien")

    def hacer_curso(self):
        p = self.e["puntos"]
        if p["n"] >= R.PUNTOS:
            raise Aviso("Tienes todos los puntos")
        if p["curso"] is not None:
            raise Aviso("Ya estás haciendo el curso")
        if not self.e["mapa"]["ok"]:
            raise Aviso("Conduce un kilómetro para situarte en el mapa")
        self._pagar(R.CURSO_EUR, "Curso para recuperar puntos")
        p["curso"] = 0.0
        self.avisar(f"Curso en marcha: {R.CURSO_M // 1000} km seguidos sin pasar el límite")

    # ------------------------------------------------------------ persecución
    def _huir(self, x, z):
        self.busca = {"x": x, "z": z, "t": 0.0, "lejos": 0.0, "parado": 0.0, "visto": 0.0, "dist": 0}
        self.e["busca"] = 1         # cerrar el juego no borra la orden
        self.zona = None
        self.avisar("¡Te persiguen! Aléjate y evita radares y patrullas, o para y entrégate", "mal")

    def _tick_huida(self, m, dt):
        b = self.busca
        b["t"] += dt
        b["visto"] -= dt
        b["parado"] = b["parado"] + dt if m.kmh < 3 else 0.0
        if b["parado"] > 3:
            return self._pillado("Detenido por saltarse un control")
        if b["visto"] <= 0 and any(math.hypot(q["x"] - m.x, q["z"] - m.z) < 60 for q in self.mundo.camaras + self.patrullas):
            b.update(x=m.x, z=m.z, lejos=0.0, visto=15.0)
            if b["t"] > 5:
                self.avisar("Te han visto: vuelven a tenerte localizado", "mal")
        b["dist"] = round(math.hypot(b["x"] - m.x, b["z"] - m.z))
        b["lejos"] = b["lejos"] + dt if b["dist"] > R.HUIDA_M else 0.0
        if b["lejos"] > R.HUIDA_LIBRE_S:
            self.busca, self.e["busca"] = None, 0
            self.e["xp"] += R.HUIDA_XP
            self.avisar("Los has despistado. Por esta vez", "bien")
        elif b["t"] > R.HUIDA_S:
            self._pillado("Identificado por la matrícula")

    def _pillado(self, motivo):
        if not self.e["busca"]:
            return
        self.busca, self.e["busca"] = None, 0
        self.multar(R.MULTA_CONTROL, "Saltarse un control de policía")
        self.multar(R.HUIDA_MULTA, motivo, R.PUNTOS_HUIDA)

    # ------------------------------------------------------------ zonas de velocidad media
    def _tick_zona(self, m, dt, dano):
        if not self.e["mapa"]["ok"]:
            return
        if self.rally or self.prueba or self.control or self.busca:
            self.zona = None
            return
        z = self.zona
        if z is None:
            if m.kmh < 20 or not self.rumbo:
                return
            for d in zonas(self.mundo):
                if self._reloj < self._enfriar_zona.get(d["id"], 0):
                    continue
                for pts in (d["puntos"], d["puntos"][::-1]):
                    if math.dist(pts[0], (m.x, m.z)) < 18 and self._de_frente(*pts[2]):
                        self.zona = {"d": d, "puntos": pts, "i": 0, "t": 0.0}
                        if self.e["media"].get(d["id"], {}).get("medalla") != 3:
                            self.avisar(f"Zona de velocidad media: {d['nombre']}, {d['m'] / 1000:.1f} km".replace(".", ","))
                        return
            return
        z["t"] += dt
        pts = z["puntos"]
        for j in range(min(len(pts) - 1, z["i"] + 4), z["i"], -1):
            if math.dist(pts[j], (m.x, m.z)) < 22:
                z["i"] = j
                break
        cerca = min(math.dist(p, (m.x, m.z)) for p in pts[max(0, z["i"] - 2):z["i"] + 4])
        if dano or cerca > 60 or z["t"] > 240:
            self._enfriar_zona[z["d"]["id"]] = self._reloj + 20
            self.zona = None
            self.avisar("Zona anulada: " + ("te has dado un golpe" if dano else "has salido de ella"))
        elif z["i"] >= len(pts) - 1:
            self._fin_zona(z["d"], z["d"]["m"] / z["t"] * 3.6)

    def _fin_zona(self, d, v):
        self._enfriar_zona[d["id"]] = self._reloj + 20
        self.zona = None
        f = self.e["media"].setdefault(d["id"], {"medalla": 0, "mejor": 0})
        if f["medalla"] == 3 and v <= f["mejor"]:       # con el oro, solo se avisa si te superas
            return
        f["mejor"] = max(f["mejor"], round(v))
        med = sum(v >= x for x in d["marcas"])
        if med > f["medalla"]:
            premio = sum(R.PREMIO_ZONA[f["medalla"]:med])
            f["medalla"] = med
            self.e["xp"] += 40 * med
            self.cobrar(premio, f"Zona de velocidad: {d['nombre']}")
            self.avisar(f"{d['nombre']}: {v:.0f} km/h de media, {R.MEDALLAS[med - 1]} (+{premio} €)", "bien")
        else:
            self.avisar(f"{d['nombre']}: {v:.0f} km/h de media" + (f". Siguiente medalla a {d['marcas'][med]}" if med < 3 else ""))

    def hacer_ir_zona(self, id):
        d = next((z for z in zonas(self.mundo) if z["id"] == id), None)
        if not d:
            raise Aviso("Esa zona no existe")
        u = self._libre_para_ir()
        self._fijar_guia(min((d["puntos"][0], d["puntos"][-1]), key=lambda p: math.dist(p, (u.x, u.z))))
        self.guia["sitio"] = f"Zona {d['nombre']}"

    def _libre_para_ir(self):
        if self.activo or self.rally:
            raise Aviso("Termina antes lo que tienes en marcha")
        if self.u is None:
            raise Aviso("Entra en el free roam")
        if not self.e["mapa"]["ok"]:
            raise Aviso("Conduce un kilómetro para situarte en el mapa")
        return self.u

    # ------------------------------------------------------------ salida
    def _extra(self) -> str:
        """Una línea para el pie del panel."""
        if self.zona and self.zona["t"] > 1:
            z = self.zona
            hecho = sum(map(math.dist, z["puntos"][:z["i"] + 1], z["puntos"][1:z["i"] + 1]))
            return f"Media {hecho / z['t'] * 3.6:.0f} km/h, oro {z['d']['marcas'][2]}" if z["i"] else "Zona de velocidad"
        p = self.e["puntos"]
        return "" if p["curso"] is None else f"Curso: {max(0, R.CURSO_M - p['curso']) / 1000:.1f} km sin pasar el límite".replace(".", ",")

    def _vista_calle(self) -> dict:
        return {"puntos": dict(self.e["puntos"], tope=R.PUNTOS, precio=R.CURSO_EUR, curso_m=R.CURSO_M,
                               vuelta=R.PUNTOS_VUELTA, km_punto=R.PUNTOS_KM),
                "zonas": [{"id": z["id"], "nombre": z["nombre"], "m": z["m"], "marcas": z["marcas"],
                           "puntas": [z["puntos"][0], z["puntos"][-1]],
                           **self.e["media"].get(z["id"], {"medalla": 0, "mejor": 0})} for z in zonas(self.mundo)]
                if self.e["mapa"]["ok"] else []}
