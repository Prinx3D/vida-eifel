"""Lo que viene después de la historia: temporadas, festival, rivales, colección y premios por nivel.

Una competición (la liga de la temporada o una copa del festival) es una lista de tramos que se corren cuando
el jugador quiere. Se guarda en e["temporada"]["liga"] y e["temporada"]["copa"].
"""
from __future__ import annotations

import heapq
import random

from . import guion as G
from . import reglas as R
from .aviso import Aviso
from .coches import CATALOGO, POR_NOMBRE
from .mundo import TIERRA
from .taller import ruedas_nuevas

RUTAS = (("g_tf_garage", "g_teststrecke_garage"), ("z_mp_welcherath", "g_tf_garage"), ("z_mp_drees", "z_mp_welcherath"),
         ("z_mp_mullenbach", "g_tf_garage"), ("z_mp_drees", "z_mp_mullenbach"), ("z_gas_barweiler_ost", "z_mp_wirft"),
         ("z_hotel_ferienpark", "g_gp_fahrerlager"), ("z_poi_jlr", "z_mp_drees"), ("g_gp_fahrerlager", "z_hotel_ring"),
         ("z_mp_welcherath", "z_mp_mullenbach"))

ESTACIONES = ("Primavera", "Verano", "Otoño", "Invierno")
CLASES = {
    "clasicos": ("Clásicos", ("Mini Cooper S Mk6", "Volkswagen Golf GTI Mk1", "Renault 5 GT Turbo", "Toyota AE86 Sprinter Trueno",
                              "Alfa Romeo 75 Turbo Evoluzione", "Datsun 240Z", "Ford Escort RS Cosworth",
                              "Lancia Delta HF Integrale Evo II", "BMW M3 (E30) Evolution", "Porsche 911 Turbo 3.6 (964)",
                              "Alfa Romeo Giulia Sprint GTA", "Mercedes-Benz 190E Evo II", "Peugeot 205 T16", "Audi Sport quattro",
                              "Lamborghini Countach", "Mazda MX-5 NA", "Ferrari F40 LM", "Ferrari 288 GTO")),
    "compactos": ("Compactos", ("Mini Cooper S Mk6", "Volkswagen Golf GTI Mk1", "Renault 5 GT Turbo", "Hyundai i30 N Hatchback",
                                "Abarth 695 Biposto", "Volkswagen Golf 8 GTI", "Volkswagen Golf 8 R", "Alpine A290",
                                "Alfa Romeo Junior Veloce", "Audi RS 3 Sportback", "Mercedes-AMG A45 S 4MATIC+", "Peugeot 205 T16",
                                "Ford Escort RS Cosworth", "Lancia Delta HF Integrale Evo II")),
    "trasera": ("Tracción trasera", ("Mazda MX-5 NA", "Mazda MX-5 ND Cup", "Toyota GR86", "Toyota AE86 Sprinter Trueno", "Honda S2000",
                                     "Mazda RX-7 (FD)", "Datsun 240Z", "Toyota Supra RZ", "BMW M2 (G87)", "BMW M2 CS Racing",
                                     "BMW M3 CSL (E46)", "BMW M3 (E30) Evolution", "BMW M4 CSL", "Chevrolet Camaro ZL1",
                                     "Caterham Academy", "Caterham 485 CSR", "Lotus Exige V6 Cup", "Lotus Emira", "Alpine A110 S",
                                     "Honda NSX-R 92R", "Alfa Romeo 75 Turbo Evoluzione", "Alfa Romeo Giulia GTAm")),
    "mx5": ("Copa MX-5", ("Mazda MX-5 NA", "Mazda MX-5 ND Cup")),
    "italianos": ("Italianos", ("Abarth", "Alfa Romeo", "Lancia", "Ferrari", "Lamborghini", "Maserati", "Dallara")),
    "alemanes": ("Alemanes", ("Volkswagen", "Audi", "BMW", "Mercedes", "Porsche")),
    "libre": ("Cualquier coche propio", ()),
}
# (clave, nombre, clase, tierra), dos por estación.
FESTIVAL = ((("clasicos", "Copa de Clásicos", "clasicos", False), ("barro", "Rally del Deshielo", "libre", True)),
            (("trasera", "Copa de Tracción Trasera", "trasera", False), ("mx5", "Copa MX-5", "mx5", False)),
            (("italia", "Trofeo Italiano", "italianos", False), ("cosecha", "Rally de la Cosecha", "compactos", True)),
            (("alemania", "Trofeo Alemán", "alemanes", False), ("invierno", "Rally de Invierno", "libre", True)))
