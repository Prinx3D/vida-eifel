"""Misión principal de presentación: Lola te da un coche y te enseña el oficio paso a paso.

Cada paso se da por hecho mirando el estado de la carrera, no un botón: así también cuenta lo que
el jugador haga por su cuenta. Los pasos con `mapa` se saltan si el mapa no coincide con el juego.
"""
from __future__ import annotations

import shutil
import time

from . import reglas as R
from .aviso import Aviso
from .capitulos import capitulos_nuevos
from .carreteras import Red
from .taller import ruedas_nuevas

INICIO, FIN = "bienvenida", "fin"

# hecho(motor) -> bool. boton: (texto, acción, datos) o (texto, "ver", pestaña).
PASOS = [
    {"id": "volante", "titulo": "Las llaves", "objetivo": "Elige tu coche en el juego y sal al free roam",
     "texto": "Ahí tienes las llaves. No es gran cosa, pero arranca. Elige ese mismo coche en el juego, entra en el "
              "mundo abierto y date una vuelta para hacerte con él.",
     "euros": 0, "xp": 20, "hecho": lambda m: bool(m.inicial) and m.coche == m.inicial and m.m.vivo and m.m.kmh > 20},
    {"id": "mapa", "titulo": "Oriéntate", "objetivo": "Conduce un kilómetro por carretera",
     "texto": "Tira por carretera, sin prisa, alrededor de un kilómetro. En cuanto sepa por dónde andas te marcaré "
              "talleres, concesionarios y radares.",
     "euros": 100, "xp": 20, "hecho": lambda m: m.e["mapa"]["ok"] or m.e["mapa"]["fallo"]},
    {"id": "encargo", "titulo": "El primer sueldo", "objetivo": "Completa un encargo",
     "texto": "Aquí se vive de hacer recados. Abre Encargos, acepta uno y sigue la flecha: paras en la recogida, paras "
              "en la entrega y cobras. Ve suave, que la carga se queja.",
     "boton": ("Ver encargos", "ver", "encargos"),
     "euros": 400, "xp": 60, "hecho": lambda m: m.e["stats"]["encargos"] > 0},
    {"id": "ruedas", "titulo": "Zapatos nuevos", "objetivo": "Cambia las ruedas en un taller",
     "texto": "¿Has visto cómo están esas ruedas? Con el dinero que te acabo de dar tienes para unas de turismo. Ve a "
              "un taller, para el coche, abre Garaje y móntalas. La flecha te lleva al más cercano. Si te pilla la policía sin dibujo, multa.",
     "boton": ("Ir a un taller", "ir", {"servicio": "ruedas"}),
     "euros": 150, "xp": 40, "hecho": lambda m: not m.e["garaje"] or any(c["ruedas"]["uso"] < 50 for c in m.e["garaje"].values())},
    {"id": "radar", "titulo": "Sonríe a la cámara", "objetivo": "Pasa por un radar fijo sin superar el límite", "mapa": True,
     "texto": "En estos pueblos hay radares y no perdonan. El panel te enseña el límite y te avisa cuando te acercas a "
              "uno. Pasa por delante de cualquiera respetándolo.",
     "boton": ("Ir a un radar", "ir", {"servicio": "radar"}),
     "euros": 200, "xp": 40, "hecho": lambda m: m.e["stats"].get("radares_bien", 0) > 0},
    {"id": "carnet", "titulo": "A examen", "objetivo": "Consigue una medalla en una prueba del Carnet B",
     "texto": "Los buenos trabajos y los buenos coches piden carnet. En Carnets hay tres pruebas para el B: empieza por "
              "la que quieras y saca al menos un bronce.",
     "boton": ("Ver pruebas", "ver", "carnets"),
     "euros": 300, "xp": 60, "hecho": lambda m: any(p["medalla"] for p in m.e["pruebas"].values())},
    {"id": "tierra", "titulo": "Polvo en los zapatos", "objetivo": "Reconoce un tramo de rally", "mapa": True,
     "texto": "Última lección, y mi favorita. En el monte hay caminos de tierra donde se corre los domingos. Elige un "
              "tramo en Rally y reconócelo sin prisa: después podrás competir en él.",
     "boton": ("Ver tramos", "ver", "rally"),
     "euros": 700, "xp": 100, "hecho": lambda m: any(f["visto"] for f in m.e["rally"].values())},
]
POR_ID = {p["id"]: p for p in PASOS}
ORDEN = [INICIO] + [p["id"] for p in PASOS] + [FIN]
DESPEDIDA = ("Ya sabes todo lo que te puedo enseñar. Con lo último que te he pagado tienes para unas ruedas mixtas y tu "
             "primer rally. A partir de aquí, el Eifel es tuyo: ahorra, sácate los carnets y cámbiame ese trasto por algo serio. "
             "Espera, que llaman a la puerta.")
CONSEJOS = {"historia", "temporada", "encargos", "retos", "rally", "garaje", "tienda", "lugares", "carnets", "mapa", "carrera"}


def historia_nueva() -> dict:
    return {"paso": INICIO, "inicial": None, "consejos": [], **capitulos_nuevos()}


