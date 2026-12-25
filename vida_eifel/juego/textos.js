/*
 * Textos largos de Vida Eifel: bienvenida, ayuda y consejos. Va aparte de vida.js para que
 * traducir el mod sea añadir otro fichero como este. Los de la misión están en historia.py.
 */
(function () {
    "use strict";
    window.VidaEifelTextos = {
        bienvenida: [
            { titulo: "Te doy la bienvenida al Eifel", quien: true, parrafos: [
                "Hola, soy Lola. Llegué de Cádiz para un fin de semana de tandas y llevo quince años arreglando coches a dos curvas del circuito.",
                "Dicen que buscas trabajo y que te gusta conducir. Aquí hay de sobra de las dos cosas: recados, clientes con prisa, rallys en el monte y una carretera mejor que la anterior.",
                "Yo te dejo un coche para empezar. Lo que consigas después depende de ti."
            ] },
            { titulo: "Cómo te ganas la vida", tarjetas: [
                { titulo: "Trabaja", texto: "Reparte paquetes, lleva pasajeros y transporta cosas frágiles. Cuanto mejor conduces, más cobras." },
                { titulo: "Progresa", texto: "Saca carnets con pruebas de conducción. Cada carnet abre coches y trabajos mejores." },
                { titulo: "Compra", texto: "Cada marca se vende en un concesionario del mapa. Vas hasta allí, paras y te llevas el coche." },
                { titulo: "Compite", texto: "Corre rallys en caminos de tierra, supera retos de velocidad y graba tus propios tramos." }
            ] },
            { titulo: "Aquí hay normas", tarjetas: [
                { titulo: "Cuida el coche", texto: "Las ruedas se gastan y los golpes se quedan. Todo se arregla en el taller, y se paga." },
                { titulo: "Respeta los límites", texto: "Hay radares fijos y patrullas que cambian de sitio. Una multa sin pagar te impide comprar coches." },
                { titulo: "Para en los controles", texto: "Si la policía te da el alto, detente junto a la patrulla. Miran ruedas, daños y multas." },
                { titulo: "Mira el panel", texto: "Al conducir ves el límite, la flecha al destino y tu misión. Desde ahí abres la carrera con una tecla." }
            ] }
        ],
        dificultades: [
            ["relajado", "Relajado", "Los trabajos pagan un 30 % más. Para disfrutar del paisaje."],
            ["normal", "Normal", "El equilibrio recomendado."],
            ["duro", "Duro", "Los trabajos pagan un 20 % menos. Cada rueda cuenta."]
        ],
        ayuda: [
            ["inicio", "Primeros pasos", [
                ["Elige el coche en el juego", "Vida Eifel reconoce el coche que conduces. Cuando compres uno aquí, selecciónalo también en el juego y entra en el mundo abierto."],
                ["Deja que te sitúe", "El primer kilómetro por carretera sirve para comprobar el mapa. Después aparecen talleres, concesionarios, radares y rallys."],
                ["Sigue a Lola", "La misión principal está en Inicio y también en el panel mientras conduces. Puedes saltarla cuando quieras."],
                ["Solo en el free roam", "En los circuitos y en las sesiones online la carrera se para sola. En el free roam puedes pararla tú con Pausar, arriba."]]],
            ["encargos", "Encargos", [
                ["Cómo se hacen", "Acepta uno, sigue la flecha hasta la recogida y para el coche. Haz lo mismo en el destino."],
                ["De qué depende el pago", "Baja con los golpes, las brusquedades y los retrasos. Por encima del 90 % de satisfacción hay propina."],
                ["Paradas de taxi", "Son los puntos de encuentro del mapa. Aparca en uno y tendrás clientes, aunque no tengas el Carnet B."],
                ["Coche de alquiler", "Puedes trabajar con un coche que no es tuyo si tu carnet lo cubre, pero cobras el 60 % y pagas parte de los golpes."],
                ["Tipos", "Reparto desde el principio. El taxi, en las paradas; con el Carnet B, en cualquier sitio, y también carga frágil, contrarreloj con el A y chófer VIP con el Internacional."]]],
            ["coche", "Coche y taller", [
                ["Ruedas", "Se gastan con los kilómetros, las curvas fuertes y la tierra. El porcentaje es lo que les queda: al 20 % la policía multa y al 0 % nadie te contrata."],
                ["Dónde se arregla", "Parado en un taller del mapa, o en el garaje del juego con el botón Vida Eifel. Si hace falta, el panel dice cuál es el más cercano."],
                ["Daños", "Se acumulan hasta que los reparas en un taller. Arreglar el coche en el juego no borra los de la carrera."],
                ["Gasolina", "Tu coche gasta depósito al conducir. Llénalo parado en una gasolinera: vacío, no hay trabajo."],
                ["Seguro", "Se contrata en Garaje para 100 km. El básico paga la grúa y el de todo riesgo, además, el 80 % del taller."],
                ["Grúa", "Si no puedes llegar al taller, llámala desde Garaje. Es más cara, pero va a cualquier sitio."],
                ["Qué no cambia", "El tipo de rueda y su desgaste afectan a la carrera, no al agarre del coche en el juego."]]],
            ["policia", "Radares y policía", [
                ["Radares fijos", "El panel avisa antes de llegar. Hay un margen de 6 km/h."],
                ["Patrullas", "Son seis y cambian de sitio cada diez minutos más o menos. Unas miden la velocidad sin avisar y otras montan controles."],
                ["Controles", "Para junto a la patrulla unos segundos. Si te lo saltas, empieza la persecución."],
                ["Persecución", "Aléjate 1,5 km del último punto donde te vieron y aguanta unos segundos, lejos de radares y patrullas. Si te paran o tardas 4 minutos: 850 € y 6 puntos."],
                ["Puntos", "Tienes 12. Se pierden con excesos de más de 20 km/h. Sin puntos no llevas pasajeros ni compras coches; se recuperan conduciendo bien o con el curso de Carnets."],
                ["Multas", "Se pagan en Carrera. Si las dejas, a los 40 km te las cobran con un 50 % de recargo."],
                ["No las verás", "Las patrullas son puntos del mapa: no hay coches de policía en la carretera."]]],
            ["rally", "Rally", [
                ["Reconocer", "Recorre el tramo una vez sin prisa para aprenderlo. Si el camino no existe en el juego, pulsa Está cortado."],
                ["Correr", "Necesitas un coche tuyo con neumáticos mixtos. Compites contra los tiempos de cinco rivales que se adaptan a tu ritmo."],
                ["Penalizaciones", "Cada golpe suma 5 segundos. Si te sales del tramo, quedas fuera."],
                ["Tus tramos", "Pulsa Grabar, conduce hasta la meta y vuelve a pulsar. Tiene que medir al menos 800 m."]]],
            ["progreso", "Carnets y dinero", [
                ["Carnets", "Cada uno tiene tres pruebas. Con un bronce en las tres lo consigues; la plata y el oro dan más dinero."],
                ["Nivel", "Sube con la experiencia. Cada nivel mejora un 2 % lo que cobras por los encargos."],
                ["Explorar", "Descubrir carreteras da un poco de dinero y experiencia, y de vez en cuando aparece un reto de velocidad."],
                ["Garajes", "Lola te presta tres plazas. Para tener más coches, compra garajes en los pueblos."],
                ["Vender", "Los coches pierden valor con los kilómetros y los daños."]]],
            ["retos", "Retos y ocasión", [
                ["Velocidad media", "Cruza la zona entera a la mayor media posible. Vale en los dos sentidos."],
                ["Velocidad punta", "Aparecen al descubrir carreteras: pasa por el punto lo más rápido que puedas."],
                ["Coches abandonados", "Al explorar te llegan pistas de seis coches. Encuéntralos y decide si los restauras o los vendes como están."],
                ["Coches de ocasión", "Cuestan menos, pero pueden tener averías ocultas. La revisión te dice la verdad antes de comprar."]]],
            ["historia", "Historia", [
                ["Capítulos", "Empiezan al terminar las lecciones. El paso actual está en Inicio, y en Historia puedes releer lo que ya ha pasado."],
                ["Conversaciones", "Al conducir, los personajes hablan cuando paras. Si abres la carrera, las lees a tu ritmo."],
                ["Pasajeros", "Con más del 90 % de satisfacción cuentan algo más. Si se callan, puedes repetir el viaje."],
                ["Cuaderno", "Cada tramo tiene el tiempo de Lola y Krüger. En las carreras, el panel te canta la siguiente curva."],
                ["Temporadas", "Se abren al terminar la historia. Quien gana una elige un coche trofeo por el 10 % de su precio."]]],
            ["problemas", "Si algo falla", [
                ["La flecha señala al revés", "Pulsa Voltear mapa y flecha en Carrera."],
                ["El taller no me reconoce", "Para del todo dentro del recinto. Si sigue igual, en Carrera puedes usar los servicios en cualquier sitio."],
                ["Hay poco tráfico", "Lo pone el juego, no Vida Eifel. Súbelo en las opciones del free roam, antes de entrar."],
                ["La tecla ya la uso", "Cámbiala en Carrera, en Tecla para abrir."],
                ["No responde", "El programa que lleva la carrera arranca con Windows. Si lo has cerrado, reinicia el ordenador o vuelve a instalarlo."]]]
        ],
        consejos: {
            historia: "El diario, el cuaderno de tramos, tus clientes fijos y el taller de Lola. Nada caduca: ve a tu ritmo.",
            temporada: "Aquí se compite cuando acaba la historia. Mientras, puedes ver a tus rivales y los coches que te faltan.",
            encargos: "Aquí tienes los trabajos cercanos. Mira a qué distancia está la recogida antes de aceptar: el tiempo no corre hasta que recoges.",
            rally: "Los tramos salen ordenados por cercanía. Primero se reconocen y después se corren.",
            retos: "Velocidad media, velocidad punta y coches abandonados. Todo opcional y a tu ritmo.",
            garaje: "Tus coches, su desgaste y sus daños. Se arreglan parado en un taller o en el garaje del juego.",
            tienda: "Mira precios desde cualquier sitio, pero para comprar tienes que ir al concesionario de la marca.",
            lugares: "Todos los sitios del mapa, del más cercano al más lejano. Pulsa Ir y sigue la flecha.",
            carnets: "Cada carnet sube el precio máximo de los coches que puedes conducir y abre trabajos nuevos.",
            mapa: "Tu posición está siempre en el centro. La línea amarilla es el camino a tu destino y los caminos de tierra salen en marrón.",
            carrera: "Tus números, las multas pendientes y los ajustes del modo."
        }
    };
}());
