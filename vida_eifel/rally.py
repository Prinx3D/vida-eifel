"""Rallys en caminos de tierra: reconocer el tramo, correrlo contra rivales y crear tramos propios."""
from __future__ import annotations

import math

from . import reglas as R
from .aviso import Aviso

FUERA_M, FUERA_S = 45, 10


class Rally:
    def _iniciar_rally(self):
        self.rally: dict | None = None
        self.grabando: dict | None = None

    def tramos(self) -> list[dict]:
        return (self.mundo.tramos if self.e["mapa"]["ok"] else []) + self.e["tramos"]

    def _tramo(self, id):
        t = next((t for t in self.tramos() + self.asfaltados() if t["id"] == id), None)
        if t is None:
            raise Aviso("Ese tramo no existe")
        return t

    def _ficha(self, id):
        return self.e["rally"].setdefault(id, {"visto": False, "cortado": False, "mejor": None, "puesto": None, "veces": 0})

    # ------------------------------------------------------------ acciones
    def hacer_rally(self, id, reconocer=False):
        self._salir_a_rally(self._tramo(id), reconocer)

    def _salir_a_rally(self, t, reconocer, modo=None):
        """modo: None suelto; "accidente" y "duelo" de la historia; "liga" y "copa" de las temporadas."""
        id = t["id"]
        f = self._ficha(id)
        if self.activo or self.prueba or self.rally or self.grabando:
            raise Aviso("Termina antes lo que tienes en marcha")
        if self.busca:
            raise Aviso("Antes tendrás que despistar a la policía")
        if self.u is None or self.m.online:
            raise Aviso("Entra en el free roam de un jugador")
        if not reconocer:
            if not f["visto"] and not modo:
                raise Aviso("Primero hay que reconocer el tramo")
            c = self.e["garaje"].get(self.coche)
            if not c:
                raise Aviso("La agencia no deja correr rallys con sus coches: necesitas uno propio")
            if c["ruedas"]["tipo"] != "mixto" and not t.get("asfalto"):
                raise Aviso("Hacen falta neumáticos mixtos de rally")
            self._apto()
        # Un tramo se puede empezar por la punta más cercana.
        pts = t["puntos"]
        u = (self.u.x, self.u.z)
        if modo not in ("accidente", "duelo") and math.dist(u, pts[-1]) < math.dist(u, pts[0]):
            pts = pts[::-1]
        self.rally = {"id": id, "nombre": t["nombre"], "m": t["m"], "puntos": pts, "reconocer": bool(reconocer),
                      "modo": modo, "asfalto": bool(t.get("asfalto")), "rivales": [],
                      "fase": "ir", "i": 0, "t": 0.0, "pena": 0, "fuera": 0.0, "parado": 0.0}
        if not reconocer:
            self.rally["rivales"] = self._rivales(self.rally, f["veces"] + 1)
        self._fijar_guia(pts[0])
        self.avisar(f"Ve a la salida de {t['nombre']} y para el coche")

    def hacer_tramo_cortado(self, id):
        """El mapa incluye caminos que en el juego pueden no existir: el jugador los descarta."""
        self._ficha(id)["cortado"] = True
        if self.rally and self.rally["id"] == id:
            self._fin_rally()
        self._sustituir_prueba(id)

    def hacer_grabar_tramo(self):
        if self.grabando:
            g, self.grabando = self.grabando, None
            if g["m"] < 800:
                raise Aviso("Descartado: un tramo tiene que medir al menos 800 m")
            n = self.e["n_tramos"] = self.e.get("n_tramos", 0) + 1
            t = {"id": f"p{n}", "nombre": f"Mi tramo {n}", "m": round(g["m"]), "puntos": g["puntos"]}
            self.e["tramos"].append(t)
            self._ficha(t["id"])["visto"] = True
            self.avisar(f"{t['nombre']} guardado: {t['m'] / 1000:.1f} km. Ya puedes correrlo", "bien")
            return
        if self.activo or self.prueba or self.rally:
            raise Aviso("Termina antes lo que tienes en marcha")
        if self.u is None:
            raise Aviso("Entra en el free roam")
        self.grabando = {"m": 0.0, "puntos": [[round(self.u.x, 1), round(self.u.z, 1)]]}
        self.avisar("Grabando tramo: conduce hasta la meta y vuelve a pulsar")

    def hacer_borrar_tramo(self, id):
        self.e["tramos"] = [t for t in self.e["tramos"] if t["id"] != id]
        self.e["rally"].pop(id, None)
        if self.rally and self.rally["id"] == id:
            self._fin_rally()

    # ------------------------------------------------------------ bucle
    def _grabar(self, m):
        p = self.grabando["puntos"][-1]
        d = math.hypot(p[0] - m.x, p[1] - m.z)
        if d >= 20:
            self.grabando["puntos"].append([round(m.x, 1), round(m.z, 1)])
            self.grabando["m"] += d

    def _tick_rally(self, m, dt, dano):
        r = self.rally
        pts = r["puntos"]
        d0 = math.dist(pts[0], (m.x, m.z))
        if r["fase"] == "ir":
            r["parado"] = r["parado"] + dt if d0 < 25 and m.kmh < 3 else 0.0
            if r["parado"] > 1.5:
                r["fase"] = "salida"
                self.guia = {"base": None, "nudo": None, "punto": pts[-1], "ruta": pts}
                self.avisar("Reconocimiento: recorre el tramo entero" if r["reconocer"]
                            else "¡Listos! El crono salta al arrancar", "bien")
            return
        if r["fase"] == "salida":
            if m.kmh < 4:
                return
            r["fase"] = "curso"
        r["t"] += dt
        if dano and not r["reconocer"]:
            r["pena"] += R.RALLY_GOLPE_S
            self.avisar(f"Golpe: +{R.RALLY_GOLPE_S} s", "mal")
        # Se avanza punto a punto: atajar no vale.
        for j in range(min(len(pts) - 1, r["i"] + 4), r["i"], -1):
            if math.dist(pts[j], (m.x, m.z)) < 22:
                r["i"] = j
                break
        cerca = min(math.dist(p, (m.x, m.z)) for p in pts[max(0, r["i"] - 3):r["i"] + 4])
        r["fuera"] = r["fuera"] + dt if cerca > FUERA_M else 0.0
        if r["fuera"] > FUERA_S:
            self.avisar("Te has salido del tramo", "mal")
            self._fin_rally()
        elif r["i"] >= len(pts) - 1:
            self._meta()

    def _meta(self):
        r, f = self.rally, self._ficha(self.rally["id"])
        km = r["m"] / 1000
        if r["reconocer"]:
            primera, f["visto"] = not f["visto"], True
            if primera:
                self.e["xp"] += 40
                self.cobrar(R.RALLY_RECONOCER_KM * km, f"Reconocimiento: {r['nombre']}")
            self.avisar(f"{r['nombre']} reconocido: ya puedes correrlo", "bien")
            self._reconocido_historia(r)
            return self._fin_rally()
        t = r["t"] + r["pena"]
        base, donde = self._base_rally(r)
        f["veces"] += 1
        tabla = sorted(r["rivales"] + [(round(t, 1), "Tú")])
        puesto = next(i for i, x in enumerate(tabla) if x[1] == "Tú")
        # Los rivales se acercan poco a poco al nivel del jugador.
        donde["ritmo"] = max(0.5, min(1.8, donde["ritmo"] * 0.7 + 0.3 * t / base))
        f["mejor"] = min(f["mejor"] or 1e9, round(t, 1))
        f["puesto"] = min(f["puesto"] or 9, puesto + 1)
        f["tabla"] = [[n, s] for s, n in tabla]
        self.e["xp"] += R.RALLY_XP
        self.e["stats"]["rallys"] = self.e["stats"].get("rallys", 0) + 1
        premio = ((R.RALLY_BASE + R.RALLY_KM * km) * R.RALLY_PUESTOS[min(puesto, 5)] * self.ventaja("rally")
                  * R.DIFICULTAD[self.e["dificultad"]])
        self.cobrar(premio, f"Rally: {r['nombre']}")
        self.avisar(f"{r['nombre']}: {puesto + 1}.º de {len(tabla)} en {t:.1f} s (+{premio:.0f} €)", "bien" if puesto < 3 else "info")
        self._tras_rally(r, tabla, puesto)
        self._fin_rally()

    def _fin_rally(self):
        self.rally = None
        self.guia = None
        self.ofertas = []
        self.guardar()

    def _vista_rally(self):
        fichas = self.e["rally"]
        return [{"id": t["id"], "nombre": t["nombre"], "km": round(t["m"] / 1000, 1), "propio": t["id"][0] == "p",
                 "salidas": [t["puntos"][0], t["puntos"][-1]],
                 **{k: fichas.get(t["id"], {}).get(k) for k in ("visto", "mejor", "puesto", "tabla")}}
                for t in self.tramos() if not fichas.get(t["id"], {}).get("cortado")]