LIGA = (False, True, False, True, False, False)       # qué pruebas son de tierra; la última es la final
TROFEOS = tuple(c["nombre"] for c in CATALOGO if c["precio"] > R.TROFEO_DESDE)

_asfaltados: dict[int, list[dict]] = {}


def temporada_nueva() -> dict:
    return {"n": 1, "liga": None, "copa": None, "estacion": 0, "cupones": 0, "palmares": {}, "ritmo": 1.0, "asfalto": False}


def tramos_asfaltados(mundo) -> list[dict]:
    """Tramos de carretera para las contrarreloj: la ruta que evita los caminos de tierra."""
    if id(mundo) in _asfaltados:
        return _asfaltados[id(mundo)]
    r = []
    for a, b in RUTAS:
        ruta = _por_asfalto(mundo, mundo.por_id[a]["nudo"], mundo.por_id[b]["nudo"])
        puntos = [mundo.red.nudos[ruta[0]][:2]]
        for i in ruta[1:]:                  # puntos cada 30 m como mucho, para poder seguir el avance
            (x, z), (u, v) = puntos[-1], mundo.red.nudos[i][:2]
            n = max(1, round(((u - x) ** 2 + (v - z) ** 2) ** 0.5 / 30))
            puntos += [[round(x + (u - x) * k / n, 1), round(z + (v - z) * k / n, 1)] for k in range(1, n + 1)]
        r.append({"id": f"c-{a}-{b}", "nombre": f"{mundo.por_id[a]['pueblo']} - {mundo.por_id[b]['pueblo']}",
                  "m": round(mundo.metros(ruta)), "puntos": puntos, "asfalto": True})
    _asfaltados[id(mundo)] = r
    return r


def _por_asfalto(mundo, a, b) -> list[int]:
    red = mundo.red
    dist, prev, cola = {a: 0.0}, {}, [(0.0, a)]
    while cola:
        d, i = heapq.heappop(cola)
        if i == b:
            break
        if d > dist[i]:
            continue
        for j, m in red.aristas[i].items():
            k = d + m * (8 if mundo.tipo[i, j] & TIERRA else 1)
            if k < dist.get(j, 1e18):
                dist[j], prev[j] = k, i
                heapq.heappush(cola, (k, j))
    r = [b]
    while r[-1] != a:
        r.append(prev[r[-1]])
    return r[::-1]


