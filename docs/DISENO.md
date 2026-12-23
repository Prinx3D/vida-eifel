# Diseño

## Decisiones

| Decisión | Motivo |
| --- | --- |
| Programa externo de solo lectura | Resiste mejor las actualizaciones, no toca archivos y no da ventaja online |
| Python sin dependencias | Fácil de modificar; GitHub Actions genera el `.exe` |
| Carreteras aprendidas al conducir | No tenemos las coordenadas del Eifel; además, explorar pasa a ser parte del juego |
| Dinero propio | No se mezcla con la economía ni el perfil del juego |

## Módulos

`estructuras` (memoria compartida) → `telemetria` (normaliza a `Muestra`) → `motor` (reglas y estado) →
`servidor` + `web` y `panel`. `carreteras` guarda el grafo y calcula rutas. `reglas` contiene todos los números.

## Límites de leer sin modificar

No se puede impedir que uses un coche ajeno (se controla no pagándote), vaciar el depósito, impedir la reparación
gratuita del juego, crear tráfico o rivales ni poner marcadores en el mapa del juego. EVO CAREER sí lo hace porque
carga una DLL en el juego; ese camino es más potente, pero más frágil y arriesgado.

## Por confirmar con el diagnóstico

1. Que `status`, posición e identificador del jugador se publican en free roam.
2. Que las coordenadas son absolutas y continuas en todo el mapa.
3. El signo del volante, del que depende la corrección automática del mapa en espejo.
4. La escala de `carDamage` (define el coste de las reparaciones) y de las fuerzas G.
5. Los nombres internos de los coches (`car_model`).

## Hoja de ruta

- **0.2** Ajustes tras la primera prueba real; límites de los carnets y economía con datos reales.
- **0.3** Botones de volante y mando, sonidos, zonas de velocidad media, multas de radar.
- **0.4** Lugares con nombre (gasolinera, taller, paddock) marcados al pasar; repostar en la gasolinera.
- **0.5** Historia por capítulos, reputación por cliente, retos diarios y logros.
- **0.6** Eventos en circuito: comprobar primero qué datos de carrera se publican.
- **Más adelante** Copia de la partida en la nube; estudiar la integración en los menús del juego.
