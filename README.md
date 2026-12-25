![Vida Eifel, modo carrera no oficial para Assetto Corsa EVO](docs/img/portada.jpg)

# Vida Eifel

Modo carrera no oficial para el free roam de **Assetto Corsa EVO**, dentro del propio juego: trabaja, compra coches,
cuídalos, respeta los radares y corre rallys por los caminos del Eifel.

![Bienvenida de Lola](docs/img/bienvenida.png)

> **Estado: 0.4.** La 0.3 ya funciona dentro del juego; lo nuevo de la 0.4 solo está probado con un simulador y con el
> código del cargador de apps. Las capturas son de la vista previa. Lo que falta por confirmar está en [docs/DISENO.md](docs/DISENO.md) y
> **buscamos gente que lo pruebe**: [cómo colaborar](CONTRIBUTING.md).

## Instalar

1. Abre Assetto Corsa EVO al menos una vez y ciérralo.
2. Descarga **VidaEifel-Instalador.exe** de la [última versión](https://github.com/Prinx3D/vida-eifel/releases) y ábrelo.
   Windows avisará de que no conoce al autor: **Más información → Ejecutar de todas formas**.
3. Abre el juego como siempre.

No hay que abrir nada más. El programa que lleva la carrera arranca oculto con Windows y espera a que abras el juego.
Se desinstala desde *Aplicaciones* de Windows; la partida se conserva en `%LOCALAPPDATA%\VidaEifel`.

## Dónde está en el juego

| Lugar | Qué aparece |
| --- | --- |
| Menú principal y menú de pausa | Botón **VIDA EIFEL** |
| Conduciendo | Panel con límite de velocidad, tarea, flecha y radar cercano. Tecla **J** para abrir la carrera |
| Garaje del juego | Botón para cambiar ruedas y reparar (por confirmar en el juego) |

Es opcional: no cuenta nada hasta que empiezas la carrera, se para sola en los circuitos y puedes pausarla.
El panel se arrastra con el ratón. La tecla se cambia en *Carrera*.

## Cómo se juega

| | |
| --- | --- |
| ![Elección del primer coche](docs/img/coche.png) | ![Misión principal](docs/img/mision.png) |
| ![Historia](docs/img/historia.png) | ![Temporada](docs/img/temporada.png) |

- **Al empezar**, Lola te cuenta de qué va esto, eliges uno de cuatro coches modestos y te enseña el oficio en siete
  lecciones. Se pueden saltar, y todo está explicado también en *Ayuda*.
- **La historia**: cinco capítulos y un epílogo sobre el taller de Lola y lo que pasó en un tramo hace quince años.
  Avanza a tu ritmo entre trabajo y trabajo, y también se puede saltar.
- **Temporadas**: al terminar la historia, ligas de seis pruebas y copas del festival contra siete rivales.
- **El primer kilómetro** por carretera sirve para comprobar que el mapa del mod coincide con el del juego. Entonces se
  activa todo lo que depende del lugar.
- **Encargos**: reparto, taxi, carga frágil, contrarreloj, chófer. Aparca en un punto de encuentro y tendrás clientes de taxi. Sin coche propio trabajas de alquiler y cobras el 60 %.
- **Concesionarios**: cada marca se vende en un sitio del mapa. Hay que ir y parar para comprar o vender.
- **Ruedas**: se gastan según los kilómetros, la conducción y el terreno. Cinco tipos, que se cambian en el taller.
  Cuando les queda un 20 % la policía multa; al 0 % el coche no trabaja.
- **Daños**: se acumulan hasta que los reparas en un taller. Si no puedes llegar, la grúa cobra más.
- **Radares y multas**: 20 radares fijos avisados en el panel y patrullas con radar que no avisan. Las multas sin pagar
  impiden comprar coches y a los 40 km se embargan con recargo.
- **Controles de policía**: cuando el panel lo pida, para junto a la patrulla. Miran ruedas, daños y multas. Las seis
  patrullas cambian de sitio cada 10 minutos de conducción, más o menos.
- **Persecución**: si te saltas un control, aléjate y evita que te vuelvan a ver, o te costará 850 € y seis puntos.
- **Puntos**: doce en el carnet. Sin ellos no llevas pasajeros ni compras coches; se recuperan conduciendo bien o con un
  curso.
- **Gasolina y seguro**: el depósito se llena parado en una gasolinera. El seguro abarata la grúa y las reparaciones.
- **Rally**: 27 tramos de tierra. Primero se reconocen, después se corren contra cinco rivales por tiempo, con coche
  propio y neumáticos mixtos. También puedes grabar tus propios tramos.
- **Carnets**: doce pruebas que abren coches más caros.
- **Retos**: zonas de velocidad media, retos de velocidad punta y coches abandonados que se encuentran explorando.
- **Ocasión y garajes**: coches usados con averías ocultas, y garajes en los pueblos para que te quepan más.

Todo se pausa en las sesiones online.

## Si algo no va

- **No sale el botón**: el juego se ha actualizado y el cargador de apps aún no. Vuelve a abrir el instalador y acepta
  actualizar el cargador.
- **La flecha señala al revés**: *Carrera → Voltear mapa y flecha*.
- **Hay poco tráfico**: lo decide el juego. Súbelo en las opciones del free roam.
- **Los talleres no te reconocen**: *Carrera → Servicios* permite usarlos en cualquier sitio.
- **Ayudar a ajustarlo**: *Carrera → Grabar diagnóstico* guarda un CSV de tres minutos junto a la partida.

## Colaborar

Empieza por [CONTRIBUTING.md](CONTRIBUTING.md): hay tareas para quien programa y para quien no.

Python 3.10 o posterior, sin dependencias.

```bash
python -m vida_eifel --simular
```

```bash
python -m unittest discover -s tests
```

`--simular` conduce solo por las carreteras del Eifel y abre en el navegador la misma pantalla que se ve en el juego.

Qué está hecho, qué falta por comprobar y qué viene después: [hoja de ruta](docs/HOJA_DE_RUTA.md). ¿Tienes una idea?
[Propónla con la plantilla](https://github.com/Prinx3D/vida-eifel/issues/new?template=idea.yml). Cambios:
[CHANGELOG.md](CHANGELOG.md).

## Licencia

[GPL-3.0](LICENSE), que es la que exigen los datos del mapa. Puedes usarlo, modificarlo y repartirlo si mantienes la
licencia y el código abierto. Créditos en [docs/CREDITOS.md](docs/CREDITOS.md).

Proyecto de aficionados, sin relación con KUNOS Simulazioni ni con las marcas que aparecen.
