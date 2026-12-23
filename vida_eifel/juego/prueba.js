/* Solo para la versión de prueba: averigua de qué formas enseña el juego una imagen propia. No va en main. */
(function () {
    "use strict";
    window.VidaEifelExtra = window.VidaEifelExtra || [];
    window.VidaEifelExtra.push(function (A) {
        const el = A.el, base = A.me.base + "img/";
        A.pestana("prueba", "PRUEBA", "inicio");
        A.ui.tab = "prueba";
        const caja = function (n, pie, dentro) {
            const estado = el("ve-nota", "");
            return el("ve-tarjeta", null, [el("ve-tarjeta-t", String(n)), dentro(estado), el("ve-nota", pie), estado]);
        };
        const etiqueta = function (f) {
            return function (estado) {
                const i = document.createElement("img");
                i.style.width = "9rem"; i.style.height = "9rem";
                i.onload = function () { estado.textContent = "Cargada"; };
                i.onerror = function () { estado.textContent = "Error al cargar"; };
                i.src = base + f;
                return i;
            };
        };
        const fondo = function (clase, f) {
            return function () {
                const d = el(clase);
                d.style.width = "9rem"; d.style.height = "9rem"; d.style.backgroundSize = "cover";
                if (f) { d.style.backgroundImage = "url(\"" + base + f + "\")"; }
                return d;
            };
        };
        A.vistas.prueba = function () {
            return [A.titulo("Prueba de imágenes"),
                A.nota("En cada recuadro debería verse el retrato de Lola. Apunta los números en los que la ves y haz una captura."),
                el("ve-tarjetas", null, [caja(1, "PNG, imagen", etiqueta("lola.png")), caja(2, "JPG, imagen", etiqueta("lola.jpg")),
                    caja(3, "PNG, fondo", fondo("ve-fila-linea", "lola.png")), caja(4, "JPG, fondo", fondo("ve-fila-linea", "lola.jpg")),
                    caja(5, "PNG, hoja de estilo", fondo("ve-prueba-fondo"))])];
        };
    });
}());
