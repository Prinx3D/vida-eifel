# Vida Eifel

Modo carrera no oficial para el free roam de **Assetto Corsa EVO** (0.10 o posterior): encargos, carnets,
retos de velocidad, economía, garaje y averías que cuestan dinero.

Es un programa aparte que **solo lee** la telemetría que publica el juego. No inyecta nada ni modifica archivos
o memoria, y se pone en pausa en sesiones online.

> **Estado: 0.1.0, sin probar aún contra el juego real.** La lógica está probada con un simulador. Falta confirmar
> qué publica el juego en free roam: ver [primera prueba](#primera-prueba).

## Instalar (Windows)

1. En GitHub, pestaña **Actions**, abre la última ejecución correcta y descarga **VidaEifel**.
2. Descomprime y abre `VidaEifel.exe`. Windows puede avisar de que no está firmado.
3. En el juego usa **ventana sin bordes**, para que el panel se vea encima, y entra en free roam de un jugador.

Con Python 3.10 o posterior también vale `python -m vida_eifel`. No tiene dependencias.

## Primera prueba

```
VidaEifel.exe --diagnostico 180
```

Conduce tres minutos: rectas, curvas a ambos lados, una frenada fuerte y un golpe suave. El CSV queda en
`%LOCALAPPDATA%\VidaEifel` y sirve para confirmar posición, ejes, fuerzas G y daños.

## Cómo se juega

- **Explora.** El mapa se dibuja con las carreteras que recorres, y cobras por cada kilómetro nuevo.
  A los 2,5 km aparecen encargos, siempre sobre carreteras que ya conoces.
- **Trabaja.** Reparto, carga frágil, taxi, taxi con prisa, copiloto valiente, contrarreloj y chófer VIP.
  Cuentan el tiempo, las brusquedades y los golpes.
- **Sácate los carnets.** B, A, Internacional y Pro, con tres pruebas cada uno. Abren trabajos y coches.
- **Compra coches.** Con uno que no es tuyo trabajas de alquiler y cobras el 60 %. Con el tuyo cobras todo, pero
  pagas las reparaciones y pierde valor con los kilómetros.
- **Retos de velocidad.** Aparecen solos según exploras.

| Atajo | Acción |
| --- | --- |
| Ctrl+Alt+1…4 | Aceptar encargo |
| Ctrl+Alt+0 | Buscar otros |
| Ctrl+Alt+X | Abandonar |
| Ctrl+Alt+H | Mostrar u ocultar el panel |

Opciones: `--simular` (coche virtual, sin el juego), `--red-local` (abre la web desde el móvil con
`http://IP-del-PC:8723`; cualquiera en tu red podrá usarla), `--sin-panel`, `--datos CARPETA`.

## Más tráfico

Vida Eifel no toca el tráfico. Para eso existe [AC-MAXTraffic](https://github.com/fonsecajr/AC-MAXTraffic)
(MIT, de otro autor): sube de unos 20 coches a un máximo de 125. A diferencia de este proyecto, **modifica la
memoria del juego**: úsalo solo en un jugador.

## Desarrollo

`python -m unittest discover -s tests`. Diseño y hoja de ruta en [docs/DISENO.md](docs/DISENO.md); el equilibrio
económico está en `vida_eifel/reglas.py` y los precios en `vida_eifel/data/coches.json`.

Proyecto de aficionados, sin relación con Kunos Simulazioni, 505 Games ni las marcas citadas.
