# Colaborar en Vida Eifel

Gracias por querer echar una mano. No hace falta programar: probar el mod y contar qué pasa es lo que más ayuda ahora.

## Sin programar

- **Pruébalo y abre una incidencia** con lo que falle. La plantilla te dice qué datos hacen falta.
- **Envía un diagnóstico**: en *Carrera → Grabar diagnóstico* conduce tres minutos y adjunta el CSV. Contiene la telemetría
  y la posición del coche en el juego, nada de tu ordenador.
- **Corrige el mapa**: talleres, radares o caminos que no existen o están mal colocados.
- **Propón ideas** con la [plantilla *Idea*](https://github.com/Prinx3D/vida-eifel/issues/new?template=idea.yml). Mira
  antes la [hoja de ruta](docs/HOJA_DE_RUTA.md#proponer-una-idea) por si ya está.

## Programando

Hace falta Python 3.10 o posterior. No hay dependencias.

```bash
python -m vida_eifel --simular
```

Eso conduce un coche virtual y abre en el navegador la misma interfaz que se ve en el juego. En
`http://localhost:8723/?pagina=menu` está la versión del menú principal. Antes de enviar un cambio:

```bash
python -m unittest discover -s tests
```

### Dónde está cada cosa

| Quiero cambiar… | Fichero |
| --- | --- |
| Precios, premios, multas, desgaste, coches iniciales | `vida_eifel/reglas.py` |
| Las lecciones del principio | `vida_eifel/historia.py` |
| Los textos de la historia, los clientes y los rivales | `vida_eifel/guion.py` |
| Capítulos, cuaderno y taller de Lola; temporadas y copas | `vida_eifel/capitulos.py`, `vida_eifel/temporadas.py` |
| Bienvenida, ayuda y consejos | `vida_eifel/juego/textos.js` |
| La interfaz | `vida_eifel/juego/vida.js` y `vida.css` |
| El catálogo de coches | `vida_eifel/data/coches.json` |
| Radares, policía, talleres, rallys | `trafico.py`, `taller.py`, `rally.py` |

La arquitectura y sus motivos están en [docs/DISENO.md](docs/DISENO.md).

### Reglas de la casa

- Código, comentarios y textos **en español**. Los idiomas llegarán cuando el mod esté pulido.
- La interfaz corre en Coherent Gameface, no en un navegador: solo flexbox, sin `gap`, sin `:not()`, sin barras de
  desplazamiento y sin red. Una de las pruebas vigila lo más habitual.
- La pantalla mide **120 × 67,5 rem** en cualquier resolución de 16:9. Lo que no quepa se pagina.
- Nada de inyectar código en el juego ni de tocar sus archivos.
- No subas archivos extraídos del juego ni recursos sin licencia compatible.
- Una propuesta por *pull request*, con su prueba si cambia el comportamiento.

### Para no chocar

Las áreas y quién las lleva están en la [hoja de ruta](docs/HOJA_DE_RUTA.md#quién-lleva-cada-parte).

- **Avisa antes de empezar** qué vas a hacer y qué ficheros tocas, y parte siempre de `main` al día.
- `motor.py`, `reglas.py`, `rally.py`, `vida.js` y `vida.css` son **compartidos**: los cambios van en una rama y los
  revisa la otra área antes de llegar a `main`. Solo una rama a la vez toca cada uno.
- **Dinero:** ningún precio, premio ni multa nuevos sin que lo vea la otra área. Van todos en `reglas.py`.
- **Partidas guardadas:** añade claves nuevas y no cambies el significado de las que hay. Una partida de la versión
  anterior tiene que seguir funcionando, y una prueba debe comprobarlo.

Al colaborar aceptas que tu aportación se publique bajo la licencia del proyecto, GPL-3.0.
