"""Guion de la historia: capítulos, clientes, rivales y textos. Aquí no hay lógica (ver capitulos.py y temporadas.py).

Cada texto es [quién, frase]; sin nombre es narración. El argumento completo está en docs/HISTORIA.md.
Tipos de paso:
  hablar      se cumple leyendo la escena ("taller": hay que estar en uno)
  viaje       encargo de historia, con cliente o carga propios
  carnet      tener el carnet n          trabajos    completar n encargos
  aportar     llegar a esa parte de la deuda
  reconocer   n tramos nuevos            rally       terminar un rally ("kruger": corre él; "ganar": por delante)
  buscar      encontrar el tramo del accidente
  accidente   reconocerlo                duelo       ganar a Krüger en él
  grabar      grabar un tramo propio
"""
L, K, H, F, M, B = "Lola", "Krüger", "Hilde", "Falk", "Matthias", "Brandt"
N = ""                                  # narración

PAPEL = {L: "mecánica", K: "piloto", H: "vecina", F: "periodista", M: "mecánico", B: "inversora"}

# Lugares del mapa que usa la historia.
CASA_LOLA, CASA_KRUGER = "g_tf_garage", "g_gp_fahrerlager"

CAPITULOS = [
    {"titulo": "Quince años de facturas", "pasos": [
        {"id": "1.1", "tipo": "hablar", "titulo": "Correo certificado", "objetivo": "Lee la carta que ha llegado al taller",
         "boton": "Guardar la carta",
         "inicio": [[L, "Ha venido el cartero y no traía recambios. Léela tú, que yo ya la he leído cuatro veces y sigue "
                        "diciendo lo mismo."],
                    [K, "Lola: vendo mi mitad del taller. Hay una oferta. Por contrato, tú tienes preferencia si la igualas. "
                        "El tejado sigue goteando. Deberías mirarlo. K. Krüger."],
                    [L, "Quince años sin una palabra y me escribe para hablarme del tejado."]]},
        {"id": "1.2", "tipo": "viaje", "titulo": "Las cuentas claras", "objetivo": "Recoge las piezas para el taller",
         "encargo": "reparto", "texto": "Piezas para el taller de Lola", "de": "z_poi_tyretrade", "a": CASA_LOLA,
         "inicio": [[L, "Te debo una explicación. Lo que te pagué por las lecciones era lo último que quedaba en la caja. No "
                        "pongas esa cara, ha sido mi mejor inversión del año. Tampoco había otra."],
                    [L, "Tengo tres coches en el elevador y ninguna pieza para arreglarlos. Tráeme la primera y empezamos a "
                        "cobrar."]]},
        {"id": "1.3", "tipo": "viaje", "titulo": "Frágil, como yo", "objetivo": "Trae el parabrisas sin dar un golpe",
         "encargo": "fragil", "texto": "Un parabrisas para el taller de Lola", "de": "z_gas_nordschleife", "a": CASA_LOLA,
         "sin_golpes": True,
         "inicio": [[L, "Esto es un parabrisas. Si llega entero, es una factura. Si llega en trozos, es un mosaico."]],
         "llegar": [[L, "Ni un arañazo. Conozco a uno que no habría llegado ni a la primera curva. Bueno, llegar, llegó."]],
         "repetir": [[L, "Precioso mosaico. ¿Probamos otra vez, pero con parabrisas?"]]},
        {"id": "1.4", "tipo": "aportar", "titulo": "La primera piedra", "objetivo": "Haz tu primera aportación al taller",
         "inicio": [[L, "No te lo voy a pedir. Solo voy a dejar esta lata encima de la mesa y a mirar hacia otro lado."]],
         "fin": [[L, "Lo apunto todo, ¿eh? Esto no es un regalo. Desde hoy, una parte de las goteras es tuya."]]},
        {"id": "1.5", "tipo": "carnet", "n": 1, "titulo": "Coche de cortesía", "objetivo": "Consigue el Carnet B",
         "inicio": [[L, "Los clientes preguntan si tenemos coche de cortesía. Les he dicho que sí. Eres tú. Sácate el Carnet B "
                        "antes de que alguien lo compruebe."]],
         "fin": [[L, "Buscando los papeles del taller he encontrado una libreta vieja. No es nada. Déjala donde estaba."],
                 [N, "La libreta se queda encima de la mesa. En la tapa pone: «Notas. L. y K.»"]]},
    ]},
    {"titulo": "El cuaderno", "pasos": [
        {"id": "2.1", "tipo": "viaje", "titulo": "Servicio puerta a puerta", "objetivo": "Lleva a casa a la señora Hilde",
         "encargo": "taxi", "cliente": H, "texto": "Hilde vuelve a casa con la compra", "de": "z_rest_cockpit",
         "a": "z_mp_herschbroich",
         "inicio": [[L, "Tu primera clienta. Lleva huevos, así que ya sabes: si oyes un crujido, no ha sido el coche."]],
         "recoger": [[H, "¿Tú trabajas con Lola? Qué chica. Antes pasaba por aquí muy deprisa. Y gritando."]],
         "llegar": [[H, "Dile que aún le guardo el tarro de mermelada. Se fue sin él el día del accidente."]],
         "extra": [[H, "Yo estaba en el huerto. La oí gritar «¡izquierda!» con toda el alma. Después, nada. Los pájaros "
                       "tampoco."]]},
        {"id": "2.2", "tipo": "hablar", "taller": True, "titulo": "La libreta que no era nada",
         "objetivo": "Vuelve a un taller y habla con Lola", "boton": "Preguntar por el accidente",
         "fin": [[L, "¿Gritando? Cantando, se dice cantando. Yo era copiloto. Leía la carretera en voz alta para que otro la "
                     "condujera."],
                 [L, "Venga, ábrela. Cada página es un tramo. Quince años sin que nadie las compruebe: lo mismo ahora hay una "
                     "rotonda."]]},
        {"id": "2.3", "tipo": "reconocer", "n": 2, "titulo": "Letra de médico", "objetivo": "Reconoce dos tramos nuevos",
         "inicio": [[L, "Ve despacio y dime si las notas siguen valiendo. «D» es derecha, «I» es izquierda y la mancha es "
                        "café."]],
         "cada": [[[L, "Derecha larga, no cortes. ¿Sigue ahí la piedra? Esa piedra nos costó un retrovisor y una cena."]],
                  [[L, "Aquí ganamos por dos segundos. Krüger sonrió. Hay una foto, si no, no me creería nadie."]]]},
        {"id": "2.4", "tipo": "viaje", "titulo": "Fuentes cercanas", "objetivo": "Lleva al periodista a su hotel",
         "encargo": "taxi", "cliente": F, "texto": "Falk vuelve al hotel con resaca", "de": "z_rest_pistenklause",
         "a": "z_hotel_nordschleife",
         "inicio": [[L, "A este llévalo tú. Si lo llevo yo, no llega."]],
         "recoger": [[F, "Sin curvas, por favor. Anoche entrevisté a un barril."]],
         "llegar": [[F, "¿El taller de Lola? Yo cubrí aquello. «Error de la copiloto.» Portada."]],
         "extra": [[F, "Le pregunté a Krüger si había fallado la nota. No contestó. Lo tomé por un sí. Era joven y cerrábamos "
                       "a las ocho."]]},
        {"id": "2.5", "tipo": "rally", "titulo": "Dorsal prestado", "objetivo": "Termina un rally",
         "inicio": [[L, "El domingo se corre. Monta ruedas mixtas y lleva el cuaderno. No tienes que ganar. Bueno, no tienes "
                        "que decirme que no querías ganar."]],
         "fin": [[L, "Has cogido la tercera curva como venía en la nota. Se me había olvidado que alguien podía hacer eso."],
                 [L, "¿La última página? No está. Se caería."],
                 [N, "No se ha caído. En el lomo queda una tira de papel: alguien la arrancó con cuidado."],
                 [K, "Buen tiempo. Esas notas no son tuyas. K."],
                 [N, "La nota estaba bajo el limpiaparabrisas, con letra muy recta."]]},
    ]},
    {"titulo": "El alemán", "pasos": [
        {"id": "3.0", "tipo": "trabajos", "n": 2, "titulo": "Mientras tanto", "objetivo": "Completa dos encargos",
         "inicio": [[L, "Déjame pensar en esa nota. Tú sigue con los recados, que las facturas no leen correspondencia."]]},
        {"id": "3.1", "tipo": "carnet", "n": 2, "titulo": "Letra muy recta", "objetivo": "Consigue el Carnet A",
         "inicio": [[L, "«Esas notas no son tuyas.» Claro que no. Son mías. La mitad de la libreta la pagó él, eso sí. La mitad "
                        "de las tapas."],
                    [L, "Con Krüger no se discute, se le gana. Y para eso te hace falta el Carnet A."]]},
        {"id": "3.2", "tipo": "rally", "kruger": True, "titulo": "Cortesía profesional",
         "objetivo": "Termina un rally en el que corre Krüger",
         "inicio": [[L, "Se ha apuntado. Casco gris, coche limpio, cara de estar rellenando un impreso. No tiene pérdida."]],
         "fin": [[K, "Frenas tarde y corriges bien. Lola te habrá dicho que es al revés."],
                 [K, "Tengo un equipo, un camión y un taller sin goteras. Hay sitio para ti. Piénsalo."],
                 [L, "¿Te ha ofrecido trabajo? Paga bien y es puntual. Te lo digo yo, que lo aguanté seis años."],
                 [L, "Haz lo que quieras, ¿eh? Yo tengo mucho lío. Llevo una hora ordenando este tornillo."]]},
        {"id": "3.3", "tipo": "viaje", "titulo": "El que apretaba las tuercas",
         "objetivo": "Lleva a Matthias a los boxes antes de que empiece su turno",
         "encargo": "prisa", "cliente": M, "texto": "Matthias llega tarde a los boxes", "de": "z_mp_drees",
         "a": CASA_KRUGER,
         "inicio": [[L, "Matthias fue nuestro mecánico. Llega tarde desde que lo conozco. Corre, pero que no se te caiga."]],
         "recoger": [[M, "¡Arranca, arranca! ¿Este coche es del patio de Lola? Entonces los frenos están bien. Lo demás, ya "
                         "veremos."]],
         "llegar": [[M, "Krüger no volvió a llevar copiloto. El asiento sigue montado, vacío. Una vez dejé encima mi chaqueta y "
                        "me la devolvió doblada, sin decir nada."]],
         "extra": [[M, "Al día siguiente del accidente volvió al tramo, a pie y solo. Regresó de noche. Le pregunté qué había "
                       "visto y me dijo: «Una curva»."]]},
        {"id": "3.4", "tipo": "aportar", "titulo": "Otra vez la lata", "objetivo": "Haz tu segunda aportación al taller",
         "inicio": [[L, "He pagado al de los recambios. Me ha dado la mano y todo. Creo que estaba comprobando que era yo."]],
         "fin": [[L, "Con esto llegamos a la mitad de la mitad. Suena a poco, pero hace un mes teníamos la mitad de nada."]]},
        {"id": "3.5", "tipo": "rally", "kruger": True, "ganar": True, "titulo": "Por delante",
         "objetivo": "Termina un rally por delante de Krüger",
         "inicio": [[L, "No hace falta que ganes la carrera. Hace falta que, cuando él mire la lista, tenga que mirar hacia "
                        "arriba."]],
         "repetir": [[L, "Por detrás. No pasa nada. Frena igual y arrepiéntete menos."]],
         "fin": [[L, "¿Qué cara ha puesto? ¿Ninguna? Esa es. Esa es la cara."],
                 [K, "Has corrido con sus notas. Todas correctas, supongo. Siempre lo eran."],
                 [K, "Pregúntale por la última página."],
                 [N, "Se marcha sin esperar respuesta. En su coche, el cinturón del copiloto está abrochado sobre un asiento "
                     "vacío."]]},
    ]},
    {"titulo": "La página arrancada", "pasos": [
        {"id": "4.0", "tipo": "carnet", "n": 3, "titulo": "Papeles en regla", "objetivo": "Consigue el carnet Internacional",
         "inicio": [[L, "¿Qué página? Ah, esa. Luego. Ha llamado una clienta que solo viaja con chófer de carnet Internacional."],
                    [L, "Sácatelo y hablamos. De la clienta, digo."]]},
        {"id": "4.1", "tipo": "viaje", "titulo": "Una persona con prisa", "objetivo": "Lleva a la señora Brandt a su hotel",
         "encargo": "vip", "cliente": B, "texto": "Brandt va al hotel y no piensa esperar", "de": "z_poi_rsr",
         "a": "z_hotel_congress",
         "inicio": [[L, "Chófer VIP. Espalda recta y ni una palabra de las goteras."]],
         "recoger": [[B, "Tengo once minutos y ninguna opinión sobre el paisaje."]],
         "llegar": [[B, "Voy a comprar medio taller por aquí. El edificio no vale nada. El terreno, sí."]],
         "extra": [[B, "El vendedor es rarísimo. Tres veces le he puesto el contrato delante y tres veces me ha preguntado si "
                       "ella ya había contestado a la carta."]]},
        {"id": "4.2", "tipo": "hablar", "taller": True, "titulo": "La que falta",
         "objetivo": "Vuelve a un taller y pregunta a Lola por la última página", "boton": "Preguntar por la página",
         "fin": [[L, "No se cayó. La arranqué yo."],
                 [L, "Reconocimos el tramo con niebla. Apunté lo que me pareció ver. Al día siguiente la canté, nos salimos y "
                     "me desperté en el hospital."],
                 [L, "Krüger nunca se saltó una nota. Ni una en seis años. Así que la que estaba mal era la nota."],
                 [N, "Saca del mono un papel doblado en cuatro. Los pliegues están casi rotos."],
                 [L, "Quince años a dos curvas del circuito y nunca he vuelto a mirar."]]},
        {"id": "4.3", "tipo": "buscar", "titulo": "Lo que recuerdan los demás", "objetivo": "Encuentra el tramo del accidente",
         "inicio": [[L, "Han cambiado los caminos. Hilde lo vio desde su huerto y Matthias llevó la grúa. Entre los dos tienes "
                        "medio mapa."],
                    [N, "Los testimonios marcan una zona, no un punto exacto. Hay que explorarla."]],
         "fin": [[L, "¿Hay un poste torcido a la entrada? Entonces es ahí. Lo torcimos nosotros."]]},
        {"id": "4.4", "tipo": "viaje", "titulo": "El asiento de la derecha", "objetivo": "Lleva a Lola hasta la entrada del tramo",
         "encargo": "taxi", "cliente": L, "texto": "Lola, en el asiento de la derecha", "de": CASA_LOLA, "a": "tramo",
         "inicio": [[L, "Voy contigo. No digas nada. Y no conduzcas raro por ir yo."]],
         "llegar": [[L, "Has frenado bien. Un poco tarde. Me callo."]],
         "extra": [[L, "He ido todo el camino cantándote las curvas por lo bajo. No se me ha olvidado ni una palabra."]],
         "fin": [[L, "Hasta aquí llego. Toma la página. Yo te espero con el poste."]]},
        {"id": "4.5", "tipo": "accidente", "titulo": "Una curva", "objetivo": "Reconoce el tramo del accidente",
         "inicio": [[N, "La página dice: «Izquierda cerrada. No cortes»."]],
         "fin": [[N, "La curva era a izquierdas. Era cerrada. Y por dentro había una zanja."],
                 [L, "Dímelo rápido."],
                 [N, "Le devuelves la página."],
                 [L, "Cerrada."], [L, "Y la zanja."], [L, "Estaba bien."],
                 [L, "Entonces me oyó. Me oyó y cortó."],
                 [L, "Llévame a casa. No, espera. Llévame a verlo a él."]]},
    ]},
    {"titulo": "Izquierda cerrada", "pasos": [
        {"id": "5.1", "tipo": "viaje", "titulo": "Dos cafés", "objetivo": "Lleva a Lola a ver a Krüger",
         "encargo": "taxi", "cliente": L, "texto": "Lola va a ver a Krüger", "de": "tramo", "a": CASA_KRUGER,
         "llegar": [[K, "Lola. ¿Has mirado el tejado?"],
                    [L, "He mirado la curva."],
                    [N, "Krüger deja la taza en la mesa. Tarda en soltarla."],
                    [L, "Quince años, Krüger. No me expliques nada todavía. Corre. Ese tramo, entero. Si gana mi piloto, tu "
                        "mitad es mía."],
                    [K, "¿Y si gano yo?"],
                    [L, "Entonces firmas con la de las prisas y me lo cuentas igual."]]},
        {"id": "5.2", "tipo": "aportar", "titulo": "Hasta la última tuerca", "objetivo": "Haz la última aportación al taller",
         "inicio": [[L, "No quiero que me regale nada. El día que firme, este taller no le debe un euro a nadie."]],
         "fin": [[L, "Ya está. La lata está vacía y las facturas también. No sabía que se podían vaciar las dos a la vez."]]},
        {"id": "5.3", "tipo": "duelo", "titulo": "Notas", "objetivo": "Gana a Krüger en el tramo del accidente",
         "inicio": [[N, "Lola abre la puerta derecha, se sienta y se abrocha el cinturón. Ha pegado la página al cuaderno con "
                        "cinta de carrocero."],
                    [L, "Si te digo que no cortes, no cortes."]],
         "repetir": [[K, "Otra vez. Yo no tengo prisa. Ya he esperado bastante."]],
         "fin": [[K, "Esta vez no he cortado."]]},
        {"id": "5.4", "tipo": "hablar", "titulo": "Lo que oyó Krüger", "objetivo": "Escucha a Krüger", "boton": "Escuchar",
         "fin": [[K, "La nota estaba bien. Izquierda cerrada, no cortes. La oí perfectamente. Llevo quince años oyéndola."],
                 [K, "Quería ganar dos segundos. Cuando despertaste, el periódico ya lo había contado. Solo tenía que decir "
                     "que no era verdad. Cada día que pasaba era más difícil."],
                 [L, "¿Y la carta?"], [K, "Pensé que vendrías a gritarme."],
                 [L, "Podías haber llamado."], [K, "Sí."],
                 [N, "Firma. Lola lee el papel dos veces, por si acaso."],
                 [L, "No te perdono hoy. Pero el jueves abrimos a las nueve, y el tejado sigue goteando."]]},
    ]},
    {"titulo": "Página nueva", "epilogo": True, "pasos": [
        {"id": "6.1", "tipo": "grabar", "titulo": "Una página en blanco", "objetivo": "Graba tu propio tramo",
         "inicio": [[N, "Jueves, nueve menos cinco. Hay una escalera apoyada en el taller y un alemán encima."],
                    [N, "Falk ha publicado la rectificación, en portada. Hilde ha entregado, por fin, el tarro de mermelada. "
                        "Brandt ha traído su coche a reparar: tiene once minutos. Matthias llega tarde a celebrarlo."],
                    [L, "Toma, el cuaderno. Las páginas escritas son mías. Las que están en blanco, tuyas."]],
         "fin": [[L, "¿Cómo lo vas a llamar? Piénsalo bien, que luego hay que cantarlo."],
                 [N, "En la tapa ya no pone solo «L. y K.». Alguien ha dejado sitio para otra letra."],
                 [K, "He inscrito al equipo en una temporada. Entera. Lola ha dicho que sí, aunque con otras palabras."]]},
    ]},
]

