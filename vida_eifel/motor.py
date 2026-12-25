"""Motor de la carrera: recibe muestras de telemetría y decide qué ocurre."""
from __future__ import annotations

import math
import random
import threading
import time
from pathlib import Path

from . import reglas as R
from .carreteras import Red, escribir_json, leer_json
from .aviso import Aviso
from .calle import Calle
from .capitulos import Capitulos
from .coches import CATALOGO, POR_NOMBRE, PRECIO_DESCONOCIDO, identificar
from .historia import INICIO, Historia, historia_antigua, historia_nueva
from .mercado import Mercado
from .mundo import eifel
from .rally import Rally
from .taller import Taller, ruedas_nuevas
from .telemetria import Muestra
from .temporadas import Temporadas, temporada_nueva
from .trafico import Trafico

G_SUAVIZADO = 0.25      # s
RADIO_PARADA = 25.0


def medalla(valor, marcas, menor) -> int:
    """0 sin medalla, 1 bronce, 2 plata, 3 oro."""
    return sum((valor <= m) if menor else (valor >= m) for m in marcas)


def vida(coche) -> int:
    """Dibujo que les queda a las ruedas, en %. La partida guarda lo contrario: el desgaste."""
    return max(0, 100 - round(coche["ruedas"]["uso"]))


def estado_nuevo() -> dict:
    return {"v": 1, "dinero": R.DINERO_INICIAL, "xp": 0, "carnet": 0, "pruebas": {}, "garaje": {},
            "vistos": [], "precios": {}, "radares": [], "prox_radar_km": 3.0, "dificultad": "normal",
            "espejo": 0.0, "espejo_manual": 0, "historial": [],
            "mapa": {"ok": False, "fallo": False, "bien": 0, "total": 0}, "libre": 0,
            "multas": [], "rally": {}, "tramos": [], "ritmo": 1.0, "historia": historia_nueva(),
            "temporada": temporada_nueva(),
            "puntos": {"n": R.PUNTOS, "km": 0.0, "curso": None, "retirado": False}, "busca": 0, "media": {}, "pausa": 0,
            "ocasion": {"semana": "", "km": 0.0, "n": 0, "lista": []}, "seguros": {},
            "garajes": {"base": R.PLAZAS, "mios": []}, "graneros": {"pistas": [], "hallados": {}},
            "stats": {"km": 0.0, "encargos": 0, "fallidos": 0, "ganado": 0, "vmax": 0.0}}