class Temporadas:
    def asfaltados(self) -> list[dict]:
        return tramos_asfaltados(self.mundo) if self.e["mapa"]["ok"] else []

    # ------------------------------------------------------------ niveles
    def _premios_nivel(self):
        h = self.e["historia"]
        tope = max(R.PREMIOS_NIVEL)
        while True:
            sig = next((n for n in sorted(R.PREMIOS_NIVEL) if n > h["premio"]), max(tope, h["premio"]) + 10)
            if self.nivel < sig:
                return
            h["premio"] = sig
            euros = R.PREMIOS_NIVEL.get(sig, R.PREMIOS_NIVEL[tope])
            self.cobrar(euros, f"Reparto de beneficios: nivel {sig}")
            self.avisar(f"Nivel {sig}: reparto de beneficios del taller (+{euros} €)", "bien")
            self.cambios += 1

    # ------------------------------------------------------------ rivales
    def _base_rally(self, r) -> tuple[float, dict]:
        """Tiempo de referencia del tramo y dónde se guarda el ritmo del jugador en ese terreno."""
        if r.get("asfalto"):
            return r["m"] / (R.CRONO_KMH / 3.6), self.e["temporada"]
        return r["m"] / (R.RALLY_KMH / 3.6), self.e

    def _rivales(self, r, veces) -> list[tuple[float, str]]:
        """Tiempos que hay que batir. Salen al empezar para poder enseñar la diferencia en directo."""
        base, donde = self._base_rally(r)
        base *= donde["ritmo"]
        azar = random.Random(f"{r['id']}-{veces}")
        h = self.e["historia"]
        afloja = 1 + R.REVANCHA * h["intentos"]
        if r["modo"] == "duelo":
            return [(round(base * R.DUELO * afloja, 1), G.K)]
        c = self.e["temporada"].get(r["modo"] or "")
        if c:
            return [(round(base * azar.uniform(*f), 1), n) for n, f in c["rivales"].items()]
        # Krüger no corre hasta que la historia lo presenta, y al final se queda en tu equipo.
        con_kruger = self._pasado("3.2") and not self._pasado("5.4")
        nombres = azar.sample([n for n in R.RIVALES if n != G.K or con_kruger], 5)
        tiempos = [round(base * azar.uniform(0.93, 1.18), 1) for _ in nombres]
        if self._kruger_corre():
            if G.K in nombres:
                nombres.remove(G.K)
            nombres = [G.K] + nombres[:4]
            tiempos[0] = round(base * azar.uniform(*R.KRUGER) * afloja, 1)
        return list(zip(tiempos, nombres))

    def _diferencia(self, r) -> str | None:
        """Ventaja o retraso, en este punto, frente al rival que importa."""
        if r["reconocer"] or not r["rivales"] or r["i"] < 2:
            return None
        c = self.e["temporada"].get(r["modo"] or "")
        principal = c["principal"] if c else G.K
        t, n = next((x for x in r["rivales"] if x[1] == principal), min(r["rivales"]))
        d = r["t"] + r["pena"] - t * r["i"] / (len(r["puntos"]) - 1)
        return f"{n} {'+' if d >= 0 else '-'}{abs(d):.1f} s".replace(".", ",")

    def _tras_rally(self, r, tabla, puesto):
        """Lo que recuerdan los rivales y lo que cuenta la carrera para la historia o la competición."""
        for i, (_, n) in enumerate(tabla):
            if n != "Tú":
                f = self.e["historia"]["rivales"].setdefault(n, {"tu": 0, "el": 0})
                f["tu" if puesto < i else "el"] += 1
        self._carrera_historia(r, tabla, puesto)
        if r["modo"] in ("liga", "copa"):
            self._puntuar(r["modo"], tabla)

    # ------------------------------------------------------------ competiciones
    def _abierto(self):
        if not self.final:
            raise Aviso("Las temporadas empiezan al terminar la historia")
        if self.u is None or self.m.online:
            raise Aviso("Entra en el free roam de un jugador")

    def _bolsa(self, tierra) -> list[dict]:
        """Tramos entre los que se sortean las pruebas."""
        def vale(t):
            return not self.e["rally"].get(t["id"], {}).get("cortado")
        if not self.e["mapa"]["ok"]:
            r = [t for t in self.e["tramos"] if vale(t)]
            if not r:
                raise Aviso("Sin el mapa hacen falta tramos tuyos: graba alguno en Rally")
            return r
        campo = [t for t in self.mundo.tramos if vale(t)] if tierra and not self.e["temporada"]["asfalto"] else []
        return campo or [t for t in self.asfaltados() if vale(t)] or self.asfaltados()

    def _sorteo(self, tipos) -> list[dict]:
        r = []
        for tierra in tipos:
            usados = [p["id"] for p in r]
            bolsa = self._bolsa(tierra)
            t = self.r.choice([t for t in bolsa if t["id"] not in usados] or bolsa)
            r.append(self._prueba_de(t))
        return r

    @staticmethod
    def _prueba_de(t) -> dict:
        return {"id": t["id"], "nombre": t["nombre"], "km": round(t["m"] / 1000, 1), "tierra": not t.get("asfalto"), "puesto": None}

    def _parrilla(self, principal, n, todos=False) -> dict:
        """Rivales y el margen en que se mueve su tiempo. El principal es el más duro."""
        otros = [k for k in G.RIVALES if k != principal]
        otros = otros if todos else self.r.sample(otros, 4)
        f = max(0.95, R.RIVAL_PRINCIPAL - R.RIVAL_MEJORA * (n - 1))
        r = {principal: [round(f - 0.03, 3), round(f + 0.03, 3)]}
        for k in otros:
            c = f + self.r.uniform(0.02, 0.09)
            r[k] = [round(c - 0.05, 3), round(c + 0.07, 3)]
        return r

    def hacer_temporada(self):
        self._abierto()
        e = self.e["temporada"]
        if e["liga"]:
            raise Aviso("Ya hay una temporada en marcha")
        n, orden = e["n"], list(G.RIVALES)
        eifel = n == len(orden) + 1
        if eifel and self.e["carnet"] < len(R.CARNETS) - 1:
            raise Aviso("Para la Copa del Eifel necesitas el carnet Pro")
        principal = orden[n - 1] if n <= len(orden) else self.r.choice(orden)
        rivales = self._parrilla(principal, n, eifel)
        e["liga"] = {"nombre": "Copa del Eifel" if eifel else f"Temporada {n}", "clave": "eifel" if eifel else "liga",
                     "principal": principal, "rivales": rivales, "clase": "libre", "i": 0, "pruebas": self._sorteo(LIGA),
                     "puntos": {k: 0 for k in ["Tú", *rivales]}}
        self._escena(G.COPA_FINAL if eifel else [[principal, G.RIVALES[principal]["hola"]]], e["liga"]["nombre"])

    def hacer_copa(self, clave):
        self._abierto()
        e = self.e["temporada"]
        if e["copa"]:
            raise Aviso("Ya hay una copa en marcha")
        d = next((c for c in FESTIVAL[e["estacion"]] if c[0] == clave), None)
        if not d:
            raise Aviso("Esa copa no se disputa ahora")
        principal = self.r.choice(list(G.RIVALES))
        rivales = self._parrilla(principal, 1 + sum(e["palmares"].values()) // 2)
        e["copa"] = {"nombre": d[1], "clave": clave, "principal": principal, "rivales": rivales, "clase": d[2], "i": 0,
                     "pruebas": self._sorteo([d[3]] * 3), "puntos": {k: 0 for k in ["Tú", *rivales]}}

    def _competicion(self, cual) -> dict:
        c = self.e["temporada"].get(cual) if cual in ("liga", "copa") else None
        if not c:
            raise Aviso("No hay ninguna competición en marcha")
        return c

    def hacer_competir(self, cual):
        """Corre la siguiente prueba. Si es de tierra y no la conoces, primero toca reconocerla."""
        c = self._competicion(cual)
        self._abierto()
        if not self._vale_coche(self.coche, c["clase"]):
            raise Aviso(f"Esta copa es para: {CLASES[c['clase']][0].lower()}")
        t = self._tramo(c["pruebas"][c["i"]]["id"])
        visto = t.get("asfalto") or self.e["rally"].get(t["id"], {}).get("visto")
        self._salir_a_rally(t, not visto, cual)

    def hacer_cambiar_prueba(self, cual):
        """El camino no existe en el juego: se descarta y se sortea otro."""
        c = self._competicion(cual)
        if self.rally:
            raise Aviso("Termina antes lo que tienes en marcha")
        self.hacer_tramo_cortado(c["pruebas"][c["i"]]["id"])

    def _sustituir_prueba(self, id):
        """Cambia un tramo cortado en las pruebas que faltan por correr."""
        for c in (self.e["temporada"]["liga"], self.e["temporada"]["copa"]):
            for k, p in enumerate(c["pruebas"] if c else []):
                if p["id"] == id and k >= c["i"]:
                    usados = [q["id"] for q in c["pruebas"]]
                    bolsa = self._bolsa(p["tierra"])
                    c["pruebas"][k] = self._prueba_de(self.r.choice([t for t in bolsa if t["id"] not in usados] or bolsa))

    def hacer_retirarse(self, cual):
        self._competicion(cual)
        if self.rally and self.rally["modo"] == cual:
            raise Aviso("Termina antes la carrera")
        self.e["temporada"][cual] = None

    def hacer_solo_asfalto(self):
        """Para quien no puede circular por los caminos de tierra: afecta a los sorteos siguientes."""
        self.e["temporada"]["asfalto"] = not self.e["temporada"]["asfalto"]

    @staticmethod
    def _vale_coche(coche, clase) -> bool:
        lista = CLASES[clase][1]
        return not lista or any(coche == n or coche.startswith(n + " ") or coche.startswith(n + "-") for n in lista)

    def _puntuar(self, cual, tabla):
        c = self.e["temporada"][cual]
        ultima = c["i"] == len(c["pruebas"]) - 1
        for i, (_, n) in enumerate(tabla):
            c["puntos"][n] += R.PUNTOS_LIGA[i] * (2 if ultima and cual == "liga" else 1)
        c["pruebas"][c["i"]]["puesto"] = 1 + next(i for i, x in enumerate(tabla) if x[1] == "Tú")
        c["i"] += 1
        if ultima:
            self._fin_competicion(cual)

    def _fin_competicion(self, cual):
        e = self.e["temporada"]
        c, e[cual] = e[cual], None
        # En caso de empate a puntos, gana el jugador.
        tabla = sorted(c["puntos"].items(), key=lambda x: (-x[1], x[0] != "Tú"))
        puesto = next(i for i, x in enumerate(tabla) if x[0] == "Tú")
        eifel = c["clave"] == "eifel"
        total = R.COPA_EIFEL_PREMIO if eifel else R.COPA_PREMIO if cual == "copa" else \
            min(R.TEMPORADA_TOPE, R.TEMPORADA_PREMIO * e["n"])
        premio = round(total * R.REPARTO_PREMIO[puesto])
        self.cobrar(premio, c["nombre"])
        self.e["xp"] += R.RALLY_XP * (3 if cual == "liga" else 2)
        self.avisar(f"{c['nombre']}: {puesto + 1}.º (+{premio} €)", "bien" if puesto < 3 else "info")
        rival = c["principal"]
        escena = [[rival, G.RIVALES[rival]["pierde" if puesto == 0 else "gana"]]]
        if puesto == 0:
            e["palmares"][c["clave"]] = e["palmares"].get(c["clave"], 0) + 1
            if cual == "liga":
                e["n"] += 1
                e["cupones"] += 1
                escena = G.COPA_GANADA if eifel else escena
                self.avisar("Has ganado el derecho a un coche trofeo a precio especial", "bien")
        if cual == "liga":
            e["estacion"] = (e["estacion"] + 1) % len(ESTACIONES)
        self._escena(escena, c["nombre"])

    # ------------------------------------------------------------ colección
    def precio_trofeo(self, coche) -> int:
        return round(self.precio(coche) * R.TROFEO_PRECIO)

    def hacer_trofeo(self, coche):
        """Coche trofeo a precio especial, gastando el derecho que da una copa."""
        e = self.e["temporada"]
        if coche not in TROFEOS:
            raise Aviso("Ese coche no se puede conseguir así")
        if not e["cupones"]:
            raise Aviso("Gana antes una temporada")
        precio, tienda = self.precio_trofeo(coche), self.mundo.vende(coche)
        if not self.en_cualquier_sitio and (self.sitio("compra") or {}).get("id") != tienda["id"]:
            raise Aviso(f"Te lo entregan en {tienda['nombre']} ({tienda['pueblo']}): ve allí y para el coche")
        self._puede_comprar(coche, precio)
        self.cobrar(-precio, f"Coche trofeo: {coche}")
        e["cupones"] -= 1
        self.e["garaje"][coche] = {"km": 0.0, "dano": 0.0, "pagado": precio, "deposito": float(R.DEPOSITO),
                                   "ruedas": ruedas_nuevas("deportivo")}
        self.avisar(f"¡{coche} es tuyo! Elígelo en el juego para conducirlo", "bien")

    def _coleccion(self) -> int:
        return sum(n in POR_NOMBRE for n in self.e["garaje"])

    def _revisar_coleccion(self):
        h = self.e["historia"]
        if not h["completa"] and self._coleccion() == len(CATALOGO):
            h["completa"] = True
            self._escena(G.COMPLETA, "Colección completa")

    # ------------------------------------------------------------ salida
    def _vista_competicion(self, cual) -> dict | None:
        c = self.e["temporada"][cual]
        if not c:
            return None
        p = c["pruebas"][c["i"]]
        visto = not p["tierra"] or bool(self.e["rally"].get(p["id"], {}).get("visto"))
        return dict({k: c[k] for k in ("nombre", "principal", "pruebas", "i")}, clase=CLASES[c["clase"]][0],
                    vale=self._vale_coche(self.coche, c["clase"]), visto=visto,
                    tabla=sorted(([n, x] for n, x in c["puntos"].items()), key=lambda x: (-x[1], x[0] != "Tú")))

    def _vista_temporada(self) -> dict:
        e, h = self.e["temporada"], self.e["historia"]
        n, orden = e["n"], list(G.RIVALES)
        eifel = n == len(orden) + 1
        siguiente = {"nombre": "Copa del Eifel" if eifel else f"Temporada {n}", "rival": orden[n - 1] if n <= len(orden) else None,
                     "eifel": eifel, "bloqueada": eifel and self.e["carnet"] < len(R.CARNETS) - 1}
        return {"abierta": self.final, "n": n, "liga": self._vista_competicion("liga"), "copa": self._vista_competicion("copa"),
                "siguiente": siguiente, "estacion": ESTACIONES[e["estacion"]], "asfalto": e["asfalto"], "cupones": e["cupones"],
                "festival": [{"clave": c[0], "nombre": c[1], "clase": CLASES[c[2]][0], "tierra": c[3],
                              "ganada": e["palmares"].get(c[0], 0)} for c in FESTIVAL[e["estacion"]]],
                "palmares": sum(e["palmares"].values()), "eifel": bool(e["palmares"].get("eifel")),
                "rivales": [dict(nombre=k, quien=v["quien"], **h["rivales"].get(k, {"tu": 0, "el": 0})) for k, v in G.RIVALES.items()],
                "coleccion": self._coleccion(), "total": len(CATALOGO),
                "trofeos": [{"nombre": c, "precio": self.precio(c), "especial": self.precio_trofeo(c), "mio": c in self.e["garaje"],
                             "tienda": self.mundo.vende(c)["id"]} for c in TROFEOS],
                "premio": next(({"nivel": k, "eur": v} for k, v in sorted(R.PREMIOS_NIVEL.items()) if k > h["premio"]),
                               {"nivel": max(h["premio"], max(R.PREMIOS_NIVEL)) + 10, "eur": R.PREMIOS_NIVEL[max(R.PREMIOS_NIVEL)]})}
