"""Fuentes de telemetría: el juego (memoria compartida, solo lectura) y un simulador."""
from __future__ import annotations

import ctypes as C
import math
import random
import sys
import time
from dataclasses import dataclass

from .estructuras import Estatica, Fisica, Graficos

PAGINAS = {"fisica": ("Local\\acevo_pmf_physics", Fisica),
           "graficos": ("Local\\acevo_pmf_graphics", Graficos),
           "estatica": ("Local\\acevo_pmf_static", Estatica)}


@dataclass
class Muestra:
    """Estado del coche en un instante, ya normalizado."""
    vivo: bool = False          # conduciendo (no en pausa, menú o repetición)
    x: float = 0.0              # plano horizontal, metros
    z: float = 0.0
    alt: float = 0.0
    kmh: float = 0.0
    g_lat: float = 0.0
    g_lon: float = 0.0
    volante: float = 0.0        # -1 izquierda, +1 derecha
    freno: float = 0.0
    combustible: float = 0.0    # litros
    dano: float = 0.0           # suma de daño de carrocería, unidades del juego
    coche: str = ""
    online: bool = False
    hora: str = ""


def _texto(crudo: bytes) -> str:
    return crudo.decode("utf-8", "replace").strip()


def _finito(v: float) -> float:
    return v if math.isfinite(v) else 0.0


class _Mapeo:
    """Vista de solo lectura. OpenFileMapping falla si el juego no ha creado la página."""
    LECTURA = 0x0004

    def __init__(self, nombre: str, tam: int):
        k = C.WinDLL("kernel32", use_last_error=True)
        k.OpenFileMappingW.argtypes = [C.c_uint32, C.c_int, C.c_wchar_p]
        k.OpenFileMappingW.restype = C.c_void_p
        k.MapViewOfFile.argtypes = [C.c_void_p, C.c_uint32, C.c_uint32, C.c_uint32, C.c_size_t]
        k.MapViewOfFile.restype = C.c_void_p
        k.UnmapViewOfFile.argtypes = [C.c_void_p]
        k.CloseHandle.argtypes = [C.c_void_p]
        self._k, self._tam = k, tam
        self._h = k.OpenFileMappingW(self.LECTURA, 0, nombre)
        if not self._h:
            raise OSError(f"No existe {nombre}")
        self._p = k.MapViewOfFile(self._h, self.LECTURA, 0, 0, tam)
        if not self._p:
            k.CloseHandle(self._h)
            raise OSError(f"No se puede leer {nombre}")

    def leer(self) -> bytes:
        return C.string_at(self._p, self._tam)

    def cerrar(self):
        self._k.UnmapViewOfFile(self._p)
        self._k.CloseHandle(self._h)


class Conversor:
    """Convierte las páginas crudas en Muestra, sin suponer más de lo necesario.

    - Eje vertical: se deduce de la normal del asfalto bajo las ruedas.
    - Posición: car_coordinates del jugador (por identificador) o, si no está, el
      punto de contacto de sus ruedas. Se mantiene la misma fuente para no dar saltos.
    """

    def __init__(self):
        self.eje = 1
        self.fuente_pos = ""
        self._paquete = None
        self._t_paquete = 0.0

    def _pos_id(self, g):
        jugador = tuple(g.player_car_id)
        if jugador == (0, 0):
            return None
        for i in range(60):
            if tuple(g.car_ids[i]) == jugador:
                p = tuple(g.car_coordinates[i])
                return p if any(p) and all(map(math.isfinite, p)) else None
        return None

    @staticmethod
    def _pos_ruedas(p):
        media = tuple(sum(p.tyreContactPoint[r][e] for r in range(4)) / 4 for e in range(3))
        return media if any(media) and all(map(math.isfinite, media)) else None

    def convertir(self, p, g, s, ahora: float) -> Muestra:
        if p.packetId != self._paquete:
            self._paquete, self._t_paquete = p.packetId, ahora
        fresco = ahora - self._t_paquete < 1.0
        normal = [abs(sum(p.tyreContactNormal[r][e] for r in range(4)) / 4) for e in range(3)]
        if max(normal) > 0.8:
            self.eje = normal.index(max(normal))

        candidatos = {"coordenadas": self._pos_id(g), "ruedas": self._pos_ruedas(p)}
        if not candidatos.get(self.fuente_pos):
            self.fuente_pos = next((n for n, v in candidatos.items() if v), "")
        pos = candidatos.get(self.fuente_pos) or (0.0, 0.0, 0.0)
        horizontales = [e for e in range(3) if e != self.eje]
        coche = _texto(g.car_model)
        # status: 2 = en vivo. Algunos modos lo dejan a 0: valen los datos que avanzan.
        vivo = bool(coche and self.fuente_pos and fresco and g.status in (0, 2))
        # carDamage trae cuatro zonas y un quinto valor que las resume: no se cuenta dos veces.
        return Muestra(
            vivo=vivo, x=pos[horizontales[0]], z=pos[horizontales[1]], alt=pos[self.eje],
            kmh=abs(_finito(p.speedKmh)), g_lat=_finito(g.g_forces_x), g_lon=_finito(g.g_forces_y),
            volante=_finito(g.steering_percent), freno=_finito(p.brake),
            combustible=max(0.0, _finito(g.fuel_litros)),
            dano=sum(max(0.0, _finito(d)) for d in p.carDamage[:4]), coche=coche,
            online=bool(s.is_online), hora=f"{g.hora % 24:02d}:{g.minuto % 60:02d}")


