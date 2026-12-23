"""Límites de velocidad, radares, multas y policía."""
from __future__ import annotations

import math

from . import reglas as R
from .aviso import Aviso

CONTROL_AVISO, CONTROL_PARADA = 260, 35


class Trafico:
    def _iniciar_trafico(self):
        self.patrullas: list[dict] = []
        self._t_patrullas = -1e9
        self._enfriar_camara: dict[str, float] = {}
        self.control: dict | None = None
        self.radar_cerca: dict | None = None
        self.limite = 0

    def _trafico(self, m, dt):
        self.radar_cerca = None
        if not self.e["mapa"]["ok"]:
            return
        self.limite = self.mundo.limite(m.x, m.z)
        if self.rally and self.rally["fase"] == "curso":
            return                      # el tramo está cerrado al tráfico
        for c in self.mundo.camaras:
            d = math.hypot(c["x"] - m.x, c["z"] - m.z)
            if d < 320 and self._de_frente(c["x"], c["z"]) and (not self.radar_cerca or d < self.radar_cerca["dist"]):
                self.radar_cerca = {"dist": round(d), "limite": c["limite"]}
            if d < 20 and self._reloj > self._enfriar_camara.get(c["id"], 0):
                self._enfriar_camara[c["id"]] = self._reloj + 30
                if not self._medir(m.kmh, c["limite"], "Radar fijo"):
                    self.e["stats"]["radares_bien"] = self.e["stats"].get("radares_bien", 0) + 1
        if not self.control and self._reloj - self._t_patrullas > R.PATRULLAS_S:
            self._desplegar(m)
        if self.control:
            self._tick_control(m, dt)
            return
        for p in self.patrullas:
            d = math.hypot(p["x"] - m.x, p["z"] - m.z)
            if p["hecho"] or d > CONTROL_AVISO or not self._de_frente(p["x"], p["z"]):
                continue
            if p["tipo"] == "radar":
                if d < 22:
                    p["hecho"] = True
                    if not self._medir(m.kmh, p["limite"], "Radar móvil de la policía"):
                        self.avisar("Había una patrulla con radar, y ibas bien", "bien")
            elif not self.prueba and not self.busca and self._misma_carretera(m, p["nudo"]):
                self.control = {"p": p, "t": 0.0, "min": d, "dist": round(d)}
                self.avisar("Control de policía: para junto a la patrulla", "mal")
                return

    def _de_frente(self, x, z) -> bool:
        if not self.rumbo:
            return False
        dx, dz = x - self.m.x, z - self.m.z
        d = math.hypot(dx, dz)
        return d < 1 or (dx * self.rumbo[0] + dz * self.rumbo[1]) / d > 0.35

    def _misma_carretera(self, m, nudo) -> bool:
        """Evita que salte un control que está en la carretera de al lado."""
        i = self.mundo.red.cercano(m.x, m.z, radio=30)
        return i is not None and nudo in self.mundo.red.distancias(i, CONTROL_AVISO * 1.4)[0]

    def _desplegar(self, m):
        """Coloca las patrullas en puntos al azar, repartidas y nunca encima del jugador."""
        self._t_patrullas = self._reloj + self.r.uniform(-120, 120)
        nudos, self.patrullas = self.mundo.red.nudos, []
        for i in self.r.sample(self.mundo.asfalto, min(400, len(self.mundo.asfalto))):
            x, z, _, limite = nudos[i]
            if not 500 < math.hypot(x - m.x, z - m.z) < 6000:
                continue
            if any(math.hypot(x - p["x"], z - p["z"]) < 700 for p in self.patrullas + self.mundo.camaras):
                continue
            tipo = "control" if self.r.random() < R.PROB_CONTROL else "radar"
            self.patrullas.append({"x": x, "z": z, "nudo": i, "limite": limite, "tipo": tipo, "hecho": False})
            if len(self.patrullas) == R.PATRULLAS:
                break

    # ------------------------------------------------------------ control
    def _tick_control(self, m, dt):
        c = self.control
        p = c["p"]
        d = math.hypot(p["x"] - m.x, p["z"] - m.z)
        c["dist"], c["min"] = round(d), min(c["min"], d)
        if d < CONTROL_PARADA and m.kmh < 3:
            c["t"] += dt
            if c["t"] > 4:
                self._inspeccion()
        elif c["min"] < 45 and d > 110:
            p["hecho"], self.control = True, None
            self._huir(p["x"], p["z"])
        elif d > CONTROL_AVISO * 1.7:   # se ha desviado antes de llegar
            p["hecho"], self.control = True, None

    def _inspeccion(self):
        self.control["p"]["hecho"], self.control = True, None
        c = self.e["garaje"].get(self.coche)
        faltas = 0
        if c and c["ruedas"]["uso"] >= R.USO_ILEGAL:
            self.multar(R.MULTA_RUEDAS, "Neumáticos sin dibujo")
            faltas += 1
        if c and c["dano"] >= R.DANO_MULTA:
            self.multar(R.MULTA_DANOS, "Circular con el coche dañado")
            faltas += 1
        if self.e["multas"]:
            self._cobrar_multas("Multas cobradas en el control")
        if not faltas:
            self.e["xp"] += 15
            self.avisar("Todo en regla. Buen viaje", "bien")

    # ------------------------------------------------------------ multas
    def _medir(self, kmh, limite, quien) -> bool:
        exceso = round(kmh - limite)
        if not limite or exceso <= R.MARGEN_RADAR:
            return False
        euros = next(e for tope, e in R.MULTAS if exceso <= tope)
        puntos = next(n for tope, n in R.PUNTOS_EXCESO if exceso <= tope)
        self.multar(euros, f"{quien}: {round(kmh)} en zona de {limite}", puntos)
        return True

    def multar(self, euros, motivo, puntos=0):
        self.e["multas"].append({"eur": euros, "por": motivo, "km": self.e["stats"]["km"]})
        self.e["stats"]["multas"] = self.e["stats"].get("multas", 0) + 1
        self.avisar(f"Multa de {euros} €. {motivo}", "mal")
        self._quitar_puntos(puntos)

    def _cobrar_multas(self, concepto, recargo=1.0):
        total = round(sum(x["eur"] for x in self.e["multas"]) * recargo)
        self.e["multas"] = []
        self.cobrar(-total, concepto)
        self.avisar(f"{concepto}: {total} €", "mal" if recargo > 1 else "info")

    def _embargar(self):
        if self.e["multas"] and self.e["stats"]["km"] - self.e["multas"][0]["km"] > R.EMBARGO_KM:
            self._cobrar_multas("Embargo por multas sin pagar", R.EMBARGO_RECARGO)

    def hacer_pagar(self):
        if not self.e["multas"]:
            raise Aviso("No tienes multas")
        if sum(x["eur"] for x in self.e["multas"]) > self.e["dinero"]:
            raise Aviso("No te llega para pagar las multas")
        self._cobrar_multas("Multas pagadas")
