/*
 * Historia, cuaderno, clientes, taller de Lola y temporadas. Se añade a vida.js por VidaEifelExtra.
 * Los textos y las reglas vienen del programa (guion.py, capitulos.py y temporadas.py).
 */
(function () {
    "use strict";
    window.VidaEifelExtra = window.VidaEifelExtra || [];
    window.VidaEifelExtra.push(function (A) {
        const el = A.el, eur = A.eur, num = A.num, dist = A.dist, fila = A.fila, nota = A.nota, titulo = A.titulo;
        const boton = A.boton, accion = A.accion, paginar = A.paginar, elegir = A.elegir, ui = A.ui;
        const MEDALLAS = ["Sin medalla", "Bronce", "Plata", "Oro"];
        const ORDINAL = function (n) { return n + ".º"; };
        const medalla = function (m, t) { return el("ve-medalla ve-m" + m, t || MEDALLAS[m]); };
        const ver = function (tab, sub, valor) { return function () { ui.tab = tab; if (sub) { ui.sub[sub] = valor; } A.cambiar(); }; };
        const linea = function (nodos) { return el("ve-linea", null, nodos); };

        A.pestana("historia", "Historia", "inicio");
        A.pestana("temporada", "Temporada", "rally");
        A.firma.push(function (S) { return [S.temporada, (A.hud().escenas || []).length ? A.hud().escenas.slice(-1)[0].n : 0]; });

        // ------------------------------------------------------------ conversaciones
        const dice = function (l) {
            if (!l[0]) { return el("ve-narra", l[1]); }
            const c = "ve-retrato ve-r-" + l[0].charAt(0).toLowerCase();
            return el("ve-habla", null, [el(c, l[0].charAt(0)),
                el("ve-habla-texto", null, [el("ve-habla-n", l[0]), el("ve-parrafo", l[1])])]);
        };
        const pendiente = function (h) {
            const l = h.escenas || [], ultima = l.length ? l[l.length - 1].n : 0;
            let vista = A.me.recall("escena", 0);
            if (vista > ultima) { vista = 0; A.me.remember("escena", 0); }      // carrera nueva
            for (let i = 0; i < l.length; i++) { if (l[i].n > vista) { return l[i]; } }
            return null;
        };
        const POR_HOJA = 3;
        A.tapa = function () {
            const nueva = ui.releer ? null : pendiente(A.hud());
            const e = ui.releer || nueva;
            if (!e) { return null; }
            if (ui.escena !== e.n) { ui.escena = e.n; ui.hojaEscena = 0; }
            const n = ui.hojaEscena, ultima = (n + 1) * POR_HOJA >= e.lineas.length;
            const cerrar = function () {
                if (nueva) { A.me.remember("escena", e.n); }
                ui.releer = null; ui.escena = null;
                A.cambiar();
            };
            return [el("ve-grande", e.titulo)].concat(e.lineas.slice(n * POR_HOJA, (n + 1) * POR_HOJA).map(dice))
                .concat([el("ve-hojas", null, [ultima ? el("") : boton("Saltar", cerrar),
                    boton(ultima ? "Cerrar" : "Siguiente", ultima ? cerrar : function () { ui.hojaEscena = n + 1; A.cambiar(); }, { si: true })])]);
        };
        // Conduciendo, la conversación empieza al parar y pasa sola, frase a frase.
        let voz = null;
        const callar = function () {
            if (voz) { clearTimeout(voz.reloj); if (voz.nodo.parentNode) { voz.nodo.parentNode.removeChild(voz.nodo); } voz = null; }
        };
        const seguir = function () {
            const l = voz.e.lineas[voz.i];
            voz.nodo.innerHTML = "";
            if (!l) { A.me.remember("escena", voz.e.n); callar(); return; }
            voz.nodo.appendChild(dice(l));
            voz.i += 1;
            voz.reloj = setTimeout(seguir, Math.max(3500, 1500 + l[1].length * 55));
        };
        if (A.EN_HUD) {
            A.dibujos.push(function (h, abierta, enLinea) {
                if (abierta || !enLinea || !h.vivo || h.online) { callar(); return; }
                if (voz || h.kmh > 5) { return; }
                const e = pendiente(h);
                if (!e) { return; }
                voz = { e: e, i: 0, nodo: el("ve-dialogo") };
                document.body.appendChild(voz.nodo);
                seguir();
            });
        }

        // ------------------------------------------------------------ inicio: el paso actual
        const HACER = { viaje: "Empezar el viaje", buscar: "Ir a la zona", accidente: "Ir al tramo", duelo: "Correr contra Krüger" };
        const botones = function (S, p) {
            const libre = !A.enMarcha(S);
            if (p.tipo === "hablar") {
                return [accion(p.boton, "hablar", {}, { si: true }), p.taller ? accion("Ir al taller más cercano", "ir", { servicio: "taller" }, { no: !libre || !S.mapa.ok }) : null];
            }
            if (HACER[p.tipo]) { return [accion(HACER[p.tipo], "historia", {}, { si: true, no: !libre })]; }
            if (p.tipo === "aportar") {
                const l = S.historia.aportes.filter(function (e) { return e < p.falta; }).concat([p.falta]);
                return l.map(function (e, i) {
                    return accion("Aportar " + eur(e), "aportar", { euros: e }, { si: i === l.length - 1, no: S.dinero < e });
                });
            }
            if (p.tipo === "carnet") { return [boton("Ver carnets", ver("carnets"), { si: true })]; }
            if (p.tipo === "trabajos") { return [boton("Buscar trabajo", ver("encargos"), { si: true })]; }
            return [boton("Ver tramos", ver("rally"), { si: true })];
        };
        const nombreCapitulo = function (i, c) { return c.epilogo ? "Epílogo: " + c.titulo : "Capítulo " + (i + 1) + ": " + c.titulo; };
        A.vistas.capitulo = function (S) {
            const h = S.historia, p = h.actual, V = S.temporada;
            const izq = [];
            if (p) {
                izq.push(titulo(nombreCapitulo(p.cap, h.capitulos[p.cap])));
                p.lineas.slice(-3).forEach(function (l) { izq.push(dice(l)); });
                izq.push(el("ve-objetivo", null, [el("ve-objetivo-n", "Objetivo"), el("ve-objetivo-t", p.objetivo),
                    p.falta ? el("ve-eur", "Faltan " + eur(p.falta)) : p.progreso ? el("ve-eur", p.progreso) : null]));
                if (p.lugares) { izq.push(nota(p.lugares + ".")); }
                izq.push(linea(botones(S, p).concat([accion("Saltar la historia", "saltar_capitulos", {}, { confirma: "¿Saltar hasta el final?" })])));
                izq.push(nota("Sin prisa: puedes hacer encargos, rallys y retos entre un paso y otro."));
            } else {
                izq.push(titulo("El Eifel es tuyo"));
                izq.push(V.liga ? dice(["Lola", "Quedan " + (V.liga.pruebas.length - V.liga.i) + " pruebas de " + V.liga.nombre + ". El cuaderno está en la guantera."])
                    : dice(["Lola", "Hay que inscribirse en la siguiente temporada. Krüger ya ha rellenado el impreso. Dos veces."]));
                izq.push(linea([boton("Ver temporada", ver("temporada"), { si: true }), boton("Buscar trabajo", ver("encargos")), boton("Abrir el cuaderno", ver("historia", "historia", "cuaderno"))]));
            }
            izq.push(titulo("Siguiente meta"));
            izq.push(nota("Nivel " + V.premio.nivel + ": el taller reparte beneficios y te tocan " + eur(V.premio.eur) + ". Vas por el nivel " + S.nivel + "."));
            const c = p ? h.capitulos[p.cap] : null;
            const der = c ? [titulo("Paso " + c.pasos.length + " de " + c.total)].concat(c.pasos.map(function (q) {
                return el("ve-paso" + (q.hecho ? " ve-hecho" : " ve-actual"), null, [el("ve-paso-m"), el("ve-paso-t", q.titulo)]);
            })) : [titulo("Tu carrera"), fila("Colección", [V.coleccion + " de " + V.total + " coches"]), fila("Copas ganadas", [String(V.palmares)])];
            return [el("ve-columnas", null, [el("ve-columna ve-ancha", null, izq), el("ve-columna ve-estrecha", null, der)])];
        };

        // ------------------------------------------------------------ pestaña Historia
        const diario = function (S) {
            const l = [];
            S.historia.capitulos.forEach(function (c, i) {
                c.pasos.forEach(function (q) { if (q.lineas.length) { l.unshift([nombreCapitulo(i, c), q]); } });
            });
            return [nota("Lo que ha pasado hasta ahora. Puedes releer cualquier conversación.")].concat(paginar("diario", l, 6, function (x) {
                return fila(x[1].titulo, [x[0]], [boton("Releer", function () { ui.releer = { n: "r" + x[1].id, titulo: x[1].titulo, lineas: x[1].lineas }; A.cambiar(); })]);
            }));
        };
        const cuaderno = function (S) {
            const l = S.historia.cuaderno, oros = l.filter(function (t) { return t.medalla === 3; }).length;
            if (!l.length) { return [nota("Hay una libreta vieja en el taller, pero Lola aún no quiere hablar de ella.")]; }
            const lejos = {};
            S.rally.forEach(function (t) { lejos[t.id] = Math.min.apply(null, t.salidas.map(A.metrosA)); });
            const orden = l.filter(function (t) { return !t.cortado; }).sort(function (a, b) { return (lejos[a.id] || 1e9) - (lejos[b.id] || 1e9); });
            const libre = !A.enMarcha(S);
            return [nota("Las páginas de Lola y Krüger: " + oros + " de " + l.length + " con oro. El oro es el tiempo que hicieron ellos, y cada uno descubre lo que pasó allí.")]
                .concat(paginar("cuaderno", orden, 4, function (t) {
                    return fila(t.nombre, [num(t.km) + " km" + (lejos[t.id] ? ", a " + dist(lejos[t.id]) : "") + (t.mejor ? ". Tu tiempo: " + num(t.mejor) + " s" : ""),
                        "Bronce " + num(t.tiempos[0]) + ", plata " + num(t.tiempos[1]) + ", oro " + num(t.tiempos[2]) + " s", t.anecdota],
                    [medalla(t.medalla), t.visto ? accion("Correr", "rally", { id: t.id }, { si: t.medalla < 3, no: !libre })
                        : accion("Reconocer", "rally", { id: t.id, reconocer: true }, { si: true, no: !libre })]);
                }));
        };
        const clientes = function (S) {
            const h = S.historia, libre = !A.enMarcha(S);
            if (!h.clientes.length) { return [nota("Aún no tienes clientes fijos. Los irás conociendo con la historia.")]; }
            return [nota("Si los llevas bien, te dan estrellas: cada una sube un 5 % lo que pagan.")].concat(h.clientes.map(function (c) {
                return fila(c.nombre + ", " + c.papel, [c.texto, "Estrellas: " + c.estrellas + " de 5. Historias: " + c.hechas + " de " + c.historias],
                    [c.faltan ? nota("Haz antes " + (c.faltan === 1 ? "un encargo" : c.faltan + " encargos")) : accion("Aceptar", "cliente", { nombre: c.nombre }, { si: true, no: !libre })]);
            }));
        };
        const testigos = function (S) {
            const h = S.historia, libre = !A.enMarcha(S);
            if (!h.testigos.length) { return [nota("Aún no te han contado nada del accidente.")]; }
            return [nota("Lo que sabe cada uno del accidente. Con más del 90 % de satisfacción lo cuentan todo.")].concat(paginar("testigos", h.testigos, 6, function (t) {
                return fila(t.nombre + ": " + t.titulo, [t.estado === 2 ? "Te lo ha contado todo" : "Se ha callado algo. Repite el viaje y haz que vaya a gusto"],
                    [t.estado === 1 ? accion("Repetir viaje", "repetir_viaje", { paso: t.paso }, { no: !libre }) : null,
                        boton("Releer", function () { ui.releer = { n: "t" + t.paso, titulo: t.titulo, lineas: t.lineas }; A.cambiar(); })]);
            }));
        };
        const taller = function (S) {
            const h = S.historia;
            const cab = [nota(h.aportado >= h.deuda ? "El taller no le debe un euro a nadie." : "Has aportado " + eur(h.aportado) + " de los " + eur(h.deuda) + " que necesita el taller. Lola te pide cada parte cuando toca, y nunca caduca."),
                A.barra(100 * h.aportado / h.deuda), titulo("Mejoras")];
            if (!h.mejoras.length) { return cab.concat([nota("Más adelante podrás ayudar a Lola a mejorarlo.")]); }
            return cab.concat(h.mejoras.map(function (m) {
                return fila(m.nombre, [m.texto], [m.hecha ? medalla(3, "Hecha") : m.precio === null ? nota("Con la historia") : el("ve-eur", eur(m.precio)),
                    m.hecha || m.precio === null ? null : accion("Pagar", "mejora", { id: m.id }, { si: true, no: S.dinero < m.precio, confirma: "¿Pagar?" })]);
            }));
        };
        A.vistas.historia = function (S) {
            if (!S.historia.cap) { return [titulo("Historia"), nota("Empieza cuando termines las lecciones de Lola. Las tienes en Inicio.")]; }
            const modo = ui.sub.historia || "diario";
            return [titulo("Historia"), elegir("historia", [["diario", "Diario"], ["cuaderno", "Cuaderno"], ["clientes", "Clientes"], ["testigos", "Testigos"], ["taller", "Taller de Lola"]])]
                .concat({ diario: diario, cuaderno: cuaderno, clientes: clientes, testigos: testigos, taller: taller }[modo](S));
        };

        // ------------------------------------------------------------ pestaña Temporada
        const competicion = function (S, cual, c) {
            const libre = !A.enMarcha(S), p = c.pruebas[c.i];
            const que = function (q) { return num(q.km) + " km, " + (q.tierra ? "tierra" : "carretera"); };
            return [el("ve-columnas", null, [
                el("ve-columna ve-ancha", null, [titulo(c.nombre), nota("Coches: " + c.clase.toLowerCase() + "."), el("ve-tarea", null, [el("ve-grande", p.nombre),
                    el("ve-fila-linea", "Prueba " + (c.i + 1) + " de " + c.pruebas.length + ": " + que(p)),
                    el("ve-fila-linea", !c.visto ? "Primero hay que reconocer el tramo. Después lo corres." : p.tierra ? "Con neumáticos mixtos. Cada golpe suma 5 s." : "Contrarreloj con la carretera cerrada: sin radares ni controles. Cada golpe suma 5 s."),
                    c.vale ? null : el("ve-fila-linea", "El coche que conduces no vale para esta copa."),
                    linea([accion(c.visto ? "Correr" : "Reconocer", "competir", { cual: cual }, { si: true, no: !libre || !c.vale }),
                        accion("El camino está cortado", "cambiar_prueba", { cual: cual }, { no: !libre, confirma: "¿Cambiar tramo?" }),
                        accion("Retirarse", "retirarse", { cual: cual }, { no: !libre, confirma: "¿Perder los puntos?" })])])]
                    .concat([titulo("Pruebas")]).concat(c.pruebas.map(function (q, i) {
                        return el("ve-dato", null, [el("ve-dato-n", (i + 1) + ". " + q.nombre + ", " + que(q) + (cual === "liga" && i === c.pruebas.length - 1 ? ", puntos dobles" : "")),
                            el("ve-dato-v", q.puesto ? ORDINAL(q.puesto) : i === c.i ? "Siguiente" : "")]);
                    }))),
                el("ve-columna ve-estrecha", null, [titulo("Clasificación")].concat(c.tabla.map(function (x, i) {
                    return el("ve-paso" + (x[0] === "Tú" ? " ve-actual" : ""), null, [el("ve-paso-t", ORDINAL(i + 1) + " " + x[0] + (x[0] === c.principal ? " (rival)" : "") + ": " + x[1])]);
                })))])];
        };
        const liga = function (S, V) {
            if (V.liga) { return competicion(S, "liga", V.liga); }
            const s = V.siguiente;
            return [nota("Seis pruebas: cuatro contrarreloj por carretera y dos rallys. La última vale el doble. Corres cuando quieres y, si no ganas, puedes repetir."),
                fila(s.nombre, [s.eifel ? "Los siete rivales a la vez." : s.rival ? "Rival principal: " + s.rival + ". Si ganas, pasas a la siguiente." : "Cada temporada, los rivales son un poco más rápidos.",
                    s.bloqueada ? "Necesitas el carnet Pro." : "Quien gana puede comprar un coche trofeo por el 10 % de su precio."],
                [accion("Inscribirse", "temporada", {}, { si: true, no: s.bloqueada })]),
                linea([accion(V.asfalto ? "Terreno: solo carretera" : "Terreno: carretera y tierra", "solo_asfalto"),
                    nota("Cámbialo si no puedes circular por los caminos de tierra.")])];
        };
        const festival = function (S, V) {
            if (V.copa) { return competicion(S, "copa", V.copa); }
            return [nota("Festival del Eifel: " + V.estacion.toLowerCase() + ". Copas de tres pruebas para un tipo de coche. La estación cambia al acabar cada temporada.")]
                .concat(V.festival.map(function (c) {
                    return fila(c.nombre, [c.clase + ". Tres pruebas de " + (c.tierra && !V.asfalto ? "tierra" : "carretera"), c.ganada ? "Ganada " + (c.ganada === 1 ? "una vez" : c.ganada + " veces") : null],
                        [accion("Inscribirse", "copa", { clave: c.clave }, { si: !c.ganada })]);
                }));
        };
        const rivales = function (S, V) {
            return [nota("Recuerdan cada carrera contra ti, también las de los rallys sueltos.")].concat(V.rivales.map(function (r) {
                return fila(r.nombre, [r.quien], [nota(r.tu + r.el ? "Tú " + r.tu + ", " + r.nombre + " " + r.el : "Aún no os habéis cruzado")]);
            }));
        };
        const coleccion = function (S, V) {
            return [nota("Tienes " + V.coleccion + " de los " + V.total + " coches. Los siete más exclusivos se compran a precio completo o, con el derecho que da cada temporada ganada, por el 10 %."),
                nota(V.cupones ? "Derechos sin usar: " + V.cupones + "." : "Ahora no tienes ningún derecho."), A.barra(100 * V.coleccion / V.total)]
                .concat(V.trofeos.map(function (t) {
                    const cerca = S.libre || S.mapa.fallo || (S.aqui && S.aqui.id === t.tienda), s = A.sitio(t.tienda);
                    return fila(t.nombre, [t.mio ? null : (s ? s.nombre + ", a " + dist(A.metrosA([s.x, s.z])) + ". " : "") + "Precio completo: " + eur(t.precio)], t.mio ? [medalla(3, "Tuyo")]
                        : [el("ve-eur", eur(t.especial)), cerca ? accion("Elegir", "trofeo", { coche: t.nombre }, { si: true, no: !V.cupones || S.dinero < t.especial, confirma: "¿Comprar?" })
                            : accion("Ir", "ir", { id: t.tienda }, { no: A.enMarcha(S) || !S.mapa.ok })]);
                }));
        };
        A.vistas.temporada = function (S) {
            const V = S.temporada, modo = ui.sub.temporada || "liga";
            const cab = [titulo("Temporada"), elegir("temporada", [["liga", "Temporada"], ["festival", "Festival"], ["rivales", "Rivales"], ["coleccion", "Colección"]])];
            if (!V.abierta && (modo === "liga" || modo === "festival")) { return cab.concat([nota("Lola y Krüger os inscribirán cuando termine la historia.")]); }
            return cab.concat({ liga: liga, festival: festival, rivales: rivales, coleccion: coleccion }[modo](S, V));
        };

        A.marcas.push(function (S, punto) {
            const z = S.historia.zona;
            if (z) { punto(z.x, z.z, "rgba(255, 90, 74, 0.3)", Math.max(8, z.radio * ui.zoom)); }
        });
    });
}());