# ---- Clientes con nombre. Tras su capítulo dan más trabajo: primero sus historias y luego viajes sueltos.
CLIENTES = {
    H: {"encargo": "taxi", "tras": "2.1", "texto": "Hilde tiene recados",
        "viajes": [
            {"de": "z_mp_herschbroich", "a": "z_rest_mediterraneo", "texto": "Hilde y seis tarros de mermelada",
             "recoger": [[H, "Seis tarros. Cinco son para vender y uno es para que me preguntes."]],
             "llegar": [[H, "Es de ciruela. La hago desde que me quedé con el huerto y sin nadie a quien reñir."]]},
            {"de": "z_gas_adenau", "a": "z_mp_herschbroich", "texto": "Hilde estrena manguera",
             "recoger": [[H, "Una manguera de treinta metros. Mi vecino tiene una de veinticinco. No es una competición."]],
             "llegar": [[H, "Antes ponía sillas junto a la valla para ver el rally. Las he vuelto a sacar. Hay dos."]]},
            {"de": "z_mp_herschbroich", "a": CASA_LOLA, "texto": "Hilde va a ver a Lola",
             "recoger": [[H, "Hoy no llevo recados. Llevo zapatos buenos."]],
             "llegar": [[H, "Quince años sin venir por no molestar. Qué manera tan tonta de ser educada."]]}],
        "suelto": [[H, "A casa, y sin prisa. Bueno, con un poquito, que quiero contarlo."]]},
    F: {"encargo": "taxi", "tras": "2.4", "texto": "Falk persigue una noticia",
        "viajes": [
            {"de": "z_hotel_nordschleife", "a": "z_poi_burgruine", "texto": "Falk busca un titular",
             "recoger": [[F, "Necesito un titular antes de comer. O una comida que merezca un titular."]],
             "llegar": [[F, "He releído mi crónica del accidente. Tres párrafos, ninguna pregunta. Qué bien escribía."]]},
            {"de": "z_rest_cockpit", "a": "z_hotel_congress", "texto": "Falk y una caja de periódicos viejos",
             "recoger": [[F, "Son los ejemplares de aquel día. No los quiere ni el pescadero."]],
             "llegar": [[F, "Una rectificación ocupa lo mismo que un error. Nadie lo diría, por el tamaño de letra."]]}],
        "suelto": [[F, "Al centro. Si pasamos por algo interesante, frena. Si no, también."]]},
    M: {"encargo": "prisa", "tras": "3.3", "texto": "Matthias llega tarde otra vez",
        "viajes": [
            {"de": "z_mp_welcherath", "a": "g_hist_fahrerlager", "texto": "Matthias ha puesto tres despertadores",
             "recoger": [[M, "¡He puesto tres despertadores! Los tres llevan la misma pila."]],
             "llegar": [[M, "Yo monté el coche de Lola y Krüger. Dos asientos, un solo termo. Así se hacen los equipos."]]},
            {"de": "g_adenau_garage", "a": CASA_KRUGER, "texto": "Matthias y una llave del trece",
             "recoger": [[M, "Es la llave del trece de Krüger. Se la pedí prestada hace once años. ¡Hoy se la devuelvo!"]],
             "llegar": [[M, "Dice que ya se había comprado otra. Y que la ha guardado al lado, para que no esté sola."]]}],
        "suelto": [[M, "¡Vamos, vamos! ¿Qué hora es? No, no me lo digas."]]},
    B: {"encargo": "vip", "tras": "4.1", "texto": "Brandt tiene una reunión",
        "viajes": [
            {"de": "z_hotel_congress", "a": "z_poi_jlr", "texto": "Brandt cierra un trato",
             "recoger": [[B, "Nueve minutos. He reducido la despedida."]],
             "llegar": [[B, "Compro edificios desde hace veinte años. Ninguno me había dado tanta pena derribar por adelantado."]]},
            {"de": "z_poi_rsr", "a": "z_hotel_ferienpark", "texto": "Brandt se toma la tarde libre",
             "recoger": [[B, "Hoy no tengo reunión. No sé qué se hace. Conduzca."]],
             "llegar": [[B, "Me ha sobrado media hora y no me ha pasado nada. No se lo cuente a nadie."]]}],
        "suelto": [[B, "Al destino. Puede hablar durante los semáforos. No hay semáforos."]]},
}

