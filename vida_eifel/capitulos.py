"""La historia después de la presentación: capítulos, clientes, cuaderno y taller de Lola.

El texto está en guion.py. El avance se guarda en e["historia"]: "cap" es el paso actual y "hecho" el último
paso que ha cumplido algo que no se puede deducir del resto de la carrera (una escena leída, un viaje, una carrera).
"""
from __future__ import annotations

import functools
import math

from . import guion as G
from . import reglas as R
from .aviso import Aviso

FIN = "fin"
PASOS = [dict(p, cap=i) for i, c in enumerate(G.CAPITULOS) for p in c["pasos"]]
POR_ID = {p["id"]: p for p in PASOS}
ORDEN = [p["id"] for p in PASOS] + [FIN]
CUADERNO_DESDE = "2.2"          # a partir de aquí hay cuaderno, notas y mejoras


def capitulos_nuevos() -> dict:
    """Claves que se añaden a e["historia"]; una partida anterior las recibe al cargarse."""
    return {"cap": None, "hecho": None, "base": 0, "vistas": 0, "aportado": 0, "testimonios": {}, "clientes": {},
            "mejoras": [], "escenas": [], "n_escena": 0, "intentos": 0, "premio": 0, "rivales": {}, "completa": False}


@functools.lru_cache(200)
def giros(puntos: tuple) -> list[tuple[int, float]]:
    """Curvas de un recorrido: (índice, grados). Positivo es girar de +x hacia +z."""
    r, total, desde = [], 0.0, 0
    for i in range(1, len(puntos) - 1):
        (ax, az), (bx, bz), (cx, cz) = puntos[i - 1], puntos[i], puntos[i + 1]
        ux, uz, vx, vz = bx - ax, bz - az, cx - bx, cz - bz
        g = math.degrees(math.atan2(ux * vz - uz * vx, ux * vx + uz * vz))
        if abs(g) < 4 or g * total < 0:
            if abs(total) >= 25:
                r.append((desde, total))
            total = 0.0
        if abs(g) >= 4:
            if not total:
                desde = i
            total += g
    if abs(total) >= 25:
        r.append((desde, total))
    return r


def nota_de(grados: float) -> str:
    g = abs(grados)
    lado = "derecha" if grados > 0 else "izquierda"
    return f"{lado} {'larga' if g < 50 else 'media' if g < 85 else 'cerrada, no cortes' if g < 150 else 'de horquilla'}"


