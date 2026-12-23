"""Números del juego. Aquí se ajusta el equilibrio sin tocar la lógica."""

DINERO_INICIAL = 4000
PRECIO_LITRO = 1.95
EXPLORAR_EUR_KM = 40
EXPLORAR_XP_KM = 12
KM_PARA_ENCARGOS = 2.5
FACTOR_ALQUILER = 0.6       # parte del pago que queda con un coche que no es tuyo
FRANQUICIA_ALQUILER = 0.3   # parte de la reparación que pagas en un alquiler
DANO_MAXIMO_CLIENTE = 150   # con más daño pendiente nadie te contrata
DIFICULTAD = {"relajado": 1.3, "normal": 1.0, "duro": 0.8}
MEDALLAS = ("bronce", "plata", "oro")

# Carnet -> precio máximo del coche que puedes comprar o alquilar.
CARNETS = [
    {"nombre": "Sin carnet deportivo", "tope": 40_000},
    {"nombre": "Carnet B", "tope": 75_000},
    {"nombre": "Carnet A", "tope": 180_000},
    {"nombre": "Internacional", "tope": 600_000},
    {"nombre": "Pro", "tope": None},
]

# menor=True: gana la marca más baja. marcas = (bronce, plata, oro)
PRUEBAS = [
    {"id": "b1", "carnet": 1, "tipo": "suave", "km": 3, "titulo": "Conducción fina",
     "texto": "3 km sin golpes. Cuenta el tiempo que pasas por encima de 0,4 G.", "unidad": "% brusco",
     "menor": True, "marcas": (15, 8, 3)},
    {"id": "b2", "carnet": 1, "tipo": "constante", "v": 50, "seg": 30, "titulo": "Pulso firme",
     "texto": "Mantén 50 km/h durante 30 s. Cuenta la desviación media.", "unidad": "km/h",
     "menor": True, "marcas": (4, 2, 1)},
    {"id": "b3", "carnet": 1, "tipo": "frenada", "v": 80, "titulo": "Frenada de emergencia",
     "texto": "De 80 a 0 en los menos metros posibles.", "unidad": "m",
     "menor": True, "marcas": (42, 33, 27)},
    {"id": "a1", "carnet": 2, "tipo": "acel", "v": 100, "titulo": "Salida limpia",
     "texto": "De 0 a 100 km/h.", "unidad": "s", "menor": True, "marcas": (9.5, 7.5, 5.5)},
    {"id": "a2", "carnet": 2, "tipo": "frenada", "v": 120, "titulo": "Frenada en autopista",
     "texto": "De 120 a 0 en los menos metros posibles.", "unidad": "m",
     "menor": True, "marcas": (80, 66, 56)},
    {"id": "a3", "carnet": 2, "tipo": "ritmo", "km": 5, "titulo": "Buen ritmo",
     "texto": "5 km sin golpes, a la mejor media posible.", "unidad": "km/h",
     "menor": False, "marcas": (65, 78, 92)},
    {"id": "i1", "carnet": 3, "tipo": "acel", "v": 160, "titulo": "Músculo",
     "texto": "De 0 a 160 km/h.", "unidad": "s", "menor": True, "marcas": (15, 11, 8.5)},
    {"id": "i2", "carnet": 3, "tipo": "suave", "km": 8, "titulo": "Chófer",
     "texto": "8 km sin golpes y sin brusquedades.", "unidad": "% brusco",
     "menor": True, "marcas": (8, 4, 1.5)},
    {"id": "i3", "carnet": 3, "tipo": "ritmo", "km": 8, "titulo": "Etapa rápida",
     "texto": "8 km sin golpes, a la mejor media posible.", "unidad": "km/h",
     "menor": False, "marcas": (80, 95, 110)},
    {"id": "p1", "carnet": 4, "tipo": "acel", "v": 200, "titulo": "Lanzadera",
     "texto": "De 0 a 200 km/h.", "unidad": "s", "menor": True, "marcas": (16, 12.5, 10)},
    {"id": "p2", "carnet": 4, "tipo": "frenada", "v": 200, "titulo": "Nervios de acero",
     "texto": "De 200 a 0 en los menos metros posibles.", "unidad": "m",
     "menor": True, "marcas": (185, 160, 135)},
    {"id": "p3", "carnet": 4, "tipo": "ritmo", "km": 12, "titulo": "Maestro del Eifel",
     "texto": "12 km sin golpes, a la mejor media posible.", "unidad": "km/h",
     "menor": False, "marcas": (95, 110, 125)},
]
PREMIO_PRUEBA = (400, 800, 1600)    # por medalla, multiplicado por el nivel del carnet
PREMIO_RADAR = (250, 500, 1000)
PREMIO_CRONO = (1.0, 1.5, 2.2)      # multiplicador del pago según medalla

# g: G a partir de la cual el cliente o la carga sufren. prisa: multiplica el tiempo límite.
ENCARGOS = {
    "reparto": {"nombre": "Reparto", "carnet": 0, "base": 120, "km": 45, "g": 0.75, "prisa": 1.6, "xp": 40,
                "textos": ["Paquetería para el pueblo", "Recambios para un taller", "Cajas de cerveza para la fiesta",
                           "Neumáticos para un equipo", "Pan recién hecho"]},
    "fragil": {"nombre": "Carga frágil", "carnet": 1, "base": 180, "km": 65, "g": 0.42, "prisa": 1.9, "xp": 60,
               "textos": ["Tarta de boda de tres pisos", "Cristalería antigua", "Equipo de medida del circuito",
                          "Un acuario, con sus peces"]},
    "taxi": {"nombre": "Taxi", "carnet": 1, "base": 150, "km": 60, "g": 0.42, "prisa": 1.8, "xp": 55,
             "textos": ["Pareja de turistas que se marea", "Abuela con la compra", "Periodista con resaca"]},
    "prisa": {"nombre": "Taxi con prisa", "carnet": 1, "base": 200, "km": 75, "g": 0.9, "prisa": 1.12, "xp": 65,
              "textos": ["Llega tarde a su tanda", "Pierde el tren", "Mecánico al que esperan en boxes"]},
    "adrenalina": {"nombre": "Copiloto valiente", "carnet": 2, "base": 260, "km": 95, "g": 0.6, "prisa": 1.4, "xp": 80,
                   "textos": ["Quiere gritar en las curvas", "Regalo de cumpleaños sorpresa"]},
    "crono": {"nombre": "Contrarreloj", "carnet": 2, "base": 350, "km": 110, "g": None, "prisa": 2.0, "xp": 110,
              "textos": ["Tramo cronometrado", "Reto del club local"]},
    "vip": {"nombre": "Chófer VIP", "carnet": 3, "base": 900, "km": 230, "g": 0.35, "prisa": 1.6, "xp": 150,
            "precio_min": 70_000, "textos": ["Jefe de equipo camino del hotel", "Inversora con poca paciencia"]},
}
