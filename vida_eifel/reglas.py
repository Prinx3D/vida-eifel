"""Números del juego. Aquí se ajusta el equilibrio sin tocar la lógica."""

DINERO_INICIAL = 5000
PAGO = 1.4                  # sube o baja de golpe lo que pagan todos los encargos
PRECIO_LITRO = 1.95

# Coches entre los que se elige al empezar: los cuatro más baratos del catálogo.
INICIALES = [
    {"nombre": "Mazda MX-5 NA", "traccion": "Propulsión trasera", "lema": "El divertido",
     "texto": "Ligero y muy equilibrado. Perdona casi todo y enseña a conducir de verdad."},
    {"nombre": "Mini Cooper S Mk6", "traccion": "Tracción delantera", "lema": "El pequeño",
     "texto": "Diminuto y ágil. Se cuela por los pueblos, pero en las rectas largas se queda corto."},
    {"nombre": "Volkswagen Golf GTI Mk1", "traccion": "Tracción delantera", "lema": "El sensato",
     "texto": "Noble y fácil de llevar. Vale igual para repartir pan que para una curva rápida."},
    {"nombre": "Renault 5 GT Turbo", "traccion": "Tracción delantera", "lema": "El nervioso",
     "texto": "El turbo tarda en despertar y luego empuja de golpe. Para quien se fía de sus manos."},
]
USO_INICIAL = 72            # % de desgaste de las ruedas con las que llega
EXPLORAR_EUR_KM = 10
EXPLORAR_CADA_KM = 5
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

RUEDAS_CRONO = ("deportivo", "semislick")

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
    "crono": {"nombre": "Contrarreloj", "carnet": 2, "base": 350, "km": 110, "g": None, "prisa": 2.0, "xp": 110, "ruedas": RUEDAS_CRONO,
              "textos": ["Tramo cronometrado", "Reto del club local"]},
    "vip": {"nombre": "Chófer VIP", "carnet": 3, "base": 900, "km": 230, "g": 0.35, "prisa": 1.6, "xp": 150,
            "precio_min": 70_000, "textos": ["Jefe de equipo camino del hotel", "Inversora con poca paciencia"]},
}

# ---- Ruedas. vida: km a ritmo tranquilo. confort: cuánto notan los clientes una brusquedad.
# tierra: multiplica el desgaste fuera del asfalto; asfalto: lo mismo sobre él.
NEUMATICOS = {
    "economico": {"nombre": "Económico", "precio": 180, "vida": 150, "confort": 1.0, "tierra": 2.2, "asfalto": 1.0,
                  "texto": "Barato y duradero."},
    "turismo": {"nombre": "Turismo", "precio": 360, "vida": 110, "confort": 0.8, "tierra": 2.2, "asfalto": 1.0,
                "texto": "Los pasajeros notan un 20 % menos las brusquedades."},
    "deportivo": {"nombre": "Deportivo", "precio": 720, "vida": 75, "confort": 1.0, "tierra": 2.5, "asfalto": 1.0,
                  "texto": "Da acceso a las contrarreloj."},
    "semislick": {"nombre": "Semislick", "precio": 1300, "vida": 40, "confort": 1.3, "tierra": 3.0, "asfalto": 1.0,
                  "texto": "Contrarreloj con un 20 % más de premio. Dura muy poco."},
    "mixto": {"nombre": "Mixto de rally", "precio": 640, "vida": 90, "confort": 1.1, "tierra": 0.6, "asfalto": 1.3,
              "texto": "Obligatorio en los rallys. Aguanta la tierra."},
}
PREMIO_SEMISLICK = 1.2
USO_ILEGAL = 80             # % de desgaste que ya multa la policía
USO_MAXIMO = 100            # a partir de aquí el coche no trabaja

# ---- Daños y servicios
DANO_MULTA = 120            # daño pendiente que la policía considera peligroso
GRUA_BASE, GRUA_KM, GRUA_RECARGO = 150, 30, 1.25