# ---- Rivales de las temporadas, en el orden en que son protagonistas.
RIVALES = {
    "Weber": {"quien": "Reparte pan por la mañana y corre por la tarde. Tu espejo.",
              "hola": "Madrugo a las cuatro, así que a la hora de la carrera ya voy por la merienda. Suerte.",
              "gana": "Hoy el pan ha salido redondo. Y la carrera también.",
              "pierde": "Bien corrido. Mañana te llevo una barra. Bueno, media: he perdido."},
    "Fontana": {"quien": "Celebra las victorias antes de conseguirlas.",
                "hola": "He reservado mesa para celebrar mi título. Estás en la lista, al fondo.",
                "gana": "¡Lo sabía! Lo sabía desde el martes. Tengo la tarta desde el martes.",
                "pierde": "La tarta ya estaba pagada. Ten, le hemos cambiado el nombre."},
    "Okafor": {"quien": "Estudia tus tiempos y te felicita con datos.",
               "hola": "He revisado tus tiempos. Mejoras cada vez que Lola te grita. La correlación es altísima.",
               "gana": "Resultado dentro de lo previsto. Tu margen de mejora también. Lo digo como elogio.",
               "pierde": "Mis datos no contemplaban esto. Voy a necesitar otra columna."},
    "Lindqvist": {"quien": "Nunca golpea el coche. Nunca.",
                  "hola": "Llevo catorce años con el mismo parachoques. Procura no acercarte.",
                  "gana": "Ni un roce. ¿Has visto? Ni uno.",
                  "pierde": "Has ganado. Yo sigo teniendo el parachoques. Cada cual con lo suyo."},
    "Baptiste": {"quien": "Protesta todos los resultados, incluso los que gana.",
                 "hola": "Quiero que conste que protesto. Aún no sé qué, pero que conste.",
                 "gana": "Protesto. He ganado por muy poco y exijo que lo revisen al alza.",
                 "pierde": "Protesto. Has sido más rápido y nadie me había avisado."},
    "Saarinen": {"quien": "Habla una vez por temporada.",
                 "hola": "...",
                 "gana": "Bien.",
                 "pierde": "Muy bien."},
    "Nyström": {"quien": "Leyenda retirada. Vuelve porque ha leído el cuaderno.",
                "hola": "Me retiré porque ya nadie leía bien la carretera. Luego vi vuestro cuaderno.",
                "gana": "Las notas eran perfectas. Has dudado en una. Yo también dudaba en esa.",
                "pierde": "Ahora sí que puedo retirarme. Dale las gracias a la copiloto."},
}