class FuenteJuego:
    nombre = "juego"

    def __init__(self):
        self.conversor = Conversor()
        self._mapas = None
        self._reintento = 0.0

    @property
    def conectada(self) -> bool:
        return self._mapas is not None

    def paginas(self):
        """Devuelve (fisica, graficos, estatica) o None si el juego no está abierto."""
        if sys.platform != "win32":
            return None
        ahora = time.monotonic()
        if self._mapas is None:
            if ahora < self._reintento:
                return None
            self._reintento = ahora + 2.0
            abiertos = []
            try:
                for nombre, tipo in PAGINAS.values():
                    abiertos.append((_Mapeo(nombre, C.sizeof(tipo)), tipo))
            except OSError:
                for m, _ in abiertos:
                    m.cerrar()
                return None
            self._mapas = abiertos
        return [tipo.from_buffer_copy(m.leer()) for m, tipo in self._mapas]

    def leer(self) -> Muestra:
        pags = self.paginas()
        if pags is None:
            return Muestra()
        ahora = time.monotonic()
        m = self.conversor.convertir(*pags, ahora)
        # Mantener la vista abierta conserva la memoria de un juego ya cerrado: se suelta.
        if ahora - self.conversor._t_paquete > 5.0:
            for mapa, _ in self._mapas:
                mapa.cerrar()
            self._mapas = None
            self.conversor = Conversor()
        return m