# ---- Tráfico. Tramos de exceso (km/h sobre el límite) y euros.
MARGEN_RADAR = 6
MULTAS = ((10, 40), (20, 90), (30, 200), (40, 350), (60, 600), (1000, 1000))
MULTA_CONTROL = 450
MULTA_RUEDAS, MULTA_DANOS = 180, 220
EMBARGO_KM, EMBARGO_RECARGO = 40, 1.5
PATRULLAS = 6
PATRULLAS_S = 600           # cada cuánto cambian de sitio, conduciendo
PROB_CONTROL = 0.5          # el resto son radares móviles, que no avisan

# ---- Rally
RALLY_KMH = 60              # ritmo de referencia; luego se adapta al jugador
RALLY_PUESTOS = (1.8, 1.3, 1.0, 0.6, 0.4, 0.25)
RALLY_BASE, RALLY_KM, RALLY_XP = 350, 260, 130
RALLY_RECONOCER_KM = 70
RALLY_GOLPE_S = 5
RIVALES = ("Krüger", "Nyström", "Baptiste", "Fontana", "Okafor", "Lindqvist", "Saarinen", "Weber")

# ==== Calle: gasolina, puntos, persecuciones y zonas de velocidad media (calle.py)
DEPOSITO = 45               # litros de la carrera, no del juego
CONSUMO = 4                 # cuánto multiplica el gasto real: una sesión corta también pide repostar
RESERVA = 8
GRUA_LITROS = 10
PUNTOS = 12
PUNTOS_VUELTA = 4           # con estos vuelven los pasajeros después de perderlos todos
PUNTOS_KM = 30              # km sin infracciones para recuperar uno
PUNTOS_EXCESO = ((20, 0), (30, 2), (40, 3), (60, 4), (1000, 6))
PUNTOS_CONTROL, PUNTOS_HUIDA = 4, 6
CURSO_EUR, CURSO_M, CURSO_PUNTOS = 600, 5000, 6
CON_PASAJEROS = ("taxi", "prisa", "vip", "adrenalina")
HUIDA_M, HUIDA_LIBRE_S, HUIDA_S = 1500, 20, 240     # a qué distancia, cuánto tiempo y con qué límite se les despista
HUIDA_MULTA, HUIDA_XP = 400, 60
PREMIO_ZONA = (400, 800, 1600)

# ==== Mercado: ocasión, seguros, garajes y graneros (mercado.py)
OCASION_COCHES, OCASION_KM = 4, 100     # la lista cambia cada semana o cada tantos km, lo que llegue antes
OCASION_REVISAR = 90
OCASION_ITV = 250
SED = 1.5                   # consumo de un motor cascado
SEGURO_KM = 100
SEGUROS = {
    "basico": {"nombre": "Básico", "prima": 0.003, "minimo": 40, "grua": 0.0, "taller": 1.0,
               "texto": "La salida de la grúa es gratis. Las reparaciones las pagas tú."},
    "total": {"nombre": "Todo riesgo", "prima": 0.012, "minimo": 120, "grua": 0.0, "taller": 0.2,
              "texto": "Grúa gratis y solo pagas el 20 % de cada reparación."},
}
PLAZAS = 3                  # las que presta Lola en el patio
GARAJES = [
    {"id": "z_mp_herschbroich", "nombre": "Cobertizo de Herschbroich", "plazas": 2, "precio": 15_000},
    {"id": "z_mp_kottenborn", "nombre": "Nave de Kottenborn", "plazas": 4, "precio": 45_000},
    {"id": "z_mp_wimbach", "nombre": "Granja de Wimbach", "plazas": 8, "precio": 120_000},
    {"id": "z_mp_honerath", "nombre": "Cochera de Honerath", "plazas": 15, "precio": 300_000},
    {"id": "z_mp_adenau", "nombre": "Almacén de Adenau", "plazas": 50, "precio": 900_000},
]
GRANERO_KM = (3, 10, 20, 35, 50, 70)    # km de carretera descubiertos que dan cada pista
GRANERO_COCHES = ("Toyota AE86 Sprinter Trueno", "Alfa Romeo 75 Turbo Evoluzione", "Datsun 240Z",
                  "Ford Escort RS Cosworth", "Lancia Delta HF Integrale Evo II", "Alfa Romeo Giulia Sprint GTA")