COPA_FINAL = [[L, "Los siete a la vez. Siete. Voy a necesitar otra libreta."],
              [K, "Sobran cinco. Los conozco. Vigila a los dos que no hablan."]]
COPA_GANADA = [[N, "Lola levanta la Copa del Eifel. Pesa más de lo que parece. Krüger sostiene la escalera."],
               [K, "En el taller hay una balda libre. La puse hace un mes."],
               [L, "¿Hace un mes? Pero si aún no habíamos ganado."],
               [K, "No corté."]]

# Una por página del cuaderno: se cuenta al batir el tiempo de Lola y Krüger.
ANECDOTAS = [
    "Aquí Krüger pidió silencio y Lola le leyó la curva en voz baja. Fue el tramo más limpio del año.",
    "La mancha de café es de esta página. Matthias jura que fue un bache.",
    "Lola cantó «derecha» señalando a la izquierda. Krüger giró a la derecha. «Te oigo, no te miro», le dijo.",
    "Se les cruzó una vaca. Krüger frenó, saludó y siguió. Terminaron segundos.",
    "Corrieron con la calefacción atascada al máximo. Era agosto. Ganaron por las ganas de bajarse.",
    "Lola perdió el bolígrafo y escribió esta página con pintalabios de Hilde.",
    "Krüger se detuvo a recoger el retrovisor. «Está pagado», explicó.",
    "Aquí cantaron juntos por primera vez. Una canción de verdad. Lo niegan los dos.",
    "La salida se retrasó una hora. Lola enseñó a Krüger a hacer trampas a las cartas. Perdió ella.",
    "Un espectador les gritó que iban despacio. Era el padre de Krüger.",
    "Se quedaron sin segunda marcha. Krüger no dijo nada. Lola lo notó porque no dijo nada dos veces.",
    "En esta página hay una flor seca. Ninguno de los dos sabe quién la puso. Lo saben los dos.",
    "Ganaron con el parabrisas roto. A Lola le dan la risa los parabrisas desde entonces.",
    "Krüger contó los árboles del tramo. Son 214. Lola pone que son 213, por fastidiar.",
    "Llovió tanto que las notas se corrieron. Lola se las sabía. Tardó años en contárselo.",
    "Falk los fotografió aquí, desenfocados. Es la foto que hay colgada en el taller.",
    "Un control de policía los paró en pleno enlace. El agente quería un autógrafo. De Matthias.",
    "Krüger llegó tarde una sola vez en su vida, a esta salida. Venía de comprar un regalo de cumpleaños.",
    "Lola se mareó en la cuarta curva y siguió cantando. Krüger bajó la ventanilla sin preguntar.",
    "Perdieron por una décima. Cenaron lentejas. Los dos la recuerdan como la mejor cena del año.",
    "Aquí discutieron si era rasante o badén. La nota dice: «cosa».",
    "El premio de este tramo pagó la puerta del taller. Chirría desde el primer día.",
    "Krüger dejó conducir a Lola en el enlace. Cantó él. Fatal.",
    "En el margen hay una lista de la compra: pan, bujías, disculparse con Hilde.",
    "Terminaron con tres ruedas y un aplauso. La cuarta rueda llegó un poco después.",
    "Krüger escribió algo al pie y lo tachó. Al trasluz se lee: «bien cantado».",
    "La última página de aquella temporada. Lola apuntó: «el año que viene, otra vez».",
]

COMPLETA = [[N, "El último hueco del garaje está ocupado. Los 77."],
            [L, "¿Y ahora dónde aparco yo?"]]