def historia_antigua(garaje) -> dict:
    """Partidas anteriores a la 0.3: quien ya tiene coche no necesita la presentación."""
    return dict(historia_nueva(), paso=FIN if garaje else INICIO)


class Historia:
    @property
    def inicial(self):
        return self.e["historia"]["inicial"]

    def _avanzar_historia(self):
        h = self.e["historia"]
        while h["paso"] in POR_ID:
            p = POR_ID[h["paso"]]
            saltar = p.get("mapa") and self.e["mapa"]["fallo"] and not self.e["mapa"]["ok"]
            if not saltar and not p["hecho"](self):
                return
            h["paso"] = ORDEN[ORDEN.index(p["id"]) + 1]
            self.cambios += 1
            if not saltar:
                self.e["xp"] += p["xp"]
                if p["euros"]:
                    self.cobrar(p["euros"], f"Lola: {p['titulo']}")
                self.avisar(f"Misión cumplida: {p['titulo']}" + (f" (+{p['euros']} €)" if p["euros"] else ""), "bien")
            if h["paso"] == "ruedas" and self.e["mapa"]["ok"] and not (self.activo or self.guia or self.rally) and self.u:
                self.hacer_ir(servicio="ruedas")
            if h["paso"] == FIN:
                self._escena([["Lola", DESPEDIDA]], "El Eifel es tuyo")
            self.guardar()
        if h["paso"] == FIN:
            self._avanzar_capitulos()
            self._premios_nivel()
            self._revisar_coleccion()

    # ------------------------------------------------------------ acciones
    def hacer_empezar(self, coche, dificultad="normal"):
        h = self.e["historia"]
        if h["paso"] != INICIO:
            raise Aviso("La carrera ya ha empezado")
        if coche not in {c["nombre"] for c in R.INICIALES}:
            raise Aviso("Elige uno de los coches de Lola")
        self.hacer_dificultad(dificultad)
        self.e["garaje"].setdefault(coche, {"km": 0.0, "dano": 0.0, "pagado": 0, "regalo": True,
                                            "ruedas": dict(ruedas_nuevas("economico"), uso=R.USO_INICIAL)})
        h.update(paso=PASOS[0]["id"], inicial=coche)
        self.avisar(f"{coche}: ya es tuyo", "bien")

    def hacer_otro_coche(self):
        """Por si el coche elegido no está disponible en el juego del jugador."""
        h = self.e["historia"]
        if h["paso"] != PASOS[0]["id"]:
            raise Aviso("Ya has estrenado tu coche")
        self.e["garaje"].pop(h["inicial"], None)
        h.update(paso=INICIO, inicial=None)

    def hacer_saltar_historia(self):
        if self.e["historia"]["paso"] == INICIO:
            raise Aviso("Elige antes tu coche")
        self.e["historia"]["paso"] = FIN

    def hacer_consejo(self, id):
        """El jugador ya ha leído la explicación de un apartado."""
        vistos = self.e["historia"]["consejos"]
        if id in CONSEJOS and id not in vistos:
            vistos.append(id)

    def hacer_ver_consejos(self):
        self.e["historia"]["consejos"] = []

    def hacer_nueva(self):
        """Empieza de cero. La partida anterior queda en una carpeta aparte."""
        if self.carpeta:
            self.guardar()
            copia = self.carpeta / time.strftime("anterior-%Y%m%d-%H%M%S")
            copia.mkdir(exist_ok=True)
            for f in ("carrera.json", "carreteras.json"):
                if (self.carpeta / f).exists():
                    shutil.copyfile(self.carpeta / f, copia / f)
        # Lo aprendido sobre el juego (mapa y sentido de la flecha) no depende de la partida.
        ajustes = {k: self.e[k] for k in ("mapa", "espejo", "espejo_manual", "libre")}
        self.e = dict(self._estado_nuevo(), **ajustes)
        self.red = Red()
        self.activo = self.prueba = self.guia = self.previa = None
        self.ofertas = []
        self._dano_alquiler = self._litros = 0.0
        self._enfriar_radar = {}
        self._iniciar_trafico()
        self._iniciar_calle()
        self._iniciar_mercado()
        self._iniciar_rally()

    # ------------------------------------------------------------ salida
    def _mision(self) -> dict | None:
        """Paso actual, para el panel de conducción."""
        p = POR_ID.get(self.e["historia"]["paso"])
        if p:
            return {"id": p["id"], "titulo": p["titulo"], "objetivo": p["objetivo"], "texto": p["texto"]}
        return self._mision_capitulo() if self.e["historia"]["paso"] == FIN else None

    def _vista_historia(self) -> dict:
        h = self.e["historia"]
        n = ORDEN.index(h["paso"])
        p = POR_ID.get(h["paso"], {})
        return {"paso": h["paso"], "inicial": h["inicial"], "consejos": h["consejos"], "iniciales": R.INICIALES,
                **self._vista_capitulos(),
                "texto": p.get("texto", DESPEDIDA), "boton": p.get("boton"), "euros": p.get("euros", 0),
                "pasos": [{"id": q["id"], "titulo": q["titulo"], "objetivo": q["objetivo"], "hecho": i < n}
                          for i, q in enumerate(PASOS, 1)]}
