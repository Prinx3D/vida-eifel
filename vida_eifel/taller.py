"""Garaje: concesionarios, talleres, ruedas y averías."""
from __future__ import annotations

import math

from . import reglas as R
from .aviso import Aviso
from .coches import POR_NOMBRE


def ruedas_nuevas(tipo="turismo"):
    return {"tipo": tipo, "uso": 0.0}


class Taller:
    # ------------------------------------------------------------ dónde estoy
    @property
    def en_cualquier_sitio(self) -> bool:
        """Sin mapa fiable, o si el jugador lo elige, los servicios no dependen del lugar."""
        return self.e["libre"] or self.e["mapa"]["fallo"]

    def sitio(self, servicio=None) -> dict | None:
        """Lugar en el que está parado el jugador (que ofrezca el servicio, si se pide)."""
        u = self.u
        if u is None or u.kmh > 8 or not self.e["mapa"]["ok"]:
            return None
        cerca = [s for s in self.mundo.sitios if math.hypot(s["x"] - u.x, s["z"] - u.z) < s["radio"] + 10
                 and (servicio is None or self.mundo.ofrece(s, servicio))]
        return min(cerca, key=lambda s: math.hypot(s["x"] - u.x, s["z"] - u.z), default=None)

    def _exigir(self, servicio, donde):
        if self.en_cualquier_sitio or (self.en_garaje and servicio in ("taller", "ruedas")):
            return {}
        s = self.sitio(servicio)
        if s is None:
            raise Aviso(f"Ve {donde} y para el coche")
        return s

    # ------------------------------------------------------------ ruedas
    def _gastar_ruedas(self, propio, m, avance):
        n = R.NEUMATICOS[propio["ruedas"]["tipo"]]
        suelo = n["tierra"] if self.e["mapa"]["ok"] and self.mundo.es_tierra(m.x, m.z) else n["asfalto"]
        antes = propio["ruedas"]["uso"]
        ahora = antes + avance / 1000 * 100 / n["vida"] * suelo * (1 + (max(0.0, self.g - 0.3) * 3) ** 2)
        propio["ruedas"]["uso"] = min(120.0, ahora)
        for tope, texto in ((60, "Ruedas al 40 %: ve pensando en cambiarlas"),
                            (R.USO_ILEGAL, f"Ruedas al {100 - R.USO_ILEGAL} %, el límite legal: si te para la policía, multa"),
                            (R.USO_MAXIMO, "Ruedas al 0 %: nadie te contrata hasta que las cambies")):
            if antes < tope <= ahora:
                self.avisar(texto, "mal")

    def precio_ruedas(self, coche, tipo, factor=1.0) -> int:
        return round(R.NEUMATICOS[tipo]["precio"] * (1 + min(4.0, self.precio(coche) / 120_000)) * factor)

    def _apto(self):
        """Impide trabajar con un coche propio en mal estado."""
        c = self.e["garaje"].get(self.coche)
        if not c:
            return
        if c["dano"] > R.DANO_MAXIMO_CLIENTE:
            raise Aviso("Nadie se fía de un coche tan golpeado: pásate por el taller")
        if c["ruedas"]["uso"] >= R.USO_MAXIMO:
            raise Aviso("Las ruedas están acabadas: cámbialas en un taller")
        if c.get("deposito", 1) <= 0:
            raise Aviso("Sin gasolina no llegas: reposta o llama a la grúa")

    def coste_reparacion(self, coche, dano) -> int:
        if dano < 1:
            return 0
        p = self.precio(coche)
        return round(max(40, min(p * 0.5, p * dano / 6000)) * self.ventaja("taller"))

    def coste_taller(self, coche) -> int:
        """Dejarlo a punto: golpes y averías, con lo que cubra el seguro."""
        c = self.e["garaje"][coche]
        coste = self.coste_reparacion(coche, c["dano"]) * self._seguro(coche)["taller"]
        return round(coste + (self.precio(coche) * 0.03 if c.get("tara") == "sed" else 0))

    def coste_grua(self, coche) -> int:
        u, km = self.u, 5.0
        if u and self.e["mapa"]["ok"]:
            s = self.mundo.mas_cerca(u.x, u.z, "taller")
            km = math.hypot(s["x"] - u.x, s["z"] - u.z) / 1000
        c = self.e["garaje"][coche]
        ruedas = self.precio_ruedas(coche, c["ruedas"]["tipo"]) if c["ruedas"]["uso"] >= R.USO_ILEGAL else 0
        litros = R.GRUA_LITROS * R.PRECIO_LITRO if c.get("deposito", 1) <= 0 else 0
        return round((R.GRUA_BASE + R.GRUA_KM * km) * self._seguro(coche)["grua"] * self.ventaja("grua")
                     + R.GRUA_RECARGO * (self.coste_taller(coche) + ruedas + litros))

    def valor_venta(self, coche) -> int:
        c = self.e["garaje"][coche]
        base = c["pagado"] * max(0.35, 0.85 - c["km"] * 0.0001)
        return max(0, round(base - self.coste_reparacion(coche, c["dano"])))

    # ------------------------------------------------------------ acciones
    def _mio(self, coche):
        c = self.e["garaje"].get(coche)
        if not c:
            raise Aviso("No tienes ese coche")
        return c

    def _aqui(self, coche):
        """En el taller se atiende el coche en el que has venido."""
        if not self.en_cualquier_sitio and not self.en_garaje and coche != self.coche:
            raise Aviso("Trae ese coche al taller")

    def _pagar(self, euros, concepto):
        if euros > self.e["dinero"]:
            raise Aviso(f"Cuesta {euros} € y no te llega")
        self.cobrar(-euros, concepto)

    def hacer_reparar(self, coche):
        c = self._mio(coche)
        coste = self.coste_taller(coche)
        if not coste:
            raise Aviso("No hay nada que reparar")
        self._aqui(coche)
        self._exigir("taller", "a un taller")
        self._pagar(coste, f"Taller: {coche}")
        c["dano"] = 0.0
        c.pop("tara", None)
        self.avisar("Coche reparado. En el juego, repáralo también desde su menú", "bien")

    def hacer_ruedas(self, coche, tipo):
        c = self._mio(coche)
        if tipo not in R.NEUMATICOS:
            raise Aviso("Neumático desconocido")
        self._aqui(coche)
        s = self._exigir("ruedas", "a un taller con neumáticos")
        self._pagar(self.precio_ruedas(coche, tipo, s.get("ruedas", 1)), f"Neumáticos: {R.NEUMATICOS[tipo]['nombre']}")
        c["ruedas"] = ruedas_nuevas(tipo)
        self.avisar(f"Ruedas nuevas: {R.NEUMATICOS[tipo]['nombre'].lower()}", "bien")
        if not self.activo:
            self.ofertas = []

    def hacer_grua(self):
        """Salida cuando el coche no puede seguir: más caro, pero desde cualquier sitio."""
        c = self._mio(self.coche)
        seco = c.get("deposito", 1) <= 0
        if c["dano"] < 1 and c["ruedas"]["uso"] < R.USO_ILEGAL and not seco:
            raise Aviso("El coche no necesita grúa")
        if self.activo:
            self._fallar("Se lo ha llevado la grúa")
        self.cobrar(-self.coste_grua(self.coche), "Grúa y reparación urgente")
        c["dano"] = 0.0
        c.pop("tara", None)
        if seco:
            c["deposito"] = float(R.GRUA_LITROS)
        if c["ruedas"]["uso"] >= R.USO_ILEGAL:
            c["ruedas"]["uso"] = 0.0
        self.avisar("La grúa ha dejado el coche listo", "bien")

    def hacer_comprar(self, coche):
        if coche not in POR_NOMBRE and coche not in self.e["vistos"]:
            raise Aviso("Coche desconocido")
        precio = self.precio(coche)
        self._puede_comprar(coche, precio)
        tienda = self.mundo.vende(coche)
        if not self.en_cualquier_sitio:
            s = self.sitio("compra")
            if s is None or s["id"] != tienda["id"]:
                raise Aviso(f"Se vende en {tienda['nombre']} ({tienda['pueblo']}): ve allí y para el coche")
        self.cobrar(-precio, f"Compra: {coche}")
        self.e["garaje"][coche] = {"km": 0.0, "dano": 0.0, "pagado": precio, "deposito": float(R.DEPOSITO),
                                   "ruedas": ruedas_nuevas("deportivo" if precio >= 60_000 else "turismo")}
        self.avisar(f"¡{coche} es tuyo! Elígelo en el juego para conducirlo", "bien")
        if not self.activo:
            self.ofertas = []

    def hacer_vender(self, coche):
        if self._mio(coche).get("regalo"):
            raise Aviso("Es un regalo de Lola: no se vende")
        if self.activo and coche == self.coche:
            raise Aviso("Termina antes el encargo")
        self._exigir("compra", "a un concesionario")
        valor = self.valor_venta(coche)
        del self.e["garaje"][coche]
        self.e["seguros"].pop(coche, None)
        self.cobrar(valor, f"Venta: {coche}")
        self.avisar(f"{coche} vendido por {valor} €")
        self.ofertas = []

    def hacer_libre(self):
        self.e["libre"] ^= 1
