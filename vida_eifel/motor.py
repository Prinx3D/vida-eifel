"""Motor de la carrera: recibe muestras de telemetría y decide qué ocurre."""
from __future__ import annotations

import math
import random
import threading
import time
from pathlib import Path

from . import reglas as R
from .carreteras import Red, escribir_json, leer_json
from .coches import CATALOGO, POR_NOMBRE, PRECIO_DESCONOCIDO, identificar
from .telemetria import Muestra

G_SUAVIZADO = 0.25      # s
RADIO_PARADA = 25.0


class Aviso(Exception):
    """Acción no permitida; el mensaje se enseña al jugador."""


def medalla(valor, marcas, menor) -> int:
    """0 sin medalla, 1 bronce, 2 plata, 3 oro."""
    return sum((valor <= m) if menor else (valor >= m) for m in marcas)


def estado_nuevo() -> dict:
    return {"v": 1, "dinero": R.DINERO_INICIAL, "xp": 0, "carnet": 0, "pruebas": {}, "garaje": {},
            "vistos": [], "precios": {}, "radares": [], "prox_radar_km": 3.0, "dificultad": "normal",
            "espejo": 0.0, "espejo_manual": 0, "historial": [],
            "stats": {"km": 0.0, "encargos": 0, "fallidos": 0, "ganado": 0, "vmax": 0.0}}