RESTAURAR, CHATARRA = 0.3, 0.1          # partes del precio de catálogo

# ==== Historia y temporadas (ver guion.py, capitulos.py y temporadas.py)
DEUDA = (2_000, 12_000, 30_000)     # euros de cada aportación al taller de Lola
APORTES = (500, 2_000, 10_000)      # botones para aportar
PASO_XP = 60
TESTIMONIO_SAT = 90                 # satisfacción a partir de la cual el pasajero lo cuenta todo
BUSCAR_ZONA, BUSCAR_M = 900, 45     # radio de la zona de búsqueda y a qué distancia se encuentra el tramo
KRUGER = (1.0, 1.05)                # tiempo de Krüger en los rallys de la historia; 1 es el ritmo del jugador
DUELO, REVANCHA = 1.01, 0.02        # tiempo de Krüger en el duelo, y cuánto afloja tras cada derrota tuya
# Clientes con nombre: cada estrella sube el pago un 5 %.
ESTRELLAS, ESTRELLA_PAGO, CLIENTE_ESPERA = 5, 0.05, 2
# Mejoras del taller. efecto: qué multiplica y por cuánto.
MEJORAS = {
    "cafetera": {"nombre": "Cafetera nueva", "precio": 8_000, "efecto": {"encargos": 1.05},
                 "texto": "Los clientes esperan contentos: los encargos pagan un 5 % más."},
    "elevador": {"nombre": "Segundo elevador", "precio": 40_000, "efecto": {"taller": 0.8},
                 "texto": "Reparar cuesta un 20 % menos en cualquier taller."},
    "camion": {"nombre": "Camión del equipo", "precio": 90_000, "efecto": {"grua": 0.5},
               "texto": "Lola va a buscarte: la grúa cuesta la mitad."},
    "equipo": {"nombre": "Equipo de rally", "precio": 200_000, "efecto": {"rally": 1.25},
               "texto": "Los rallys y las contrarreloj de competición pagan un 25 % más."},
    "tejado": {"nombre": "Tejado sin goteras", "precio": None, "efecto": {"encargos": 1.05},
               "texto": "Los encargos pagan un 5 % más. No se compra: alguien tendrá que subirse a una escalera."},
}
# Medallas del cuaderno, en km/h de media por tramo. El oro es el tiempo de Lola y Krüger.
CUADERNO_KMH = (45, 55, 64)
# nivel -> premio. Después del último, el mismo cada diez niveles.
PREMIOS_NIVEL = {5: 5_000, 10: 20_000, 15: 50_000, 20: 100_000, 30: 250_000, 40: 500_000, 50: 1_000_000}
TROFEO_DESDE, TROFEO_PRECIO = 600_000, 0.1
CRONO_KMH = 80                      # ritmo de referencia en las contrarreloj por carretera
PUNTOS_LIGA = (10, 8, 6, 5, 4, 3, 2, 1)
TEMPORADA_PREMIO, TEMPORADA_TOPE = 12_000, 120_000      # por número de temporada, hasta el tope
COPA_PREMIO, COPA_EIFEL_PREMIO = 15_000, 250_000
REPARTO_PREMIO = (1.0, 0.5, 0.3, 0.2, 0.1, 0.1, 0.1, 0.1)
RIVAL_PRINCIPAL, RIVAL_MEJORA = 1.03, 0.008     # su tiempo en la temporada 1 y cuánto baja en cada una