class FuenteSimulada:
    """Coche virtual que recorre una malla de carreteras. Sirve para probar sin el juego."""
    nombre = "simulador"
    conectada = True

    def __init__(self, coche="Volkswagen Golf 8 GTI", semilla=7, velocidad=80.0):
        self.r = random.Random(semilla)
        self.coche, self.v_obj = coche, velocidad
        self.nudo, self.destino, self.previo = (0, 0), (1, 0), (0, 0)
        self.avance, self.v = 0.0, 0.0
        self.comb, self.dano = 45.0, 0.0
        self.objetivo = None        # el motor puede fijar un punto (x, z) al que ir
        self._ult = None

    TRAMO = 600.0

    def _pt(self, n):
        i, j = n
        return i * self.TRAMO + 90 * math.sin(j * 1.7), j * self.TRAMO + 90 * math.sin(i * 1.3)

    def paso(self, dt: float) -> Muestra:
        ax, az = self._pt(self.nudo)
        bx, bz = self._pt(self.destino)
        largo = math.hypot(bx - ax, bz - az)
        k = min(1.0, self.avance / largo)
        x, z = ax + (bx - ax) * k, az + (bz - az) * k
        deseada = self.v_obj
        if self.objetivo:
            d = math.hypot(self.objetivo[0] - x, self.objetivo[1] - z)
            if d < 90:
                deseada = max(0.0, (d - 12) * 0.9)
        dv = max(-28 * dt, min(12 * dt, deseada - self.v))
        self.v += dv
        paso = self.v / 3.6 * dt
        self.avance += paso
        self.comb = max(0.0, self.comb - paso / 1000 * 0.08)
        if self.avance >= largo:
            self.avance -= largo
            vecinos = [(self.destino[0] + a, self.destino[1] + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            vecinos = [n for n in vecinos if 0 <= n[0] <= 5 and 0 <= n[1] <= 5 and n != self.nudo]
            self.previo, self.nudo = self.nudo, self.destino
            if self.objetivo:
                self.destino = min(vecinos, key=lambda n: math.dist(self._pt(n), self.objetivo))
            else:
                self.destino = self.r.choice(vecinos)
        return Muestra(True, x, z, 0.0, self.v, 0.0, dv / 3.6 / dt / 9.81, 0.0, 1.0 if dv < 0 else 0.0,
                       self.comb, self.dano, self.coche, False, "12:00")

    def seguir(self, motor):
        """Conduce hacia lo que pida el motor, y para en los controles."""
        c = motor.control
        self.objetivo = (c["p"]["x"], c["p"]["z"]) if c else motor.guia and tuple(motor.guia["punto"][:2])

    def leer(self) -> Muestra:
        ahora = time.monotonic()
        dt = min(0.5, ahora - self._ult) if self._ult else 0.05
        self._ult = ahora
        return self.paso(max(dt, 1e-3))


class FuenteEifel(FuenteSimulada):
    """Coche virtual por las carreteras reales del mapa de serie."""

    def __init__(self, coche="Mazda MX-5 NA", semilla=3, velocidad=75.0, desde="g_motor_milk"):
        super().__init__(coche, semilla, velocidad)
        from .mundo import eifel
        self.mundo = eifel()
        self.red = self.mundo.red
        self.i = self.mundo.por_id[desde]["nudo"]
        self.j = self.antes = next(iter(self.red.aristas[self.i]))
        self.ruta, self._meta = [], None

    def _siguiente(self):
        if self.objetivo != self._meta:
            self._meta = self.objetivo
            fin = self.objetivo and self.red.cercano(*self.objetivo, radio=300)
            self.ruta = self.red.ruta(self.i, fin)[1:] if fin is not None else []
        if self.ruta:
            return self.ruta.pop(0)
        if self.objetivo:
            return None                                     # ha llegado: espera
        op = [n for n in self.red.aristas[self.i] if n != self.antes and not self.mundo.tipo[self.i, n]]
        return self.r.choice(op or list(self.red.aristas[self.i]))

    def paso(self, dt: float) -> Muestra:
        a, b = self.red.nudos[self.i], self.red.nudos[self.j if self.j is not None else self.i]
        largo = math.dist(a[:2], b[:2])
        x, z = (a[0] + (b[0] - a[0]) * min(1, self.avance / largo), a[1] + (b[1] - a[1]) * min(1, self.avance / largo)) \
            if largo else (a[0], a[1])
        deseada = self.v_obj
        if self.objetivo:
            d = math.hypot(self.objetivo[0] - x, self.objetivo[1] - z)
            if d < 90:
                deseada = max(0.0, (d - 9) * 0.9)
            if self.j is None:
                deseada = 0.0
        dv = max(-28 * dt, min(12 * dt, deseada - self.v))
        self.v = 0.0 if self.j is None else self.v + dv
        paso = self.v / 3.6 * dt
        self.avance += paso
        self.comb = max(0.0, self.comb - paso / 1000 * 0.08)
        if self.j is None:
            self.avance, self.j = 0.0, self._siguiente()
        elif self.avance >= largo:
            self.avance -= largo
            self.antes, self.i = self.i, self.j
            self.j = self._siguiente()
            if self.j is None:
                self.avance = 0.0
        return Muestra(True, x, z, 0.0, self.v, 0.0, 0.0, 0.0, 1.0 if dv < 0 else 0.0,
                       self.comb, self.dano, self.coche, False, "12:00")
