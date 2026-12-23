"""Tener coches: ocasión, seguros, garajes y coches abandonados en graneros."""
from __future__ import annotations

import functools
import math
import random
import time

from . import reglas as R
from .aviso import Aviso
from .coches import CATALOGO
from .mundo import Mundo
from .taller import ruedas_nuevas

TARAS = {
    "ninguna": "Está como dicen",
    "ruedas": "Ruedas acabadas",
    "golpe": "Golpe mal reparado",
    "sed": "Motor cascado: gasta un 50 % más hasta que lo repares",
    "itv": f"ITV caducada: multa de {R.OCASION_ITV} € al ponerlo a tu nombre",
}


@functools.lru_cache(1)
def graneros(mundo: Mundo) -> list[dict]:
    """Escondites junto al asfalto: así se llega aunque el camino esté cortado en el juego."""
    red, asfalto = mundo.red, set(mundo.asfalto)
    cand = sorted({j for i, n in enumerate(red.nudos) if n[3] for j in red.aristas[i]
                   if not red.nudos[j][3] and mundo.tipo[i, j] == 1})
    random.Random("graneros").shuffle(cand)
    fin = []
    for i in cand:
        x, z = red.nudos[i][:2]
        if any(math.dist((x, z), (s["x"], s["z"])) < 450 for s in mundo.sitios) or \
                any(math.dist((x, z), (g["x"], g["z"])) < 2500 for g in fin) or \
                not any(math.dist((x, z), red.nudos[k][:2]) < 60 for k in asfalto):
            continue
        azar = random.Random(f"granero{len(fin)}")
        a = azar.uniform(0, 2 * math.pi)
        s = min(mundo.sitios, key=lambda s: math.dist((x, z), (s["x"], s["z"])))
        fin.append({"n": len(fin), "x": x, "z": z, "coche": R.GRANERO_COCHES[len(fin)],
                    "zona": [round(x + 220 * math.cos(a)), round(z + 220 * math.sin(a))],
                    "texto": f"A {math.dist((x, z), (s['x'], s['z'])) / 1000:.1f} km de {s['pueblo']}, donde un camino "
                             "sale del asfalto".replace(".", ",")})
        if len(fin) == len(R.GRANERO_COCHES):
            break
    return fin