class Motor(Trafico, Calle, Taller, Mercado, Rally, Historia, Capitulos, Temporadas):
    _estado_nuevo = staticmethod(estado_nuevo)

    def __init__(self, carpeta: Path | None = None, semilla=None):
        self.carpeta = Path(carpeta) if carpeta else None
        self.r = random.Random(semilla)
        self.lock = threading.RLock()
        self.e = estado_nuevo()
        self.red = Red()
        if self.carpeta:
            guardado = leer_json(self.carpeta / "carrera.json")
            if guardado:
                self.e.update({"historia": historia_antigua(guardado.get("garaje"))}, **guardado)
                if "garajes" not in guardado:       # quien ya tenía más coches que plazas no los pierde
                    self.e["garajes"]["base"] = max(R.PLAZAS, len(self.e["garaje"]))
            for c in self.e["garaje"].values():
                c.setdefault("ruedas", ruedas_nuevas())     # partidas de la 0.1
            self.red = Red.cargar(self.carpeta / "carreteras.json")
        self.mundo = eifel()
        self.m = Muestra()
        self.u: Muestra | None = None   # última muestra conduciendo: sirve también en pausa
        self.guia: dict | None = None
        self.cambios = 0
        self.modo_libre = True          # lo dice la página del juego: en las sesiones de circuito no hay carrera
        self.en_garaje = False          # la petición en curso viene del garaje del juego
        self._parada: str | None = None     # parada de taxis en la que está
        self.al_diagnosticar = None     # lo pone el programa: graba telemetría cruda
        self._m_mapa = 0.0
        # Las carreteras van en otro fichero: si se pierde, se caen sus retos, no la carrera.
        self.e["radares"] = [r for r in self.e["radares"] if r["nudo"] < len(self.red.nudos)]
        self._iniciar_trafico()
        self._iniciar_calle()
        self._iniciar_mercado()
        self._iniciar_rally()
        self._iniciar_capitulos()
        self.previa: Muestra | None = None
        self._antes_pausa: Muestra | None = None     # dónde estaba al parar la carrera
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
        self._pillado("Identificado por la matrícula")     # si cerró el juego huyendo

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

    # ------------------------------------------------------------ pausa
    @property
    def pausa(self) -> str | None:
        """Por qué no cuenta nada de lo que hace el jugador, o None si la carrera está en marcha."""
        if not self.modo_libre:
            return "modo"
        if self.e["historia"]["paso"] == INICIO:
            return "inicio"
        return "jugador" if self.e["pausa"] else None

    def atender(self, m: Muestra, dt: float):
        """Entrada del programa: en pausa solo se anota dónde está el coche."""
        with self.lock:
            if not self.pausa:
                a = self._antes_pausa
                if a and m.vivo and not m.online:
                    self._antes_pausa = None
                    if math.hypot(m.x - a.x, m.z - a.z) > 100:      # la pausa no sirve para llegar sin conducir
                        self._teletransporte()
                return self.tick(m, dt)
            self._antes_pausa = self._antes_pausa or self.u
            self.m = m
            if m.vivo and not m.online:
                self.u = m
            self.previa = self._ancla = self.rumbo = None
            self.red.cortar()

    def hacer_pausa(self):
        if not self.e["pausa"] and (self.busca or self.control):
            raise Aviso("Ahora no: tienes a la policía encima")
        self.e["pausa"] ^= 1

    def hacer_modo(self, libre):
        self.modo_libre = bool(libre)

    # ------------------------------------------------------------ bucle
    def tick(self, m: Muestra, dt: float):
        with self.lock:
            self.m = m
            if not m.vivo or m.online:
                self.previa = None
                self.red.cortar()
                return
            self.u = m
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
            self._comprobar_mapa(m, avance)
            self._desgaste(p, m, avance, dano)
            nuevos = self.red.registrar(m.x, m.z, m.alt, m.kmh)
            if nuevos:
                self._explorar(nuevos)
            self._radares(m)
            self._trafico(m, dt)
            self._calle(m, avance, dt, dano)
            self._mercado(m)
            self._seguir_guia(m)
            if self.grabando:
                self._grabar(m)
            if self.rally:
                self._tick_rally(m, dt, dano)
            if self.prueba:
                self._tick_prueba(m, dt, avance, dano)
            if self.activo:
                self._tick_encargo(m, dt, dano)
            elif self.rally:
                pass
            else:
                self._parada_taxis()
                if not self.ofertas and self._reloj - self._t_ofertas > 5:
                    self._generar_ofertas()
            self._tick_capitulos(m)
            self._avanzar_historia()
            if time.monotonic() - self._t_guardado > 30:
                self.guardar()

    def _cambio_coche(self, coche):
        if self.activo:
            self._fallar("Has cambiado de coche")
        if self.rally:
            self.avisar(f"{self.rally['nombre']}: retirado", "mal")
            self._fin_rally()
        self.prueba = self.zona = None
        self._pillado("Abandonar el coche en plena huida")
        self._franquicia()
        self.coche = coche
        self.ofertas = []
        self.previa = None
        if coche not in self.e["vistos"]:
            self.e["vistos"].append(coche)
        if coche in self.e["garaje"]:
            self.avisar(f"Conduces tu {coche}")
        elif self.e["historia"]["paso"] == INICIO:
            pass                    # todavía no hay carrera: sobra hablarle de alquileres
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
        self.control = self.grabando = self.zona = None
        self._pillado("Identificado por la matrícula")
        self._t_patrullas = -1e9
        if self.activo:
            self._fallar("Te has teletransportado")
        if self.rally and self.rally["fase"] != "ir":
            self.avisar("Retirado: te has teletransportado", "mal")
            self._fin_rally()

    def _comprobar_mapa(self, m, avance):
        """El mapa de serie solo se usa si el coche circula de verdad por sus carreteras."""
        q = self.e["mapa"]
        self._m_mapa += avance
        if q["ok"] or self._m_mapa < 12:
            return
        self._m_mapa = 0.0
        q["total"] += 1
        q["bien"] += self.mundo.en_calzada(m.x, m.z)
        if q["total"] >= 60 and q["bien"] / q["total"] > 0.55:
            q.update(ok=True, fallo=False)
            self.ofertas = []
            self.avisar("Situado en el mapa: talleres, concesionarios, radares y rallys activos", "bien")
        elif q["total"] >= 250:
            # Un circuito no está en el mapa: se vuelve a contar, y mientras no se bloquea nada.
            if not q["fallo"]:
                self.avisar("El mapa no coincide con esta zona: de momento, servicios en cualquier sitio")
            q.update(total=0, bien=0, fallo=True)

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
        self._embargar()
        s["vmax"] = max(s["vmax"], round(m.kmh, 1))
        gasto = p.combustible - m.combustible
        propio = self.e["garaje"].get(self.coche)
        if propio and 0 < gasto < 1:
            self._quemar(propio, gasto)
        elif 0 < gasto < 1:         # los de alquiler se cobran según gastan
            self._litros += gasto
            if self._litros >= 2:
                self.cobrar(-self._litros * R.PRECIO_LITRO, "Combustible")
                self._litros = 0.0
        if propio:
            propio["km"] += avance / 1000
            propio["dano"] += dano
            self._gastar_ruedas(propio, m, avance)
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
        cada = R.EXPLORAR_CADA_KM
        if int(antes / cada) != int(self.red.km / cada):
            self.cobrar(R.EXPLORAR_EUR_KM * cada, "Exploración")
            self.avisar(f"{int(self.red.km)} km de carretera descubiertos (+{R.EXPLORAR_EUR_KM * cada} €)", "bien")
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
                self.avisar(f"Reto a {m.kmh:.0f} km/h: {R.MEDALLAS[med - 1]} (+{premio} €)", "bien")
            elif med < 3:
                self.avisar(f"Reto: {m.kmh:.0f} km/h. Siguiente medalla a {r['marcas'][med]}")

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
        if self.e["mapa"]["ok"]:
            self._ofertas_taxi()
            return self._ofertas_mapa(5 - len(self.ofertas))
        # Sin lugares con nombre no hay encargos, salvo que el mapa no sirva y sea esto o nada.
        if not self.e["mapa"]["fallo"] or self.red.km < R.KM_PARA_ENCARGOS or not self.permitido(self.coche):
            return
        aqui = self.red.cercano(self.m.x, self.m.z, self.m.alt)
        if aqui is None:
            return
        dist, _ = self.red.distancias(aqui, 6000)
        cerca = [i for i, d in dist.items() if 150 < d < 2500]
        tipos = self._tipos()
        if not cerca:
            return
        for _ in range(4):
            tipo = self.r.choice(tipos)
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
            self._ofertar(tipo, origen, fin, self.red.longitud(ruta) / 1000, dist[origen],
                          self._tiempo_estimado(ruta), False)

    def _tipos(self):
        precio, propio = self.precio(self.coche), self.e["garaje"].get(self.coche)
        return [t for t, d in R.ENCARGOS.items()
                if self.e["carnet"] >= d["carnet"] and precio >= d.get("precio_min", 0)
                and not (self.sin_pasajeros and t in R.CON_PASAJEROS)
                and (not propio or "ruedas" not in d or propio["ruedas"]["tipo"] in d["ruedas"])]

    # ---- paradas de taxi: los puntos de encuentro del mapa
    def _parada_taxis(self):
        s = self.sitio("taxi")
        id = s and s["id"]
        if id == self._parada:
            return
        self._parada = id
        self._generar_ofertas()
        if s and any(o.get("parada") for o in self.ofertas):
            self.avisar(f"Parada de taxis de {s['nombre']}: hay clientes esperando en Encargos", "bien")

    def _ofertas_taxi(self):
        """En una parada siempre hay viajes, y los normales no piden carnet."""
        a = self.sitio("taxi")
        if not a or self.sin_pasajeros or not self.permitido(self.coche):
            return
        tipos = [t for t in self._tipos() if t in R.CON_PASAJEROS and t != "taxi"]
        for tipo in ["taxi", "taxi", self.r.choice(tipos or ["taxi"])]:
            self._ofrecer(tipo, a, 0.0)
        for o in self.ofertas:
            o["parada"] = a["nombre"]

    def _ofrecer(self, tipo, a, hasta):
        """Añade un encargo desde un lugar a otro elegido al azar."""
        lejos, prev = self.mundo.red.distancias(a["nudo"], 14000)
        fines = [s for s in self.mundo.sitios if lejos.get(s["nudo"], 0) > 1800]
        if not fines:
            return
        b = self.r.choice(fines)
        ruta = [b["nudo"]]
        while ruta[-1] != a["nudo"]:
            ruta.append(prev[ruta[-1]])
        ruta.reverse()
        self._ofertar(tipo, a["nudo"], b["nudo"], self.mundo.metros(ruta) / 1000, hasta, self.mundo.segundos(ruta), True,
                      f"De {self._donde(a)} a {self._donde(b)}", a["id"], b["id"])

    @staticmethod
    def _donde(s) -> str:
        """Nombre del lugar, con el pueblo si no lo lleva ya."""
        return s["nombre"] if s["pueblo"] in s["nombre"] else f"{s['nombre']} ({s['pueblo']})"

    def _ofertas_mapa(self, n):
        """Encargos entre lugares con nombre, con tiempos que respetan los límites."""
        if not self.permitido(self.coche):
            return
        red, sitios = self.mundo.red, self.mundo.sitios
        aqui = red.cercano(self.m.x, self.m.z, radio=150)
        if aqui is None:
            return
        dist, _ = red.distancias(aqui, 5000)
        cerca = [s for s in sitios if 120 < dist.get(s["nudo"], 0)]
        for tipo in [self.r.choice(self._tipos()) for _ in range(n)] if cerca else ():
            gente = [s for s in cerca if s["tipo"] in ("hotel", "restaurante", "encuentro")]
            a = self.r.choice(gente if gente and tipo in ("taxi", "prisa", "vip", "adrenalina") else cerca)
            self._ofrecer(tipo, a, dist[a["nudo"]])

    def _ofertar(self, tipo, origen, destino, km, hasta, est, base, lugares="", desde=None, hacia=None):
        d = R.ENCARGOS[tipo]
        self._n_oferta += 1
        o = {"id": self._n_oferta, "tipo": tipo, "nombre": d["nombre"], "texto": self.r.choice(d["textos"]),
             "origen": origen, "destino": destino, "km": round(km, 1), "a_recogida": round(hasta / 1000, 1),
             "pago": round(self._multiplicador() * (d["base"] + d["km"] * km)),
             "limite": round(est * d["prisa"] + 20), "base": base, "lugares": lugares, "desde": desde, "hacia": hacia}
        if tipo == "crono":
            o["marcas"] = [round(est * k, 1) for k in (1.3, 1.15, 1.03)]
        self.ofertas.append(o)

    def _multiplicador(self):
        alq = 1.0 if self.coche in self.e["garaje"] else R.FACTOR_ALQUILER
        return self.ventaja("encargos") * R.PAGO * alq * R.DIFICULTAD[self.e["dificultad"]] * (1 + 0.02 * (self.nivel - 1))

    def _objetivo(self):
        a = self.activo
        return a["origen"] if a["fase"] == "recogida" else a["destino"]

    def _red_de(self, base) -> Red:
        return self.mundo.red if base else self.red

    def _lugar_objetivo(self) -> dict | None:
        """Lugar con nombre al que toca ir; los encargos sin mapa no lo tienen."""
        return self.mundo.por_id.get(self.activo.get("desde" if self.activo["fase"] == "recogida" else "hacia"))

    def _guiar_encargo(self):
        """Hasta el lugar en sí. Las contrarreloj acaban en la carretera, para cruzar la meta lanzado."""
        a, s = self.activo, self._lugar_objetivo()
        al_lugar = s and not (a["tipo"] == "crono" and a["fase"] == "entrega")
        self._fijar_guia((s["x"], s["z"]) if al_lugar else None, self._objetivo(), a["base"])

    def _tick_encargo(self, m, dt, dano):
        a = self.activo
        d = R.ENCARGOS[a["tipo"]]
        n, s = self._red_de(a["base"]).nudos[self._objetivo()], self._lugar_objetivo()
        dist = math.hypot(n[0] - m.x, n[1] - m.z)
        # Vale el recinto entero o la carretera de al lado, por si no se puede entrar.
        a["cerca"] = dist < RADIO_PARADA or bool(s and math.hypot(s["x"] - m.x, s["z"] - m.z) < s["radio"])
        parado = a["cerca"] and m.kmh < 5
        a["parado"] = a["parado"] + dt if parado else 0.0
        if a["fase"] == "recogida":
            if a["parado"] > 1:
                a.update(fase="entrega", t=0.0, parado=0.0, armado=False)
                self._guiar_encargo()
                if a.get("historia"):
                    self._recogida_historia()
                self.avisar("¡Listo! El tiempo empieza al arrancar" if a["tipo"] == "crono" else "Recogido. ¡En marcha!")
            return
        if not a["armado"]:         # el reloj no corre hasta que el coche se mueve
            if m.kmh < 3:
                return
            a["armado"] = True
        if self.control and m.kmh < 30:
            dt = 0.0                # la parada en un control no cuenta para el cliente
        a["t"] += dt
        propio = self.e["garaje"].get(self.coche)
        confort = R.NEUMATICOS[propio["ruedas"]["tipo"]]["confort"] if propio else 1.0
        if d["g"] is not None:
            exceso = self.g - d["g"]
            if a["tipo"] == "adrenalina":
                a["sat"] += (4.0 if exceso > 0 else -0.35) * dt
            elif exceso > 0:
                a["sat"] -= (6 + 40 * exceso) * dt * confort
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
            propio = self.e["garaje"].get(self.coche)
            if propio and propio["ruedas"]["tipo"] == "semislick":
                pago *= R.PREMIO_SEMISLICK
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
        if a.get("historia"):
            self._entrega_historia(a)
        self.activo = self.guia = None
        self.ofertas = []
        self.guardar()

    def _fallar(self, motivo):
        self.avisar(f"{self.activo['nombre']} fallido: {motivo.lower()}", "mal")
        self.e["stats"]["fallidos"] += 1
        self.activo = self.guia = None
        self.ofertas = []

    # ------------------------------------------------------------ guiado
    def _fijar_guia(self, punto=None, nudo=None, base=True):
        """Guía hasta un nudo o hasta un punto suelto (con el último trecho en línea recta)."""
        red = self._red_de(base)
        if nudo is None:
            nudo = red.cercano(*punto, radio=300)
        self.guia = {"base": base, "nudo": nudo, "punto": list(punto or red.nudos[nudo][:2]), "ruta": []}
        self._trazar()

    def _trazar(self):
        g, red = self.guia, self._red_de(self.guia["base"])
        self._t_ruta = self._reloj
        u = self.u or self.m
        aqui = red.cercano(u.x, u.z, None if g["base"] else u.alt, 150)
        g["ruta"] = [red.nudos[i][:2] for i in red.ruta(aqui, g["nudo"])] if None not in (aqui, g["nudo"]) else []

    def _indice_ruta(self, m):
        ruta = self.guia["ruta"]
        if not ruta:
            return None, 1e9
        i = min(range(len(ruta)), key=lambda k: math.dist(ruta[k], (m.x, m.z)))
        return i, math.dist(ruta[i], (m.x, m.z))

    def _seguir_guia(self, m):
        g = self.guia
        if not g or g["base"] is None or self._reloj - self._t_ruta < 4:
            return
        if self._indice_ruta(m)[1] > 60:
            self._trazar()
        if g.get("sitio") and math.dist(g["punto"], (m.x, m.z)) < g.get("radio", 40):
            self.avisar(f"Has llegado: {g['sitio']}", "bien")
            self.guia = None

    def _guia(self):
        """Metros que faltan y ángulo en grados al punto ~90 m por delante (+ = derecha)."""
        u, g = self.u or self.m, self.guia
        i = self.rally["i"] if self.rally and g["base"] is None else self._indice_ruta(u)[0]
        n = g["punto"]
        if i is None:
            punto, resto = n, math.hypot(n[0] - u.x, n[1] - u.z)
        else:
            ruta = g["ruta"][i:]
            resto, k, suma = sum(map(math.dist, ruta, ruta[1:])) + math.dist(ruta[-1], n), 0, 0.0
            while k + 1 < len(ruta) and suma < 90:
                suma += math.dist(ruta[k], ruta[k + 1])
                k += 1
            punto = ruta[k]
            if len(ruta) == 1 or k + 1 >= len(ruta) and math.dist(punto, (u.x, u.z)) < 40:
                punto = n
        ang = None
        if self.rumbo:
            vx, vz = punto[0] - u.x, punto[1] - u.z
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
        datos = dict(datos)
        with self.lock:
            self.en_garaje = bool(datos.pop("en_garaje", False))
            try:
                metodo(**datos)
            finally:
                self.en_garaje = False
            self._avanzar_historia()
            self.cambios += 1
            self.guardar()

    def hacer_aceptar(self, id):
        if self.activo:
            raise Aviso("Ya tienes un encargo en marcha")
        if self.prueba or self.rally:
            raise Aviso("Termina antes lo que tienes en marcha")
        o = next((o for o in self.ofertas if o["id"] == id), None)
        if not o:
            raise Aviso("Ese encargo ya no está disponible")
        self._apto()
        self.activo = dict(o, fase="recogida", t=0.0, sat=50.0 if o["tipo"] == "adrenalina" else 100.0,
                           golpes=0, parado=0.0, armado=False, cerca=False)
        self._guiar_encargo()
        self.avisar(f"Encargo aceptado: {o['texto']}")

    def hacer_abandonar(self):
        if self.activo:
            self._fallar("Lo has abandonado")
        if self.rally:
            self.avisar(f"{self.rally['nombre']}: retirado")
            self._fin_rally()
        self.prueba = self.guia = self.zona = None

    def hacer_ir(self, id=None, servicio=None):
        """Guía hasta un lugar concreto o hasta el más cercano que ofrezca un servicio."""
        if self.activo or self.rally:
            raise Aviso("Termina antes lo que tienes en marcha")
        if self.u is None:
            raise Aviso("Entra en el free roam")
        if not self.e["mapa"]["ok"]:
            raise Aviso("Conduce un kilómetro para situarte en el mapa")
        if servicio == "radar":
            c = min(self.mundo.camaras, key=lambda c: math.hypot(c["x"] - self.u.x, c["z"] - self.u.z))
            self._fijar_guia((c["x"], c["z"]))
            self.guia["sitio"] = f"Radar, límite {c['limite']}"
            return
        s = self.mundo.por_id.get(id) if id else self.mundo.mas_cerca(self.u.x, self.u.z, servicio)
        if not s:
            raise Aviso("Lugar desconocido")
        self._ir_a(s)

    def _ir_a(self, s):
        self._fijar_guia((s["x"], s["z"]), s["nudo"])
        self.guia.update(sitio=s["nombre"], pueblo=s["pueblo"], radio=max(40, 0.6 * s["radio"]))

    def hacer_renovar(self):
        if not self.activo:
            self._generar_ofertas()

    def hacer_prueba(self, id):
        d = next((p for p in R.PRUEBAS if p["id"] == id), None)
        if not d:
            raise Aviso("Prueba desconocida")
        if self.activo or self.rally:
            raise Aviso("Termina antes lo que tienes en marcha")
        if self.busca:
            raise Aviso("Antes tendrás que despistar a la policía")
        if d["carnet"] > self.e["carnet"] + 1:
            raise Aviso("Aún no tienes acceso a este carnet")
        if self.u is None or self.m.online:
            raise Aviso("Entra en el free roam de un jugador para empezar la prueba")
        self.prueba = {"id": id, "t": 0.0, "valor": None, "guia": ""}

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

    def hacer_diagnostico(self):
        if not self.al_diagnosticar:
            raise Aviso("Solo se puede grabar con el juego abierto")
        self.avisar(f"Grabando 3 minutos en {self.al_diagnosticar()}. Conduce con normalidad")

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
                encargo = {k: a.get(k) for k in ("nombre", "texto", "lugares", "tipo", "fase", "t", "limite", "sat",
                                                 "pago", "marcas", "golpes")}
            guia = None
            if self.guia:
                resto, ang = self._guia()
                guia = {"resto": resto, "angulo": ang, "punto": self.guia["punto"], "sitio": self.guia.get("sitio")}
            aqui = self.sitio()
            u = self.u or m
            prueba = None
            if self.prueba:
                d = next(p for p in R.PRUEBAS if p["id"] == self.prueba["id"])
                prueba = {"titulo": d["titulo"], "unidad": d["unidad"], "marcas": d["marcas"],
                          "valor": self.prueba["valor"], "guia": self.prueba["guia"]}
            nombres = [c["nombre"] for c in CATALOGO] + [v for v in e["vistos"] if v not in POR_NOMBRE]
            coches = [{"nombre": n, "precio": self.precio(n), "permitido": self.permitido(n),
                       "catalogo": n in POR_NOMBRE, "tienda": self.mundo.vende(n)["id"]} for n in sorted(nombres, key=self.precio)]
            garaje = [{"nombre": n, "km": round(c["km"], 1), "dano": round(c["dano"]), "vida": vida(c),
                       "ruedas": R.NEUMATICOS[c["ruedas"]["tipo"]]["nombre"], "uso": round(c["ruedas"]["uso"]),
                       "precios": {t: self.precio_ruedas(n, t, (aqui or {}).get("ruedas") or 1) for t in R.NEUMATICOS},
                       "taller": self.coste_taller(n), "venta": self.valor_venta(n),
                       "regalo": bool(c.get("regalo")), **self._vista_coche(n, c)}
                      for n, c in e["garaje"].items()]
            return {
                "vivo": m.vivo, "online": m.online, "coche": self.coche, "propio": self.coche in e["garaje"],
                "permitido": bool(self.coche) and self.permitido(self.coche), "kmh": round(m.kmh),
                "x": round(u.x, 1), "z": round(u.z, 1), "rumbo": self.rumbo, "signo": self.signo, "hora": m.hora,
                "dinero": e["dinero"], "nivel": self.nivel, "xp": round(e["xp"]),
                "xp_nivel": [100 * (self.nivel - 1) ** 2, 100 * self.nivel ** 2],
                "carnet": e["carnet"], "carnets": R.CARNETS, "dificultad": e["dificultad"],
                "km_red": round(self.red.km, 2), "km_min": R.KM_PARA_ENCARGOS,
                "ofertas": [dict(o, punto=self._red_de(o["base"]).nudos[o["origen"]][:2]) for o in self.ofertas],
                "encargo": encargo, "prueba": prueba, "guia": guia, "ruta": self._vista_ruta(), "pausa": self.pausa, "mapa": e["mapa"], "libre": e["libre"],
                "aqui": aqui and {k: aqui.get(k) for k in ("id", "nombre", "tipo", "taller", "ruedas", "marcas")},
                "neumaticos": R.NEUMATICOS, "grua": self.coste_grua(self.coche) if self.coche in e["garaje"] else None,
                "multas": e["multas"], "rally": self._vista_rally(), "grabando": self.grabando and round(self.grabando["m"]),
                "pruebas": [dict(p, logro=e["pruebas"].get(p["id"])) for p in R.PRUEBAS],
                "radares": [dict(r, punto=self.red.nudos[r["nudo"]][:2]) for r in e["radares"]],
                "coches": coches, "garaje": garaje, "stats": e["stats"], "historial": e["historial"],
                "historia": self._vista_historia(), "calle": self._vista_calle(),
                "mercado": self._vista_mercado(), "temporada": self._vista_temporada(),
                "eventos": self.eventos,
            }

    def _vista_ruta(self) -> list | None:
        """Camino hasta el destino, para dibujarlo en el mapa."""
        if not self.guia:
            return None
        return [[round(p[0]), round(p[1])] for p in self.guia["ruta"] + [self.guia["punto"]]]

    def _taller_cercano(self, c) -> dict | None:
        """Adónde ir cuando el coche no está para circular, o si toca la lección de las ruedas."""
        gastadas = c and (c["ruedas"]["uso"] >= R.USO_ILEGAL or self.e["historia"]["paso"] == "ruedas")
        if not self.u or not self.e["mapa"]["ok"] or not (gastadas or c and c["dano"] > R.DANO_MULTA):
            return None
        s = self.mundo.mas_cerca(self.u.x, self.u.z, "ruedas" if gastadas else "taller")
        return {"nombre": self._donde(s), "dist": round(math.hypot(s["x"] - self.u.x, s["z"] - self.u.z))}

    def hud(self) -> dict:
        """Lo mínimo para pintar la conducción varias veces por segundo."""
        with self.lock:
            m, c = self.m, self.e["garaje"].get(self.coche)
            v = {"vivo": m.vivo, "online": m.online, "dinero": self.e["dinero"], "kmh": round(m.kmh),
                 "x": round(self.u.x) if self.u else 0, "z": round(self.u.z) if self.u else 0,
                 "rumbo": self.rumbo and [round(k, 2) for k in self.rumbo], "signo": self.signo, "limite": self.limite if self.e["mapa"]["ok"] else 0, "radar": self.radar_cerca,
                 "multas": sum(x["eur"] for x in self.e["multas"]), "eventos": self.eventos[-3:],
                 "coche": {"dano": round(c["dano"]), "vida": vida(c),
                           "gas": round(c.get("deposito", R.DEPOSITO / 2)), "reserva": R.RESERVA,
                           "mal": c["dano"] > R.DANO_MULTA or c["ruedas"]["uso"] >= R.USO_ILEGAL} if c else None,
                 "pausa": self.pausa, "taller": self._taller_cercano(c), "puntos": self.e["puntos"]["n"], "extra": self._extra()}
            resto, ang = self._guia() if self.guia else (None, None)
            v.update(resto=resto, angulo=ang, tarea=self._tarea(), mision=self._mision(), nueva=self.e["historia"]["paso"] == INICIO,
                     escenas=self.e["historia"]["escenas"])
            s = self.sitio() if m.vivo else None
            que = s and [t for t, si in (("reparaciones", s.get("taller")), ("ruedas", s.get("ruedas")), ("coches", s.get("marcas")),
                                         ("gasolina", s["tipo"] == "gasolinera"), ("parada de taxis", s["tipo"] == "encuentro")) if si]
            if que:
                v["aqui"] = f"{s['nombre']}: {' y '.join([', '.join(que[:-1]), que[-1]] if que[1:] else que)}"
            return v

    def _tarea(self) -> dict | None:
        """Qué está haciendo el jugador: título, líneas de texto y si hay que alarmarse."""
        def t(titulo, *lineas, mal=False, barra=None):
            return {"titulo": titulo, "lineas": [x for x in lineas if x], "mal": mal, "barra": barra}
        if self.control:
            c = self.control
            return t("Control de policía", f"Para junto a la patrulla: {c['dist']} m" if not c["t"]
                     else "Revisando el coche…", mal=True, barra=min(100, c["t"] * 25) if c["t"] else None)
        if self.busca:
            b = self.busca
            return t("Te persiguen", f"Aléjate: {b['dist']} de {R.HUIDA_M} m" if not b["lejos"] else "Sigue así: ya casi no te ven",
                     f"Te identifican en {max(0, R.HUIDA_S - b['t']):.0f} s", mal=True, barra=min(100, 100 * b["dist"] / R.HUIDA_M))
        if self.prueba:
            d = next(p for p in R.PRUEBAS if p["id"] == self.prueba["id"])
            x = self.prueba["valor"]
            return t(d["titulo"], self.prueba["guia"], None if x is None else f"{x:.1f} {d['unidad']}",
                     "Oro {2} · plata {1} · bronce {0}".format(*d["marcas"]))
        if self.rally:
            r = self.rally
            if r["fase"] == "ir":
                return t(r["nombre"], "Ve a la salida y para el coche")
            if r["fuera"] > 1:
                return t(r["nombre"], "Vuelve al tramo", mal=True)
            nota, dif = self._nota_rally(r), self._diferencia(r)
            return t(r["nombre"], "Reconocimiento" if r["reconocer"] else f"{r['t'] + r['pena']:.1f} s".replace(".", ",") + (f" · {dif}" if dif else ""),
                     nota, f"+{r['pena']} s por golpes" if r["pena"] else None, barra=100 * r["i"] / (len(r["puntos"]) - 1))
        if self.activo:
            a = self.activo
            s = self._lugar_objetivo()
            if a["fase"] == "recogida":
                return t(a["nombre"], a["texto"], "Has llegado: para el coche" if a["cerca"]
                         else f"Recogida: {self._donde(s)}" if s else "Ve a la recogida y para el coche")
            falta = round(a["limite"] - a["t"])
            reloj = f"{a['t']:.1f} s, oro {a['marcas'][2]}" if a.get("marcas") else \
                f"{'-' if falta < 0 else ''}{abs(falta) // 60}:{abs(falta) % 60:02d}"
            meta = "Has llegado: para el coche" if a["cerca"] and a["tipo"] != "crono" else f"Destino: {self._donde(s)}" if s else None
            return t(a["nombre"], meta or a["texto"], f"{reloj} · {a['pago']} €", mal=falta < 0 or a["sat"] < 40, barra=a["sat"])
        if self.grabando:
            return t("Grabando tramo", f"{self.grabando['m'] / 1000:.1f} km")
        if self.guia and self.guia.get("sitio"):
            mision = self._mision()
            return t(self.guia["sitio"], self.guia.get("pueblo") and f"En {self.guia['pueblo']}", mision and mision["objetivo"])
        return None

    def mapa(self, desde: int) -> dict:
        """Nudos nuevos desde un índice; las aristas de los nudos recientes van siempre."""
        with self.lock:
            total = len(self.red.nudos)
            desde = max(0, min(desde, total))
            return {"desde": desde, "total": total, "nudos": [n[:2] for n in self.red.nudos[desde:]],
                    "aristas": [[a, c] for a in range(total) for c in self.red.aristas[a]
                                if a >= desde or c >= desde]}