class Capitulos:
    # ------------------------------------------------------------ estado
    def _iniciar_capitulos(self):
        for k, v in capitulos_nuevos().items():
            self.e["historia"].setdefault(k, v)
        self._candidatos_por_signo: dict[int, list] = {}

    @property
    def final(self) -> bool:
        return self.e["historia"]["cap"] == FIN

    def _pasado(self, id) -> bool:
        """El paso ya se ha terminado."""
        cap = self.e["historia"]["cap"]
        return cap is not None and ORDEN.index(cap) > ORDEN.index(id)

    @property
    def cuaderno(self) -> bool:
        return self._pasado(CUADERNO_DESDE)

    def _paso(self) -> dict | None:
        return POR_ID.get(self.e["historia"]["cap"])

    def ventaja(self, que) -> float:
        f = 1.0
        for k in self.e["historia"]["mejoras"]:
            f *= R.MEJORAS[k]["efecto"].get(que, 1.0)
        return f

    def _escena(self, lineas, titulo=""):
        """Deja una conversación para que la pantalla la muestre cuando el coche esté parado."""
        if not lineas:
            return
        h = self.e["historia"]
        h["n_escena"] += 1
        h["escenas"] = (h["escenas"] + [{"n": h["n_escena"], "titulo": titulo, "lineas": lineas}])[-6:]

    def _vistos(self) -> int:
        return sum(bool(f.get("visto")) for f in self.e["rally"].values())

    # ------------------------------------------------------------ avance
    def _avanzar_capitulos(self):
        h = self.e["historia"]
        if h["cap"] is None:
            self._empezar_paso(ORDEN[0])
        while h["cap"] != FIN:
            p = POR_ID[h["cap"]]
            if p["tipo"] == "reconocer":
                self._paginas_nuevas(p)
            if not self._paso_hecho(p):
                return
            self.e["xp"] += R.PASO_XP
            self.avisar(f"Historia: {p['titulo']}", "bien")
            self._escena(p.get("fin", []), p["titulo"])
            self._empezar_paso(ORDEN[ORDEN.index(p["id"]) + 1])

    def _empezar_paso(self, id):
        h = self.e["historia"]
        h.update(cap=id, hecho=None, intentos=0, vistas=0)
        if id == "6.1" or id == FIN:
            if "tejado" not in h["mejoras"]:
                h["mejoras"].append("tejado")
        p = POR_ID.get(id)
        if p:
            h["base"] = {"reconocer": self._vistos(), "trabajos": self.e["stats"]["encargos"],
                         "grabar": self.e.get("n_tramos", 0)}.get(p["tipo"], 0)
            self._escena(p.get("inicio", []), p["titulo"])
        self.ofertas = []
        self.cambios += 1
        self.guardar()

    def _paginas_nuevas(self, p):
        """Una frase de Lola por cada tramo que se reconoce."""
        h = self.e["historia"]
        while h["vistas"] < min(p["n"], self._vistos() - h["base"]):
            self._escena(p["cada"][h["vistas"]], "Página recuperada")
            h["vistas"] += 1

    def _paso_hecho(self, p) -> bool:
        h, t = self.e["historia"], p["tipo"]
        if t == "carnet":
            return self.e["carnet"] >= p["n"]
        if t == "trabajos":
            return self.e["stats"]["encargos"] - h["base"] >= p["n"]
        if t == "aportar":
            return h["aportado"] >= self._deuda(p)
        if t == "grabar":
            return self.e.get("n_tramos", 0) > h["base"]
        if t == "reconocer":
            # Quien ya los conocía casi todos no se queda sin poder seguir.
            quedan = len([x for x in self.tramos() if not self.e["rally"].get(x["id"], {}).get("visto")
                          and not self.e["rally"].get(x["id"], {}).get("cortado")])
            return self._vistos() - h["base"] >= p["n"] or (self.e["mapa"]["ok"] and not quedan)
        return h["hecho"] == p["id"]

    @staticmethod
    def _deuda(p) -> int:
        """Total que tiene que llevar aportado el jugador para cumplir el paso."""
        n = [q["id"] for q in PASOS if q["tipo"] == "aportar"].index(p["id"])
        return sum(R.DEUDA[:n + 1])

    # ------------------------------------------------------------ el tramo del accidente
    def tramo_accidente(self) -> dict | None:
        """Tramo con una curva cerrada a la izquierda, ya orientado para encontrarla así."""
        def cortado(t):
            return self.e["rally"].get(t["id"], {}).get("cortado")
        if self.e["mapa"]["ok"]:
            for t in self._candidatos(self.signo):
                if not cortado(t):
                    return t
        # Sin el mapa de serie vale cualquier tramo que haya grabado el jugador.
        return next((t for t in self.e["tramos"] if not cortado(t)), None)

    def _candidatos(self, signo):
        if signo in self._candidatos_por_signo:
            return self._candidatos_por_signo[signo]
        r = []
        for fijo, lista in ((0, self.mundo.tramos), (1, self.asfaltados())):
            for t in lista:
                if not 1000 <= t["m"] <= 4300:
                    continue
                for pts in (t["puntos"], t["puntos"][::-1]):
                    for i, g in giros(tuple(map(tuple, pts))):
                        if -170 < g * signo < -85 and 0.25 < i / len(pts) < 0.85:
                            # Primero, el que pasa junto al huerto de Hilde y se alcanza por carretera.
                            orden = (fijo, t["id"] != "r4381_3158", abs(abs(g) - 125), t["id"])
                            r.append((orden, dict(t, puntos=pts)))
        self._candidatos_por_signo[signo] = [t for _, t in sorted(r, key=lambda x: x[0])]
        return self._candidatos_por_signo[signo]

    def _zona(self) -> dict | None:
        """Círculo de búsqueda: contiene la entrada del tramo, pero no la tiene en el centro."""
        p = self._paso()
        t = self.tramo_accidente() if p and p["tipo"] == "buscar" and self.e["mapa"]["ok"] else None
        if not t:
            return None
        x, z = t["puntos"][0]
        return {"x": x + 420, "z": z - 310, "radio": R.BUSCAR_ZONA}

    def _tick_capitulos(self, m):
        """Búsqueda del tramo, y premios que dependen del nivel."""
        p = self._paso()
        if p and p["tipo"] == "buscar":
            t = self.tramo_accidente()
            if t and (not self.e["mapa"]["ok"] or math.dist(t["puntos"][0], (m.x, m.z)) < R.BUSCAR_M):
                self.e["historia"]["hecho"] = p["id"]
                self.guia = None if not self.activo else self.guia

    # ------------------------------------------------------------ viajes de historia
    def _punto_historia(self, lugar) -> int:
        if lugar == "tramo":
            t = self.tramo_accidente()
            return self.mundo.red.cercano(*t["puntos"][0], radio=300)
        return self.mundo.por_id[lugar]["nudo"]

    def _nombre_lugar(self, lugar) -> str:
        return "la entrada del tramo" if lugar == "tramo" else self.mundo.por_id[lugar]["nombre"]

    def _viaje(self, v, tipo, nombre, historia):
        """Pone en marcha un encargo de historia, entre lugares fijos o, sin mapa, por lo ya conducido."""
        if self.activo or self.prueba or self.rally or self.grabando:
            raise Aviso("Termina antes lo que tienes en marcha")
        if self.busca:
            raise Aviso("Antes tendrás que despistar a la policía")
        if self.u is None or self.m.online:
            raise Aviso("Entra en el free roam de un jugador")
        if not self.permitido(self.coche):
            raise Aviso("Tu carnet no cubre este coche")
        self._apto()
        d = R.ENCARGOS[tipo]
        if self.e["mapa"]["ok"]:
            red = self.mundo.red
            a, b = self._punto_historia(v["de"]), self._punto_historia(v["a"])
            ruta = red.ruta(a, b)
            km, est = self.mundo.metros(ruta) / 1000, self.mundo.segundos(ruta)
            o = {"origen": a, "destino": b, "km": round(km, 1), "base": True,
                 "limite": round(est * d["prisa"] + 40),
                 "pago": self._multiplicador() * (d["base"] + d["km"] * km),
                 "lugares": f"De {self._nombre_lugar(v['de'])} a {self._nombre_lugar(v['a'])}"}
        else:
            self._generar_ofertas()
            if not self.ofertas:
                raise Aviso("Conduce un poco más por la zona para poder orientarte")
            s = self.ofertas[0]
            c = R.ENCARGOS[s["tipo"]]
            o = dict(s, limite=round((s["limite"] - 20) / c["prisa"] * d["prisa"] + 40),
                     pago=self._multiplicador() * (d["base"] + d["km"] * s["km"]))
            o.pop("marcas", None)
        self.ofertas = []
        self._n_oferta += 1
        o.update(id=self._n_oferta, tipo=tipo, nombre=nombre, texto=v["texto"], historia=True,
                 pago=round(o["pago"] * (1 + R.ESTRELLA_PAGO * historia.get("estrellas", 0))), guion=historia)
        self.activo = dict(o, fase="recogida", t=0.0, sat=100.0, golpes=0, parado=0.0, armado=False, dist=0.0)
        self._fijar_guia(nudo=o["origen"], base=o["base"])
        self.avisar(f"En marcha: {o['texto']}")

    def _guion_viaje(self, g) -> dict:
        """Textos del viaje en curso: del paso de la historia o del cliente."""
        if "paso" in g:
            return POR_ID[g["paso"]]
        c = G.CLIENTES[g["cliente"]]
        return c["viajes"][g["viaje"]] if g["viaje"] < len(c["viajes"]) else {"recoger": c["suelto"]}

    def _recogida_historia(self):
        self._escena(self._guion_viaje(self.activo["guion"]).get("recoger", []), self.activo["texto"])

    def _entrega_historia(self, a):
        h, g, v = self.e["historia"], a["guion"], self._guion_viaje(a["guion"])
        if v.get("sin_golpes") and a["golpes"]:
            return self._escena(v["repetir"], a["texto"])
        todo = a["sat"] >= R.TESTIMONIO_SAT
        self._escena(v.get("llegar", []) + (v.get("extra", []) if todo else []), a["texto"])
        if "paso" in g:
            if "extra" in v:
                h["testimonios"][g["paso"]] = max(h["testimonios"].get(g["paso"], 0), 2 if todo else 1)
            if h["cap"] == g["paso"]:
                h["hecho"] = g["paso"]
        else:
            c = self._cliente(g["cliente"])
            c["viajes"] += 1
            c["espera"] = self.e["stats"]["encargos"] + R.CLIENTE_ESPERA
        if v.get("cliente") in G.CLIENTES or "cliente" in g:
            c = self._cliente(g.get("cliente") or v["cliente"])
            c["estrellas"] = max(0, min(R.ESTRELLAS, c["estrellas"] + (1 if todo else -1 if a["sat"] < 50 else 0)))

    def _cliente(self, nombre) -> dict:
        return self.e["historia"]["clientes"].setdefault(nombre, {"viajes": 0, "estrellas": 0, "espera": 0})

    # ------------------------------------------------------------ carreras de historia
    def _kruger_corre(self) -> bool:
        p = self._paso()
        return bool(p and p.get("kruger"))

    def _carrera_historia(self, r, tabla, puesto):
        h, p = self.e["historia"], self._paso()
        if not p or p["tipo"] not in ("rally", "duelo") or (p["tipo"] == "duelo") != (r["modo"] == "duelo") \
                or r["modo"] in ("liga", "copa"):
            return
        k = next((i for i, x in enumerate(tabla) if x[1] == G.K), None)
        if p.get("kruger") and k is None:
            return
        if (p.get("ganar") or p["tipo"] == "duelo") and k < puesto:
            h["intentos"] += 1
            return self._escena(p["repetir"], p["titulo"])
        h["hecho"] = p["id"]

    def _reconocido_historia(self, r):
        if r["modo"] == "accidente" and self.e["historia"]["cap"] == "4.5":
            self.e["historia"]["hecho"] = "4.5"

    def _nota_rally(self, r) -> str | None:
        """Lola canta la siguiente curva: cuándo llega y cómo es."""
        if not self.cuaderno or r["reconocer"] or r["fase"] != "curso":
            return None
        pts = r["puntos"]
        for i, g in giros(tuple(map(tuple, pts))):
            if i > r["i"]:
                d = sum(math.dist(a, b) for a, b in zip(pts[r["i"]:i], pts[r["i"] + 1:i + 1]))
                return f"{max(10, round(d, -1)):.0f} m, {nota_de(g * self.signo)}" if d < 220 else None
        return None

    # ------------------------------------------------------------ acciones
    def _exigir_historia(self):
        if self.e["historia"]["paso"] != "fin" or not self._paso():
            raise Aviso("Ahora no hay nada pendiente en la historia")
        return self._paso()

    def hacer_hablar(self):
        p = self._exigir_historia()
        if p["tipo"] != "hablar":
            raise Aviso("Ahora no hay nada que hablar")
        if p.get("taller"):
            self._exigir("taller", "a un taller")
        self.e["historia"]["hecho"] = p["id"]

    def hacer_historia(self):
        """Empieza lo que pida el paso actual: un viaje, el reconocimiento o el duelo."""
        p = self._exigir_historia()
        if p["tipo"] == "viaje":
            if "tramo" in (p["de"], p["a"]) and self.e["mapa"]["ok"] and not self.tramo_accidente():
                raise Aviso("No queda ningún tramo utilizable: graba uno propio en Rally")
            return self._viaje(p, p["encargo"], p.get("cliente", "Taller de Lola"), {"paso": p["id"]})
        if p["tipo"] == "buscar":
            z = self._zona()
            if not z:
                raise Aviso("Graba en Rally un tramo de al menos 800 m: ese será el del accidente")
            if self.activo or self.rally or self.prueba:
                raise Aviso("Termina antes lo que tienes en marcha")
            self._fijar_guia((z["x"], z["z"]))
            self.guia["sitio"] = "Zona del accidente"
            return
        if p["tipo"] not in ("accidente", "duelo"):
            raise Aviso("Este paso se cumple jugando")
        t = self.tramo_accidente()
        if not t:
            raise Aviso("No queda ningún tramo utilizable: graba uno propio en Rally")
        self._salir_a_rally(t, p["tipo"] == "accidente", p["tipo"])

    def hacer_repetir_viaje(self, paso):
        """Otra oportunidad para que un testigo cuente lo que se calló."""
        p = POR_ID.get(paso)
        if not p or self.e["historia"]["testimonios"].get(paso) != 1:
            raise Aviso("Ese testigo no tiene nada más que contar")
        self._viaje(p, p["encargo"], p["cliente"], {"paso": paso})

    def hacer_cliente(self, nombre):
        c = G.CLIENTES.get(nombre)
        if not c or not self._pasado(c["tras"]):
            raise Aviso("Todavía no conoces a ese cliente")
        if self.sin_pasajeros and c["encargo"] in R.CON_PASAJEROS:      # solo los pasos de la historia están exentos
            raise Aviso("Sin puntos no puedes llevar pasajeros: recupéralos en Carnets")
        f = self._cliente(nombre)
        if self.e["stats"]["encargos"] < f["espera"]:
            raise Aviso(f"{nombre} no necesita nada ahora: haz antes otros encargos")
        n = f["viajes"]
        v = c["viajes"][n] if n < len(c["viajes"]) else dict(c["viajes"][n % len(c["viajes"])], texto=c["texto"])
        self._viaje(v, c["encargo"], nombre, {"cliente": nombre, "viaje": n, "estrellas": f["estrellas"]})

    def hacer_aportar(self, euros):
        p = self._exigir_historia()
        if p["tipo"] != "aportar":
            raise Aviso("Ahora el taller no necesita dinero")
        h = self.e["historia"]
        euros = min(int(euros), self._deuda(p) - h["aportado"])
        if euros <= 0:
            raise Aviso("Elige una cantidad")
        self._pagar(euros, "Aportación al taller de Lola")
        h["aportado"] += euros

    def hacer_mejora(self, id):
        d, h = R.MEJORAS.get(id), self.e["historia"]
        if not d or d["precio"] is None:
            raise Aviso("Esa mejora no se puede comprar")
        if not self.cuaderno:
            raise Aviso("Lola aún no te deja tocar el taller")
        if id in h["mejoras"]:
            raise Aviso("Ya está hecha")
        self._pagar(d["precio"], f"Taller de Lola: {d['nombre']}")
        h["mejoras"].append(id)
        self.ofertas = []
        self.avisar(f"Taller de Lola: {d['nombre']}", "bien")

    def hacer_saltar_capitulos(self):
        self._exigir_historia()
        if self.activo and self.activo.get("historia"):
            raise Aviso("Termina antes el viaje")
        self._empezar_paso(FIN)

    # ------------------------------------------------------------ salida
    def _pista(self) -> str | None:
        """Cerca o lejos de la entrada del tramo que se busca."""
        t = self.tramo_accidente()
        if not t:
            return "Graba en Rally un tramo de al menos 800 m"
        if not self.u:
            return None
        d = math.dist(t["puntos"][0], (self.u.x, self.u.z))
        return next((s for tope, s in ((120, "Está aquí mismo"), (300, "Muy cerca"), (650, "Cerca"), (1300, "Por esta zona"))
                     if d < tope), "Todavía lejos")

    def _mision_capitulo(self) -> dict | None:
        p = self._paso()
        if not p:
            return None
        lugar = self._pista() if p["tipo"] == "buscar" else None
        return {"id": p["id"], "titulo": p["titulo"], "objetivo": p["objetivo"] + (f". {lugar}" if lugar else ""), "texto": ""}

    def _progreso(self, p) -> str | None:
        h, t = self.e["historia"], p["tipo"]
        if t == "reconocer":
            return f"{min(p['n'], max(0, self._vistos() - h['base']))} de {p['n']}"
        if t == "trabajos":
            return f"{self.e['stats']['encargos'] - h['base']} de {p['n']}"
        return None

    def _vista_capitulos(self) -> dict:
        h, p = self.e["historia"], self._paso()
        if h["cap"] is None or h["paso"] != "fin":
            return {"cap": None}
        n = ORDEN.index(h["cap"])
        capitulos = []
        for i, c in enumerate(G.CAPITULOS):
            pasos = [{"id": q["id"], "titulo": q["titulo"], "objetivo": q["objetivo"], "hecho": ORDEN.index(q["id"]) < n,
                      "lineas": q.get("inicio", []) + (q.get("fin", []) if ORDEN.index(q["id"]) < n else [])}
                     for q in c["pasos"] if ORDEN.index(q["id"]) <= n]
            if pasos:
                capitulos.append({"titulo": c["titulo"], "epilogo": bool(c.get("epilogo")), "pasos": pasos,
                                  "total": len(c["pasos"])})
        actual = None
        if p:
            actual = {k: p.get(k) for k in ("id", "tipo", "titulo", "objetivo", "boton", "taller", "encargo")}
            actual.update(cap=p["cap"], lineas=p.get("inicio", []), progreso=self._progreso(p),
                          falta=max(0, self._deuda(p) - h["aportado"]) if p["tipo"] == "aportar" else None,
                          lugares=f"De {self._nombre_lugar(p['de'])} a {self._nombre_lugar(p['a'])}"
                          if p["tipo"] == "viaje" and self.e["mapa"]["ok"] else None)
        return {"cap": h["cap"], "actual": actual, "capitulos": capitulos, "zona": self._zona(),
                "aportado": h["aportado"], "deuda": sum(R.DEUDA), "aportes": R.APORTES, "cuaderno": self._vista_cuaderno(),
                "testigos": [{"paso": q["id"], "nombre": q["cliente"], "titulo": q["titulo"],
                              "estado": h["testimonios"].get(q["id"], 0),
                              "lineas": q.get("llegar", []) + (q["extra"] if h["testimonios"].get(q["id"]) == 2 else [])}
                             for q in PASOS if "extra" in q and h["testimonios"].get(q["id"])],
                "clientes": [self._vista_cliente(k, c) for k, c in G.CLIENTES.items() if self._pasado(c["tras"])],
                "mejoras": [dict({k: d[k] for k in ("nombre", "precio", "texto")}, id=k2, hecha=k2 in h["mejoras"])
                            for k2, d in R.MEJORAS.items()] if self.cuaderno else []}

    def _vista_cliente(self, nombre, c) -> dict:
        f = self.e["historia"]["clientes"].get(nombre, {"viajes": 0, "estrellas": 0, "espera": 0})
        n = f["viajes"]
        return {"nombre": nombre, "papel": G.PAPEL[nombre], "estrellas": f["estrellas"], "historias": len(c["viajes"]),
                "hechas": min(n, len(c["viajes"])), "texto": c["viajes"][n]["texto"] if n < len(c["viajes"]) else c["texto"],
                "faltan": max(0, f["espera"] - self.e["stats"]["encargos"])}

    # ------------------------------------------------------------ cuaderno
    def _tiempos(self, t) -> list[float]:
        return [round(t["m"] / (v / 3.6), 1) for v in R.CUADERNO_KMH]

    def _medalla_tramo(self, t) -> int:
        mejor = self.e["rally"].get(t["id"], {}).get("mejor")
        return sum(mejor <= x for x in self._tiempos(t)) if mejor else 0

    def _vista_cuaderno(self) -> list[dict]:
        if not self.cuaderno:
            return []
        r = []
        for i, t in enumerate(self.mundo.tramos):
            f = self.e["rally"].get(t["id"], {})
            med = self._medalla_tramo(t)
            r.append({"id": t["id"], "nombre": t["nombre"], "km": round(t["m"] / 1000, 1), "visto": bool(f.get("visto")),
                      "cortado": bool(f.get("cortado")), "mejor": f.get("mejor"), "tiempos": self._tiempos(t), "medalla": med,
                      "anecdota": G.ANECDOTAS[i % len(G.ANECDOTAS)] if med == 3 else None})
        return r
