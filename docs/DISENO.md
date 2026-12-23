# Diseño

## Decisiones

| Decisión | Motivo |
| --- | --- |
| La interfaz es una app de ACE UI App Loader | El juego dibuja sus menús con HTML y JavaScript, y este cargador permite añadir los nuestros sin tocar sus archivos ni inyectar una DLL |
| La lógica está en un programa aparte y oculto | Las páginas del juego no pueden leer la telemetría completa ni guardar bien una partida |
| Se comunican por ficheros | Las páginas del juego no tienen red (medido por ace-daily-portal) |
| El mapa se valida al conducir | Viene de terceros: solo se usa si el coche circula de verdad por sus carreteras |
| Dinero propio | No se mezcla con la economía ni el perfil del juego |

## Módulos

`estructuras` (memoria compartida) → `telemetria` (normaliza a `Muestra`) → `motor` (estado, encargos y carnets), con
`taller` (garaje, ruedas, averías), `trafico` (límites, radares, policía), `rally`, `historia` (la presentación), `capitulos` y `temporadas`. `mundo` es el mapa de serie y
`carreteras` el grafo aprendido y las rutas. `reglas` contiene todos los números. `puente` habla con el juego,
`instalador` lo coloca todo y `servidor` da la vista previa. La app del juego está en `vida_eifel/juego/`.

## Interfaz

El juego fija `1rem = min(ancho / 120, alto / 67,5)`: la pantalla mide lo mismo en rem en cualquier resolución 16:9, y la
vista previa hace igual. La fuente (Rajdhani) y los colores son los que usan otros mods para imitar los menús. Falta
compararlo con capturas del juego.

Los pasos de la misión se cumplen mirando el estado de la carrera, no pulsando un botón. Los textos largos están en
`juego/textos.js`, y los de la misión en `historia.py`, para poder traducirlos.

## Límites reales

Lo que este mod **no** hace, porque desde fuera del juego no hay una forma conocida y segura:

- **Poner coches de policía visibles.** Las patrullas son puntos del mapa que el panel anuncia.
- **Cambiar el agarre.** Las ruedas gastadas tienen consecuencias en la carrera (contratos, multas, coste), no en la
  física. El tipo elegido aquí tampoco cambia el que monta el juego.
- **Impedir la reparación gratuita del juego.** Los daños que cuenta la carrera no se borran con ella: siguen pendientes
  hasta que pagas el taller.
- **Poner rivales en pista.** En los rallys se compite contra sus tiempos.
- **Impedir usar un coche ajeno.** Se controla no pagándote.

EVO CAREER hace más porque carga una DLL en el juego. Es más potente, pero más frágil y arriesgado.

## Por confirmar en el juego real

1. Que el botón aparece en el menú principal y en el de pausa, y que la tecla J no choca con otra.
2. Que `hud.json` se relee bien varias veces por segundo sin tirones.
3. Que las coordenadas de la telemetría son las del mapa (lo comprueba el mod solo: debe avisar «Situado en el mapa»).
4. La escala de `carDamage` y de las fuerzas G, de las que dependen reparaciones y desgaste.
5. Qué caminos de tierra son transitables. Los que no, se descartan con *Está cortado*.
6. Que los cuatro coches iniciales se pueden elegir en el free roam sin haberlos comprado en el juego.
7. El signo del volante, del que depende la corrección automática de la flecha.