class Mercado:
    def _iniciar_mercado(self):
        self._t_mercado = -1e9

    def _mercado(self, m):
        self._buscar_granero(m)
        if self._reloj - self._t_mercado < 5:
            return
        self._t_mercado = self._reloj
        km = self.e["stats"]["km"]
        for coche in [c for c, s in self.e["seguros"].items() if km > s["hasta"]]:
            del self.e["seguros"][coche]
            self.avisar(f"Ha caducado el seguro de {coche}", "mal")
        o = self.e["ocasion"]
        semana = time.strftime("%G-%V")
        if o["semana"] != semana or km - o["km"] > R.OCASION_KM:
            self._renovar_ocasion(semana, km)
        for g in graneros(self.mundo) if self.e["mapa"]["ok"] else ():
            if self.red.km >= R.GRANERO_KM[g["n"]] and g["n"] not in self.e["graneros"]["pistas"]:
                self.e["graneros"]["pistas"].append(g["n"])
                self.cambios += 1
                self.avisar("Te hablan de un coche abandonado: mira la pista en Retos", "bien")

    # ------------------------------------------------------------ comprar
    def plazas(self) -> int:
        g = self.e["garajes"]
        return g["base"] + sum(x["plazas"] for x in R.GARAJES if x["id"] in g["mios"])

    def _exigir_plaza(self):
        if len(self.e["garaje"]) >= self.plazas():
            raise Aviso("No te caben más coches: compra un garaje o vende alguno")

    def _puede_comprar(self, coche, precio):
        if coche in self.e["garaje"]:
            raise Aviso("Ya es tuyo")
        if not self.permitido(coche):
            raise Aviso("Necesitas un carnet superior")
        if self.e["multas"]:
            raise Aviso("Paga antes tus multas pendientes")
        if self.sin_pasajeros:
            raise Aviso("Sin puntos en el carnet no te venden coches")
        if self.e["dinero"] < precio:
            raise Aviso(f"Te faltan {precio - self.e['dinero']} €")
        self._exigir_plaza()

    def _exigir_sitio(self, s):
        """Hay que estar parado en un lugar concreto."""
        if self.en_cualquier_sitio:
            return
        u = self.u
        if u is None or u.kmh > 8 or math.hypot(s["x"] - u.x, s["z"] - u.z) > s["radio"] + 10:
            raise Aviso(f"Ve a {s['nombre']} ({s['pueblo']}) y para el coche")

    # ------------------------------------------------------------ ocasión
    def _renovar_ocasion(self, semana, km):
        n = self.e["ocasion"]["n"] + 1
        azar = random.Random(f"{semana}-{n}-{self.e['stats']['km']:.0f}")
        tope = R.CARNETS[self.e["carnet"]]["tope"] or 10**9
        alcance = min(tope, max(40_000, self.e["dinero"] * 4))
        cand = [c for c in CATALOGO if c["nombre"] not in self.e["garaje"] and c["precio"] <= alcance]
        lista = []
        for c in azar.sample(cand, min(R.OCASION_COCHES, len(cand))):
            tara = azar.choice(list(TARAS))
            precio = c["precio"] * azar.uniform(0.55, 0.78) * (1 if tara == "ninguna" else 0.88)
            lista.append({"id": f"{n}-{len(lista)}", "coche": c["nombre"], "precio": round(precio / 100) * 100,
                          "km": azar.randrange(18, 190) * 1000, "tara": tara, "visto": False})
        self.e["ocasion"] = {"semana": semana, "km": km, "n": n, "lista": lista}
        self.cambios += 1

    @property
    def _campa(self):
        return next(s for s in self.mundo.sitios if "*" in s.get("marcas", ()))

    def _de_ocasion(self, id):
        o = next((o for o in self.e["ocasion"]["lista"] if o["id"] == id), None)
        if not o:
            raise Aviso("Ese coche ya no está")
        self._exigir_sitio(self._campa)
        return o

    def hacer_revisar(self, id):
        o = self._de_ocasion(id)
        if o["visto"]:
            raise Aviso("Ya lo has revisado")
        self._pagar(R.OCASION_REVISAR, f"Revisión: {o['coche']}")
        o["visto"] = True
        self.avisar(f"{o['coche']}: {TARAS[o['tara']][0].lower()}{TARAS[o['tara']][1:]}", "bien" if o["tara"] == "ninguna" else "mal")

    def hacer_ocasion(self, id):
        o = self._de_ocasion(id)
        coche, tara = o["coche"], o["tara"]
        self._puede_comprar(coche, o["precio"])
        self.cobrar(-o["precio"], f"Ocasión: {coche}")
        self.e["garaje"][coche] = {
            "km": 0.0, "km0": o["km"], "dano": 140.0 if tara == "golpe" else 0.0, "pagado": o["precio"], "tara": tara,
            "deposito": 12.0, "ruedas": dict(ruedas_nuevas("economico"), uso=88.0 if tara == "ruedas" else 45.0)}
        self.e["ocasion"]["lista"].remove(o)
        if tara == "itv":
            self.multar(R.OCASION_ITV, "ITV caducada")
        self.avisar(f"¡{coche} es tuyo! {TARAS[tara]}", "bien" if tara == "ninguna" else "mal")
        if not self.activo:
            self.ofertas = []

    # ------------------------------------------------------------ seguros
    def _seguro(self, coche) -> dict:
        s = self.e["seguros"].get(coche)
        return R.SEGUROS[s["tipo"]] if s else {"grua": 1.0, "taller": 1.0}

    def prima(self, coche, tipo) -> int:
        s = R.SEGUROS[tipo]
        return round(max(s["minimo"], self.precio(coche) * s["prima"]))

    def hacer_seguro(self, coche, tipo):
        c = self._mio(coche)
        if tipo not in R.SEGUROS:
            raise Aviso("Seguro desconocido")
        if c["dano"] >= 20 or c.get("tara") == "sed":
            raise Aviso("No aseguran un coche averiado: repáralo antes")
        if coche in self.e["seguros"]:
            raise Aviso("Ese coche ya está asegurado")
        self._pagar(self.prima(coche, tipo), f"Seguro: {coche}")
        self.e["seguros"][coche] = {"tipo": tipo, "hasta": self.e["stats"]["km"] + R.SEGURO_KM}
        self.avisar(f"{coche} asegurado durante {R.SEGURO_KM} km", "bien")

    # ------------------------------------------------------------ garajes
    def hacer_garaje(self, id):
        g = next((g for g in R.GARAJES if g["id"] == id), None)
        if not g:
            raise Aviso("Ese garaje no existe")
        if id in self.e["garajes"]["mios"]:
            raise Aviso("Ya es tuyo")
        self._exigir_sitio(self.mundo.por_id[id])
        self._pagar(g["precio"], f"Garaje: {g['nombre']}")
        self.e["garajes"]["mios"].append(id)
        self.avisar(f"{g['nombre']} es tuyo: {g['plazas']} plazas más", "bien")

    # ------------------------------------------------------------ graneros
    def _buscar_granero(self, m):
        if not self.e["mapa"]["ok"] or m.kmh > 40:
            return
        h = self.e["graneros"]["hallados"]
        for g in graneros(self.mundo):
            if str(g["n"]) not in h and math.hypot(g["x"] - m.x, g["z"] - m.z) < 45:
                h[str(g["n"])] = "abandonado"
                self.e["xp"] += 150
                self.cambios += 1
                self.avisar(f"¡Un {g['coche']} bajo una lona! Decide qué hacer con él en Retos", "bien")

    def _hallazgo(self, n):
        g = next((g for g in graneros(self.mundo) if g["n"] == n), None)
        if not g or self.e["graneros"]["hallados"].get(str(n)) != "abandonado":
            raise Aviso("No tienes nada pendiente ahí")
        return g

    def hacer_restaurar(self, n):
        g = self._hallazgo(n)
        coste = round(self.precio(g["coche"]) * R.RESTAURAR)
        self._exigir("taller", "a un taller")
        self._puede_comprar(g["coche"], coste)
        self.cobrar(-coste, f"Restauración: {g['coche']}")
        self.e["garaje"][g["coche"]] = {"km": 0.0, "dano": 0.0, "pagado": coste, "granero": True, "deposito": 10.0,
                                        "ruedas": ruedas_nuevas("economico")}
        self.e["graneros"]["hallados"][str(n)] = "restaurado"
        self.avisar(f"{g['coche']} vuelve a la carretera", "bien")
        if not self.activo:
            self.ofertas = []

    def hacer_chatarra(self, n):
        g = self._hallazgo(n)
        self.e["graneros"]["hallados"][str(n)] = "vendido"
        self.cobrar(self.precio(g["coche"]) * R.CHATARRA, f"Vendido como estaba: {g['coche']}")

    def hacer_ir_pista(self, n):
        if n not in self.e["graneros"]["pistas"]:
            raise Aviso("Aún no tienes esa pista")
        self._libre_para_ir()
        g = graneros(self.mundo)[n]
        self._fijar_guia(g["zona"])
        self.guia["sitio"] = "Zona del coche abandonado"

    # ------------------------------------------------------------ salida
    def _vista_mercado(self) -> dict:
        e, km = self.e, self.e["stats"]["km"]
        h = e["graneros"]["hallados"]
        lista = []
        for g in graneros(self.mundo):
            estado = h.get(str(g["n"])) or ("pista" if g["n"] in e["graneros"]["pistas"] else None)
            v = {"n": g["n"], "estado": estado, "falta": max(0, round(R.GRANERO_KM[g["n"]] - self.red.km, 1))}
            if estado == "pista":
                v.update(texto=g["texto"], zona=g["zona"])
            elif estado:
                p = self.precio(g["coche"])
                v.update(coche=g["coche"], restaurar=round(p * R.RESTAURAR), chatarra=round(p * R.CHATARRA),
                         permitido=self.permitido(g["coche"]))
            lista.append(v)
        campa = self._campa
        return {"ocasion": [dict({k: o[k] for k in ("id", "coche", "precio", "km", "visto")},
                                 tara=TARAS[o["tara"]] if o["visto"] else None, permitido=self.permitido(o["coche"]))
                            for o in e["ocasion"]["lista"] if o["coche"] not in e["garaje"]],
                "revisar": R.OCASION_REVISAR, "campa": campa["id"],
                "ocasion_km": max(0, round(R.OCASION_KM - km + e["ocasion"]["km"])),
                "seguros": [dict(id=k, nombre=s["nombre"], texto=s["texto"]) for k, s in R.SEGUROS.items()],
                "seguro_km": R.SEGURO_KM, "plazas": self.plazas(), "base": e["garajes"]["base"],
                "garajes": [dict(g, mio=g["id"] in e["garajes"]["mios"]) for g in R.GARAJES],
                "graneros": lista}

    def _vista_coche(self, n, c) -> dict:
        """Lo que añade este módulo a cada coche del garaje."""
        s = self.e["seguros"].get(n)
        return {"deposito": round(c.get("deposito", R.DEPOSITO / 2)), "lleno": self.coste_lleno(c), "km0": c.get("km0"),
                "sed": c.get("tara") == "sed", "primas": {t: self.prima(n, t) for t in R.SEGUROS},
                "seguro": s and {"nombre": R.SEGUROS[s["tipo"]]["nombre"], "km": max(0, round(s["hasta"] - self.e["stats"]["km"]))}}