class Motor:
    def __init__(self, carpeta: Path | None = None, semilla=None):
        self.carpeta = Path(carpeta) if carpeta else None
        self.r = random.Random(semilla)
        self.lock = threading.RLock()
        self.e = estado_nuevo()
        self.red = Red()
        if self.carpeta:
            guardado = leer_json(self.carpeta / "carrera.json")
            if guardado:
                self.e.update(guardado)
            self.red = Red.cargar(self.carpeta / "carreteras.json")
        self.m = Muestra()
        self.previa: Muestra | None = None
        self.coche = ""
        self.g = 0.0
        self.rumbo = None           # vector unitario del desplazamiento
        self._ancla = None
        self.ofertas: list[dict] = []
        self.activo: dict | None = None
        self.prueba: dict | None = None
        self.eventos: list[dict] = []
        self._n_evento = 0
        self._n_oferta = 0
        self._litros = 0.0
        self._dano_alquiler = 0.0
        self._t_guardado = time.monotonic()
        self._enfriar_radar: dict[int, float] = {}
        self._reloj = 0.0           # segundos conducidos en esta sesión
        self._t_ruta = -99.0
        self._t_ofertas = -99.0

    # ------------------------------------------------------------ utilidades
    def avisar(self, texto, tipo="info"):
        self._n_evento += 1
        self.eventos = (self.eventos + [{"n": self._n_evento, "texto": texto, "tipo": tipo}])[-20:]

    def cobrar(self, euros, concepto):
        euros = round(euros)
        self.e["dinero"] += euros
        if euros > 0:
            self.e["stats"]["ganado"] += euros
        self.e["historial"] = ([{"eur": euros, "por": concepto}] + self.e["historial"])[:40]

    def precio(self, coche) -> int:
        fijo = self.e["precios"].get(coche)
        return fijo or POR_NOMBRE.get(coche, {}).get("precio", PRECIO_DESCONOCIDO)

    @property
    def nivel(self):
        return int(math.sqrt(self.e["xp"] / 100)) + 1

    def permitido(self, coche) -> bool:
        tope = R.CARNETS[self.e["carnet"]]["tope"]
        return coche in self.e["garaje"] or tope is None or self.precio(coche) <= tope

    def coste_reparacion(self, coche, dano) -> int:
        if dano < 1:
            return 0
        p = self.precio(coche)
        return round(max(40, min(p * 0.5, p * dano / 6000)))

    def valor_venta(self, coche) -> int:
        c = self.e["garaje"][coche]
        base = c["pagado"] * max(0.35, 0.85 - c["km"] * 0.0001)
        return max(0, round(base - self.coste_reparacion(coche, c["dano"])))

    # ------------------------------------------------------------ bucle
    def tick(self, m: Muestra, dt: float):
        with self.lock:
            self.m = m
            if not m.vivo or m.online:
                self.previa = None
                self.red.cortar()
                return
            dt = max(1e-3, min(dt, 0.5))
            self._reloj += dt
            coche = identificar(m.coche)
            if coche != self.coche:
                self._cambio_coche(coche)
            p = self.previa
            self.previa = m
            if p is None:
                return
            paso = math.hypot(m.x - p.x, m.z - p.z)
            if paso > 40 + m.kmh / 3.6 * dt * 4:
                self._teletransporte()
                return
            self.g += (math.hypot(m.g_lat, m.g_lon) - self.g) * min(1, dt / G_SUAVIZADO)
            avance = m.kmh / 3.6 * dt
            self._orientar(m)
            dano = max(0.0, m.dano - p.dano)
            dano = dano if dano > 1.0 else 0.0
            self._desgaste(p, m, avance, dano)
            nuevos = self.red.registrar(m.x, m.z, m.alt, m.kmh)
            if nuevos:
                self._explorar(nuevos)
            self._radares(m)
            if self.prueba:
                self._tick_prueba(m, dt, avance, dano)
            if self.activo:
                self._tick_encargo(m, dt, dano)
            elif not self.ofertas and self._reloj - self._t_ofertas > 5:
                self._generar_ofertas()
            if time.monotonic() - self._t_guardado > 30:
                self.guardar()

    def _cambio_coche(self, coche):
        if self.activo:
            self._fallar("Has cambiado de coche")
        self.prueba = None
        self._franquicia()
        self.coche = coche
        self.ofertas = []
        self.previa = None
        if coche not in self.e["vistos"]:
            self.e["vistos"].append(coche)
        if coche in self.e["garaje"]:
            self.avisar(f"Conduces tu {coche}")
        elif self.permitido(coche):
            self.avisar(f"{coche} de alquiler: cobras el {R.FACTOR_ALQUILER:.0%} de cada encargo")
        else:
            self.avisar(f"Tu carnet no cubre el {coche}: no puedes trabajar con él", "mal")

    def _teletransporte(self):
        self.red.cortar()
        self._ancla = None
        self.rumbo = None
        self.ofertas = []
        self.prueba = None
        if self.activo:
            self._fallar("Te has teletransportado")

    def _orientar(self, m):
        """Rumbo por desplazamiento, y detección de si el mapa del juego está en espejo."""
        if self._ancla is None:
            self._ancla = (m.x, m.z)
            return
        dx, dz = m.x - self._ancla[0], m.z - self._ancla[1]
        d = math.hypot(dx, dz)
        if d < 3:
            return
        nuevo = (dx / d, dz / d)
        if self.rumbo and m.kmh > 20 and abs(m.volante) > 0.03:
            giro = self.rumbo[0] * nuevo[1] - self.rumbo[1] * nuevo[0]
            if 0.004 < abs(giro) < 0.5:
                voto = math.copysign(1, giro * m.volante)
                self.e["espejo"] = max(-200, min(200, self.e["espejo"] + voto))
        self.rumbo = nuevo
        self._ancla = (m.x, m.z)

    @property
    def signo(self) -> int:
        """+1 si x-derecha / z-abajo dibuja el mapa correcto; -1 si hay que voltearlo."""
        base = 1 if self.e["espejo"] >= 0 else -1
        return -base if self.e["espejo_manual"] else base

    def _desgaste(self, p, m, avance, dano):
        s = self.e["stats"]
        s["km"] += avance / 1000
        s["vmax"] = max(s["vmax"], round(m.kmh, 1))
        gasto = p.combustible - m.combustible
        if 0 < gasto < 1:
            self._litros += gasto
            if self._litros >= 2:
                self.cobrar(-self._litros * R.PRECIO_LITRO, "Combustible")
                self._litros = 0.0
        propio = self.e["garaje"].get(self.coche)
        if propio:
            propio["km"] += avance / 1000
            propio["dano"] += dano
        else:
            self._dano_alquiler += dano
            # Se factura al parar, para cobrar un accidente y no cada chapa que toca.
            if m.kmh < 5:
                self._franquicia()

    def _franquicia(self):
        if not self._dano_alquiler:
            return
        coste = self.coste_reparacion(self.coche, self._dano_alquiler) * R.FRANQUICIA_ALQUILER
        self._dano_alquiler = 0.0
        self.cobrar(-coste, "Franquicia del alquiler")
        self.avisar(f"Golpe en el alquiler: pagas {coste:.0f} € de franquicia", "mal")

    def _explorar(self, metros):
        antes = self.red.km - metros / 1000
        self.e["xp"] += R.EXPLORAR_XP_KM * metros / 1000
        if int(antes) != int(self.red.km):
            self.cobrar(R.EXPLORAR_EUR_KM, "Exploración")
            self.avisar(f"{int(self.red.km)} km de carretera descubiertos (+{R.EXPLORAR_EUR_KM} €)", "bien")
        if self.red.km >= self.e["prox_radar_km"]:
            self.e["prox_radar_km"] += 4.0
            self._crear_radar()

    # ------------------------------------------------------------ radares
    def _crear_radar(self):
        usados = [self.red.nudos[r["nudo"]] for r in self.e["radares"]]
        cand = [i for i, n in enumerate(self.red.nudos)
                if n[3] >= 60 and all(math.dist(n[:2], u[:2]) > 600 for u in usados)]
        if not cand:
            return
        i = self.r.choice(cand)
        v = self.red.nudos[i][3]
        marcas = [round(v), round(v + min(v * 0.12, 20)), round(v + min(v * 0.25, 40))]
        self.e["radares"].append({"nudo": i, "marcas": marcas, "medalla": 0, "mejor": 0})
        self.avisar("Nuevo reto de velocidad en el mapa", "bien")

    def _radares(self, m):
        for k, r in enumerate(self.e["radares"]):
            n = self.red.nudos[r["nudo"]]
            if math.hypot(n[0] - m.x, n[1] - m.z) > 14 or abs(n[2] - m.alt) > 5:
                continue
            if self._reloj < self._enfriar_radar.get(k, 0):
                continue
            self._enfriar_radar[k] = self._reloj + 20
            r["mejor"] = max(r["mejor"], round(m.kmh))
            med = medalla(m.kmh, r["marcas"], False)
            if med > r["medalla"]:
                premio = sum(R.PREMIO_RADAR[r["medalla"]:med])
                r["medalla"] = med
                self.e["xp"] += 30 * med
                self.cobrar(premio, "Reto de velocidad")
                self.avisar(f"Radar a {m.kmh:.0f} km/h: {R.MEDALLAS[med - 1]} (+{premio} €)", "bien")
            elif med < 3:
                self.avisar(f"Radar: {m.kmh:.0f} km/h. Siguiente medalla a {r['marcas'][med]}")

    # ------------------------------------------------------------ encargos
    def _tiempo_estimado(self, ruta) -> float:
        """Segundos según lo más rápido que el jugador ha pasado por cada punto."""
        t = 0.0
        for a, c in zip(ruta, ruta[1:]):
            na, nc = self.red.nudos[a], self.red.nudos[c]
            t += math.dist(na[:2], nc[:2]) / (max(45, min(130, (na[3] + nc[3]) / 2)) / 3.6)
        return t

    def _generar_ofertas(self):
        self.ofertas = []
        self._t_ofertas = self._reloj
        if self.red.km < R.KM_PARA_ENCARGOS or not self.permitido(self.coche):
            return
        aqui = self.red.cercano(self.m.x, self.m.z, self.m.alt)
        if aqui is None:
            return
        dist, _ = self.red.distancias(aqui, 6000)
        cerca = [i for i, d in dist.items() if 150 < d < 2500]
        precio = self.precio(self.coche)
        tipos = [t for t, d in R.ENCARGOS.items()
                 if self.e["carnet"] >= d["carnet"] and precio >= d.get("precio_min", 0)]
        if not cerca:
            return
        for _ in range(4):
            tipo = self.r.choice(tipos)
            d = R.ENCARGOS[tipo]
            origen = self.r.choice(cerca)
            lejos, prev = self.red.distancias(origen, 9000)
            fines = [i for i, x in lejos.items() if x > min(1200, self.red.km * 350)]
            if not fines:
                continue
            fin = self.r.choice(fines)
            ruta = [fin]
            while ruta[-1] != origen:
                ruta.append(prev[ruta[-1]])
            ruta.reverse()
            km = self.red.longitud(ruta) / 1000
            est = self._tiempo_estimado(ruta)
            self._n_oferta += 1
            o = {"id": self._n_oferta, "tipo": tipo, "nombre": d["nombre"], "texto": self.r.choice(d["textos"]),
                 "origen": origen, "destino": fin, "km": round(km, 1), "a_recogida": round(dist[origen] / 1000, 1),
                 "pago": round(self._multiplicador() * (d["base"] + d["km"] * km)),
                 "limite": round(est * d["prisa"] + 20)}
            if tipo == "crono":
                o["marcas"] = [round(est * k, 1) for k in (1.3, 1.15, 1.03)]
            self.ofertas.append(o)

    def _multiplicador(self):
        alq = 1.0 if self.coche in self.e["garaje"] else R.FACTOR_ALQUILER
        return alq * R.DIFICULTAD[self.e["dificultad"]] * (1 + 0.02 * (self.nivel - 1))

    def _objetivo(self):
        a = self.activo
        return a["origen"] if a["fase"] == "recogida" else a["destino"]

    def _trazar(self):
        aqui = self.red.cercano(self.m.x, self.m.z, self.m.alt, 80)
        self._t_ruta = self._reloj
        if aqui is not None:
            self.activo["ruta"] = self.red.ruta(aqui, self._objetivo())

    def _tick_encargo(self, m, dt, dano):
        a = self.activo
        d = R.ENCARGOS[a["tipo"]]
        n = self.red.nudos[self._objetivo()]
        dist = math.hypot(n[0] - m.x, n[1] - m.z)
        a["dist"] = dist
        if self._reloj - self._t_ruta > 4 and self._fuera_de_ruta(m):
            self._trazar()
        parado = dist < RADIO_PARADA and m.kmh < 5
        a["parado"] = a["parado"] + dt if parado else 0.0
        if a["fase"] == "recogida":
            if a["parado"] > 1:
                a.update(fase="entrega", t=0.0, parado=0.0, armado=False)
                self._trazar()
                self.avisar("¡Listo! El tiempo empieza al arrancar" if a["tipo"] == "crono" else "Recogido. ¡En marcha!")
            return
        if not a["armado"]:         # el reloj no corre hasta que el coche se mueve
            if m.kmh < 3:
                return
            a["armado"] = True
        a["t"] += dt
        if d["g"] is not None:
            exceso = self.g - d["g"]
            if a["tipo"] == "adrenalina":
                a["sat"] += (4.0 if exceso > 0 else -0.35) * dt
            elif exceso > 0:
                a["sat"] -= (6 + 40 * exceso) * dt
        if dano:
            a["sat"] -= 8 + dano * 0.2
            a["golpes"] += 1
        a["sat"] = max(0.0, min(100.0, a["sat"]))
        if a["sat"] <= 0:
            self._fallar("El cliente se ha bajado" if a["tipo"] in ("taxi", "prisa", "adrenalina", "vip")
                         else "La carga ha quedado destrozada")
        elif a["t"] > a["limite"] * 1.5:
            self._fallar("Demasiado tarde")
        elif (a["tipo"] == "crono" and dist < 15) or a["parado"] > 1:
            self._completar()

    def _completar(self):
        a = self.activo
        d = R.ENCARGOS[a["tipo"]]
        pago, detalle = a["pago"], ""
        if a["tipo"] == "crono":
            med = medalla(a["t"], a["marcas"], True)
            pago *= R.PREMIO_CRONO[med - 1] * a["sat"] / 100 if med else 0.25
            detalle = f"{a['t']:.1f} s, {R.MEDALLAS[med - 1] if med else 'sin medalla'}"
        else:
            pago *= 0.4 + 0.6 * a["sat"] / 100
            detalle = f"satisfacción {a['sat']:.0f} %"
            if a["t"] > a["limite"]:
                pago *= 0.5
                detalle += ", con retraso"
            elif a["sat"] >= 90:
                pago *= 1.15
                detalle += ", con propina"
        self.e["xp"] += d["xp"]
        self.e["stats"]["encargos"] += 1
        self.cobrar(pago, f"{a['nombre']}: {a['texto']}")
        self.avisar(f"{a['nombre']} completado: +{pago:.0f} € ({detalle})", "bien")
        self.activo = None
        self.ofertas = []
        self.guardar()

    def _fallar(self, motivo):
        self.avisar(f"{self.activo['nombre']} fallido: {motivo.lower()}", "mal")
        self.e["stats"]["fallidos"] += 1
        self.activo = None
        self.ofertas = []

    # ------------------------------------------------------------ guiado
    def _indice_ruta(self, m):
        ruta = self.activo.get("ruta") or []
        if not ruta:
            return None, 1e9
        i = min(range(len(ruta)), key=lambda k: math.dist(self.red.nudos[ruta[k]][:2], (m.x, m.z)))
        return i, math.dist(self.red.nudos[ruta[i]][:2], (m.x, m.z))

    def _fuera_de_ruta(self, m):
        return self._indice_ruta(m)[1] > 60

    def _guia(self):
        """Metros que faltan y ángulo en grados al punto ~90 m por delante (+ = derecha)."""
        i, _ = self._indice_ruta(self.m)
        n = self.red.nudos[self._objetivo()]
        if i is None:
            punto, resto = n, math.hypot(n[0] - self.m.x, n[1] - self.m.z)
        else:
            ruta = self.activo["ruta"][i:]
            resto, k, suma = self.red.longitud(ruta), 0, 0.0
            while k + 1 < len(ruta) and suma < 90:
                suma += math.dist(self.red.nudos[ruta[k]][:2], self.red.nudos[ruta[k + 1]][:2])
                k += 1
            punto = self.red.nudos[ruta[k]]
        ang = None
        if self.rumbo:
            vx, vz = punto[0] - self.m.x, punto[1] - self.m.z
            hx, hz = self.rumbo
            ang = round(math.degrees(math.atan2(hx * vz - hz * vx, hx * vx + hz * vz)) * self.signo)
        return round(resto), ang

    # ------------------------------------------------------------ pruebas de carnet
    def _tick_prueba(self, m, dt, avance, dano):
        p = self.prueba
        d = next(x for x in R.PRUEBAS if x["id"] == p["id"])
        t = d["tipo"]
        if dano:
            return self._fin_prueba(d, None, "te has dado un golpe")
        if t == "acel":
            if m.kmh < 1:
                p.update(listo=True, t=0.0)
            elif p.get("listo"):
                p["t"] += dt
                p["valor"] = p["t"]
                if m.kmh >= d["v"]:
                    return self._fin_prueba(d, p["t"])
                if p["t"] > 60:
                    return self._fin_prueba(d, None, "se acabó el tiempo")
            p["guia"] = f"Acelera hasta {d['v']} km/h" if p.get("listo") else "Para el coche por completo"
        elif t == "frenada":
            if m.kmh > d["v"]:
                p.update(listo=True, m=None)
                p["guia"] = "¡Frena a fondo!"
            elif not p.get("listo"):
                p["guia"] = f"Supera los {d['v']} km/h"
            elif p.get("m") is None:
                # Solo cuenta si cruza la velocidad frenando.
                if m.freno > 0.2:
                    p["m"] = avance
                else:
                    p["listo"] = False
            else:
                p["m"] += avance
                p["valor"] = p["m"]
                if m.kmh < 1:
                    return self._fin_prueba(d, p["m"])
                if m.freno < 0.05 and m.kmh > 10:
                    p.update(listo=False, m=None)
        elif t == "constante":
            desv = abs(m.kmh - d["v"])
            if desv > 8:
                p.update(t=0.0, suma=0.0)
                p["guia"] = f"Ponte a {d['v']} km/h"
            else:
                p["t"] += dt
                p["suma"] = p.get("suma", 0.0) + desv * dt
                p["valor"] = p["suma"] / p["t"]
                p["guia"] = f"Aguanta {max(0, d['seg'] - p['t']):.0f} s más"
                if p["t"] >= d["seg"]:
                    return self._fin_prueba(d, p["valor"])
        else:
            if m.kmh < 5 and not p.get("listo"):
                p["guia"] = "Arranca cuando quieras"
                return
            p["listo"] = True
            p["t"] += dt
            p["m"] = (p.get("m") or 0.0) + avance
            p["brusco"] = p.get("brusco", 0.0) + (dt if self.g > 0.4 else 0.0)
            p["valor"] = 100 * p["brusco"] / p["t"] if t == "suave" else p["m"] / p["t"] * 3.6
            p["guia"] = f"Quedan {max(0, d['km'] - p['m'] / 1000):.1f} km"
            if p["m"] >= d["km"] * 1000:
                return self._fin_prueba(d, p["valor"])

    def _fin_prueba(self, d, valor, motivo=""):
        self.prueba = None
        if valor is None:
            self.avisar(f"{d['titulo']}: no superada, {motivo}", "mal")
            return
        med = medalla(valor, d["marcas"], d["menor"])
        previa = self.e["pruebas"].get(d["id"], {"medalla": 0, "valor": None})
        mejor = previa["valor"] is None or (valor < previa["valor"]) == d["menor"]
        self.e["pruebas"][d["id"]] = {"medalla": max(med, previa["medalla"]),
                                      "valor": round(valor, 1) if mejor else previa["valor"]}
        texto = f"{d['titulo']}: {valor:.1f} {d['unidad']}, {R.MEDALLAS[med - 1] if med else 'sin medalla'}"
        if med > previa["medalla"]:
            premio = sum(R.PREMIO_PRUEBA[previa["medalla"]:med]) * d["carnet"]
            self.cobrar(premio, f"Prueba: {d['titulo']}")
            self.e["xp"] += 60 * med
            texto += f" (+{premio} €)"
        self.avisar(texto, "bien" if med else "mal")
        n = self.e["carnet"] + 1
        while n < len(R.CARNETS) and all(self.e["pruebas"].get(p["id"], {}).get("medalla")
                                         for p in R.PRUEBAS if p["carnet"] == n):
            self.e["carnet"] = n
            self.avisar(f"¡Has conseguido: {R.CARNETS[n]['nombre']}!", "bien")
            self.ofertas = []
            n += 1
        self.guardar()

    # ------------------------------------------------------------ acciones del jugador
    def accion(self, nombre: str, datos: dict):
        metodo = getattr(self, "hacer_" + nombre, None)
        if metodo is None:
            raise Aviso("Acción desconocida")
        with self.lock:
            metodo(**datos)
            self.guardar()

    def hacer_aceptar(self, id):
        if self.activo:
            raise Aviso("Ya tienes un encargo en marcha")
        if self.prueba:
            raise Aviso("Termina antes la prueba de carnet")
        o = next((o for o in self.ofertas if o["id"] == id), None)
        if not o:
            raise Aviso("Ese encargo ya no está disponible")
        propio = self.e["garaje"].get(self.coche)
        if propio and propio["dano"] > R.DANO_MAXIMO_CLIENTE:
            raise Aviso("Nadie se fía de un coche tan golpeado: pásate por el taller")
        self.activo = dict(o, fase="recogida", t=0.0, sat=50.0 if o["tipo"] == "adrenalina" else 100.0,
                           golpes=0, parado=0.0, armado=False, ruta=[], dist=0.0)
        self._trazar()
        self.avisar(f"Encargo aceptado: {o['texto']}")

    def hacer_abandonar(self):
        if self.activo:
            self._fallar("Lo has abandonado")
        self.prueba = None

    def hacer_renovar(self):
        if not self.activo:
            self._generar_ofertas()

    def hacer_prueba(self, id):
        d = next((p for p in R.PRUEBAS if p["id"] == id), None)
        if not d:
            raise Aviso("Prueba desconocida")
        if self.activo:
            raise Aviso("Termina antes el encargo")
        if d["carnet"] > self.e["carnet"] + 1:
            raise Aviso("Aún no tienes acceso a este carnet")
        if not self.m.vivo or self.m.online:
            raise Aviso("Entra en el free roam de un jugador para empezar la prueba")
        self.prueba = {"id": id, "t": 0.0, "valor": None, "guia": ""}

    def hacer_comprar(self, coche):
        if coche not in POR_NOMBRE and coche not in self.e["vistos"]:
            raise Aviso("Coche desconocido")
        if coche in self.e["garaje"]:
            raise Aviso("Ya es tuyo")
        if not self.permitido(coche):
            raise Aviso("Necesitas un carnet superior")
        precio = self.precio(coche)
        if self.e["dinero"] < precio:
            raise Aviso(f"Te faltan {precio - self.e['dinero']} €")
        self.cobrar(-precio, f"Compra: {coche}")
        self.e["garaje"][coche] = {"km": 0.0, "dano": 0.0, "pagado": precio}
        self.avisar(f"¡{coche} es tuyo!", "bien")
        if not self.activo:
            self.ofertas = []

    def hacer_vender(self, coche):
        if coche not in self.e["garaje"]:
            raise Aviso("No tienes ese coche")
        if self.activo and coche == self.coche:
            raise Aviso("Termina antes el encargo")
        valor = self.valor_venta(coche)
        del self.e["garaje"][coche]
        self.cobrar(valor, f"Venta: {coche}")
        self.avisar(f"{coche} vendido por {valor} €")
        self.ofertas = []

    def hacer_reparar(self, coche):
        c = self.e["garaje"].get(coche)
        if not c:
            raise Aviso("No tienes ese coche")
        coste = self.coste_reparacion(coche, c["dano"])
        if coste > self.e["dinero"]:
            raise Aviso(f"La reparación cuesta {coste} €")
        self.cobrar(-coste, f"Taller: {coche}")
        c["dano"] = 0.0

    def hacer_precio(self, coche, euros):
        """Para coches que no están en el catálogo (mods o novedades)."""
        if coche in POR_NOMBRE or coche not in self.e["vistos"]:
            raise Aviso("Solo se puede cambiar el precio de coches fuera del catálogo")
        self.e["precios"][coche] = max(1000, min(50_000_000, int(euros)))

    def hacer_dificultad(self, valor):
        if valor not in R.DIFICULTAD:
            raise Aviso("Dificultad desconocida")
        self.e["dificultad"] = valor
        self.ofertas = []

    def hacer_espejo(self):
        self.e["espejo_manual"] ^= 1

    # ------------------------------------------------------------ salida
    def guardar(self):
        self._t_guardado = time.monotonic()
        if self.carpeta:
            escribir_json(self.carpeta / "carrera.json", self.e)
            self.red.guardar(self.carpeta / "carreteras.json")

    def vista(self) -> dict:
        """Todo lo que necesitan la web y el panel superpuesto."""
        with self.lock:
            m, e = self.m, self.e
            encargo = None
            if self.activo:
                a = self.activo
                resto, ang = self._guia()
                encargo = {k: a.get(k) for k in ("nombre", "texto", "tipo", "fase", "t", "limite", "sat", "pago",
                                                 "marcas", "golpes", "ruta")}
                encargo.update(resto=resto, angulo=ang, objetivo=self.red.nudos[self._objetivo()][:2])
            prueba = None
            if self.prueba:
                d = next(p for p in R.PRUEBAS if p["id"] == self.prueba["id"])
                prueba = {"titulo": d["titulo"], "unidad": d["unidad"], "marcas": d["marcas"],
                          "valor": self.prueba["valor"], "guia": self.prueba["guia"]}
            nombres = [c["nombre"] for c in CATALOGO] + [v for v in e["vistos"] if v not in POR_NOMBRE]
            coches = [{"nombre": n, "precio": self.precio(n), "permitido": self.permitido(n),
                       "catalogo": n in POR_NOMBRE} for n in sorted(nombres, key=self.precio)]
            garaje = [{"nombre": n, "km": round(c["km"], 1), "dano": round(c["dano"]),
                       "taller": self.coste_reparacion(n, c["dano"]), "venta": self.valor_venta(n)}
                      for n, c in e["garaje"].items()]
            return {
                "vivo": m.vivo, "online": m.online, "coche": self.coche, "propio": self.coche in e["garaje"],
                "permitido": bool(self.coche) and self.permitido(self.coche), "kmh": round(m.kmh),
                "x": round(m.x, 1), "z": round(m.z, 1), "rumbo": self.rumbo, "signo": self.signo, "hora": m.hora,
                "dinero": e["dinero"], "nivel": self.nivel, "xp": round(e["xp"]),
                "xp_nivel": [100 * (self.nivel - 1) ** 2, 100 * self.nivel ** 2],
                "carnet": e["carnet"], "carnets": R.CARNETS, "dificultad": e["dificultad"],
                "km_red": round(self.red.km, 2), "km_min": R.KM_PARA_ENCARGOS,
                "ofertas": [dict(o, punto=self.red.nudos[o["origen"]][:2]) for o in self.ofertas],
                "encargo": encargo, "prueba": prueba,
                "pruebas": [dict(p, logro=e["pruebas"].get(p["id"])) for p in R.PRUEBAS],
                "radares": [dict(r, punto=self.red.nudos[r["nudo"]][:2]) for r in e["radares"]],
                "coches": coches, "garaje": garaje, "stats": e["stats"], "historial": e["historial"],
                "eventos": self.eventos,
            }

    def mapa(self, desde: int) -> dict:
        """Nudos nuevos desde un índice; las aristas de los nudos recientes van siempre."""
        with self.lock:
            total = len(self.red.nudos)
            desde = max(0, min(desde, total))
            return {"desde": desde, "total": total, "nudos": [n[:2] for n in self.red.nudos[desde:]],
                    "aristas": [[a, c] for a in range(total) for c in self.red.aristas[a]
                                if a >= desde or c >= desde]}
