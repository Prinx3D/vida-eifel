# Hoja de ruta

Qué hay, qué falta por confirmar y hacia dónde va Vida Eifel. No lleva fechas: es un orden, no una promesa.

> **La 0.3 ya se ha probado dentro del juego y, en general, funciona.** Falta confirmarla punto por punto. *Hecho*
> significa que está programado y probado con el simulador, la vista previa y el código del cargador de apps; la 0.4
> todavía no se ha probado en Assetto Corsa EVO.

Las ideas marcadas con ★ son las pedidas para el modo; el resto son propuestas.

## Hecho

Programado. Lo de la 0.4, **sin probar en el juego real**.

- [x] 0.1: economía, encargos, pruebas de carnet, compra de coches, progresión y retos de velocidad.
- [x] 0.2: integrado en los menús del juego con un solo instalador.
- [x] 0.2: compra en los concesionarios del mapa.
- [x] 0.2: talleres, desgaste de ruedas y cinco tipos de neumático.
- [x] 0.2: reparación obligatoria de los daños.
- [x] 0.2: radares con multas.
- [x] 0.2: controles rutinarios y patrullas que cambian de sitio.
- [x] 0.2: rallys en caminos de tierra y tramos propios.
- [x] 0.3: bienvenida, instrucciones, ayuda y consejos en cada apartado.
- [x] 0.3: misión principal de presentación y primer coche a elegir entre cuatro.
- [x] 0.3: interfaz con la fuente, la escala y los colores del juego, según los documentan otros mods.
- [x] 0.3: repositorio preparado para colaborar.
- [x] 0.4: repostar pagando en las gasolineras del mapa.
- [x] 0.4: carnet por puntos y curso para recuperarlos, sin bloquear la historia.
- [x] 0.4: persecución si te saltas un control, con tiempo para despistarla.
- [x] 0.4: zonas de velocidad media, además de los retos puntuales.
- [x] 0.4: coches de ocasión que rotan cada semana, con kilómetros y taras.
- [x] 0.4: coches abandonados en graneros, con pistas al explorar.
- [x] 0.4: seguro del coche y garajes comprables.

Hecho y comprobado, porque no depende del juego:

- [x] ★ Publicar el proyecto. Darlo a conocer está en *Siguiente*.

## Por comprobar en el juego

Aquí es donde más ayuda hace falta. Si pruebas algo, funcione o no,
[cuéntalo](https://github.com/Prinx3D/vida-eifel/issues/new/choose). El detalle técnico está en
[DISENO.md](DISENO.md#por-confirmar-en-el-juego-real).

- [ ] El instalador deja el modo listo en un PC con el juego. En Windows sin el juego ya pasa la prueba automática.
- [ ] El botón **VIDA EIFEL** aparece en el menú principal y en el de pausa.
- [ ] La tecla J abre la carrera y no choca con otra.
- [ ] El panel de conducción se actualiza sin tirones.
- [ ] El mapa coincide: tras conducir un poco sale el aviso «Situado en el mapa».
- [ ] La flecha señala hacia el lado correcto.
- [ ] Los daños y el desgaste de ruedas suben a un ritmo creíble.
- [ ] Los cuatro coches iniciales se pueden usar en el free roam sin haberlos comprado en el juego.
- [ ] Los caminos de tierra de los rallys son transitables.
- [ ] Las gasolineras y los garajes del mapa se reconocen al parar en ellos.
- [ ] El depósito baja a un ritmo creíble.
- [ ] Una persecución se puede ganar, pero cuesta.
- [ ] Las zonas de velocidad media empiezan y acaban donde dice el mapa, y sus medallas son alcanzables.
- [ ] Se puede llegar a los seis coches abandonados.
- [ ] ★ La interfaz se parece a la del juego. Hay que compararla con capturas de sus menús y afinarla.

## Siguiente

Lo primero es arreglar lo que falle en el bloque anterior. Después, ideas que no dependen de controlar el juego:

- [ ] Publicar una versión que se pueda descargar sin cuenta de GitHub.
- [ ] ★ Dar a conocer el proyecto en la comunidad hispana.

## Más adelante

Ideas grandes, o que necesitan que lo anterior esté asentado:

- [ ] ★ Traducir a otros idiomas cuando el modo esté pulido en español.
- [ ] Historia completa, con el guion ya escrito en [HISTORIA.md](HISTORIA.md) (cuenta el final):
  - [ ] Capítulo 1: Quince años de facturas. Va primero, tras corregir lo que falle de la 0.3.
  - [ ] Capítulos 2 a 5 y epílogo. Esperan a confirmar el mapa y los caminos de tierra.
  - [ ] Clientes con nombre y reputación. Un solo sistema, que se estrena en el capítulo 2.
  - [ ] Pilotos rivales que recuerdan los resultados. El mismo sistema sirve para Krüger y para las temporadas.
  - [ ] Mejoras del taller de Lola.
  - [ ] Endgame: colección de coches, premios por nivel, temporadas y copas.
  - [ ] Festival: calendario de eventos por estaciones, con copas de rally y asfalto. Se apoya en las temporadas.
- [ ] Retratos y voz para los personajes.
- [ ] Taller propio. Se decide con las mejoras del de Lola.

Dependen de encontrar una forma segura de hacerlo en el juego, que hoy no conocemos
([límites](DISENO.md#límites-reales)):

- [ ] ★ Coches de policía visibles aparcados en la carretera (hoy son puntos anunciados en el panel). Requiere una forma
      de colocar objetos o coches en el free roam.
- [ ] ★ Que el neumático elegido y su desgaste cambien el agarre real del coche.
- [ ] ★ Rivales en pista en las carreras off-road, además de sus tiempos.
- [ ] GPS del propio juego para llevarte al destino.

## Quién lleva cada parte

El trabajo se reparte en dos áreas para no pisarse. Cada una revisa a la otra.

| Área | Lleva | Revisa |
| --- | --- | --- |
| **Juego** | Instalador, interfaz, mapa, policía, rallys, talleres, fallos, retos, coches de ocasión, seguros, garajes, versiones y esta hoja de ruta | Que la historia encaje con lo que ya funciona y que quepa en pantalla |
| **Historia** | [HISTORIA.md](HISTORIA.md), los textos de los personajes y su código: capítulos, clientes con nombre, rivales, mejoras del taller de Lola, temporadas y copas | Que los textos y las cifras nuevas del juego no contradigan la historia |

Las normas para no chocar están en [CONTRIBUTING.md](../CONTRIBUTING.md#para-no-chocar).

## Proponer una idea

1. Mira si ya está en esta página o en las [incidencias abiertas](https://github.com/Prinx3D/vida-eifel/issues).
2. Abre la [plantilla **Idea**](https://github.com/Prinx3D/vida-eifel/issues/new?template=idea.yml). Hace falta una
   cuenta de GitHub.
3. Cuenta **qué propones** y, si puedes, **qué aporta al jugador**. Una idea por incidencia.

Si ya está apuntada, comenta en su incidencia o abre una para desarrollarla. Las aceptadas se añaden a *Siguiente* o a
*Más adelante*, y pasan a *Hecho* cuando están programadas. Para errores usa la
[plantilla **Algo falla**](https://github.com/Prinx3D/vida-eifel/issues/new?template=fallo.yml).
