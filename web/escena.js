/* La plaza de la portada: un dibujo en SVG que sale de la posición real del sol.

   Se mira hacia el SUR, así que el sol sale por la izquierda (este), se pone
   por la derecha (oeste), y el norte queda hacia quien mira. Un metro mide lo
   mismo en la persona, en los anillos del piso y en la sombra: si la pantalla
   dice «1,70 m», la punta de la sombra toca ese punto del piso. */
var Escena = (function () {
  'use strict';

  var NS = 'http://www.w3.org/2000/svg';
  var RAD = Math.PI / 180;
  var ESCORZO = 0.42;                 // cuánto se aplasta el piso al verlo de lado
  var INCLINA = 20 * RAD;             // la cámara mira un poco hacia arriba
  var COS_I = Math.cos(INCLINA), SEN_I = Math.sin(INCLINA);

  // El cuerpo como una pila de discos: [altura en metros, radio en metros].
  // Con eso basta para que la sombra tenga ruana y ala de sombrero.
  var CUERPO = [
    [[0, 0.13], [0.8, 0.15]],
    [[0.62, 0.4], [0.98, 0.35]],
    [[0.98, 0.35], [1.4, 0.13]],
    [[1.4, 0.09], [1.56, 0.1]],
    [[1.53, 0.31], [1.57, 0.31]],
    [[1.57, 0.14], [1.7, 0.11]]
  ];

  var svg, partes = {}, m = null;     // m: medidas de la escena

  function el(nombre, attrs, padre) {
    var e = document.createElementNS(NS, nombre);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (padre) padre.appendChild(e);
    return e;
  }
  function poli(padre, puntos, color) {
    return el('polygon', { points: puntos.map(function (p) { return p[0].toFixed(1) + ',' + p[1].toFixed(1); }).join(' '), fill: color }, padre);
  }
  function caja(padre, x, y, w, h, color) {
    return el('rect', { x: x.toFixed(1), y: y.toFixed(1), width: Math.max(0, w).toFixed(1), height: Math.max(0, h).toFixed(1), fill: color }, padre);
  }
  // Azar que siempre da lo mismo: la cordillera no cambia al girar el celular.
  function azar(i) { var x = Math.sin(i * 127.1 + 11.7) * 43758.5453; return x - Math.floor(x); }

  function mezclar(a, b, t) {
    var f = function (c, i) { return parseInt(c.substr(1 + 2 * i, 2), 16); };
    var r = '#';
    for (var i = 0; i < 3; i++) r += ('0' + Math.round(f(a, i) + (f(b, i) - f(a, i)) * t).toString(16)).slice(-2);
    return r;
  }
  var CIELO = [                       // [altura del sol, arriba, medio, horizonte, sol]
    [-6, '#0b1d5c', '#2b3485', '#c9623f', '#f0793a'],
    [3, '#0d2a86', '#4a5bb8', '#f0985c', '#f58b3c'],
    [16, '#1240c4', '#4d7be6', '#f3cfa0', '#f8b94a'],
    [38, '#1445d2', '#3f78ee', '#c3daff', '#f8d25f'],
    [90, '#1039bd', '#2f68ea', '#b3d0ff', '#fbdf78']
  ];
  function luz(elev) {
    var i = 1;
    while (i < CIELO.length - 1 && elev > CIELO[i][0]) i++;
    var a = CIELO[i - 1], b = CIELO[i];
    var t = Math.max(0, Math.min(1, (elev - a[0]) / (b[0] - a[0])));
    return [1, 2, 3, 4].map(function (k) { return mezclar(a[k], b[k], t); });
  }

  /* ------------------------------------------------ lo que no se mueve -- */

  function cordillera(g, base, alto, paso, semilla, claro, oscuro) {
    var n = Math.ceil(m.W / paso) + 2, filo = [];
    for (var i = -1; i <= n; i++) {
      var x = i * paso + (azar(i + semilla) - 0.5) * paso * 0.5;
      var pico = base - alto * (0.62 + 0.38 * azar(i * 3 + semilla));
      var valle = base - alto * (0.3 + 0.2 * azar(i * 5 + semilla));
      filo.push([x, valle], [x + paso * 0.5, pico]);
    }
    for (var j = 0; j + 2 < filo.length; j += 2) {      // valle, pico, valle
      var a = filo[j], b = filo[j + 1], c = filo[j + 2], q = 0.3 + 0.3 * azar(j + semilla);
      poli(g, [a, b, [b[0], base], [a[0] - 0.6, base]], claro);
      poli(g, [b, c, [c[0] + 0.6, base], [b[0] - 0.6, base]], oscuro);
      poli(g, [b, [b[0] + (c[0] - b[0]) * q, b[1] + (c[1] - b[1]) * q], [b[0] + (c[0] - b[0]) * 0.2, base], [b[0], base]], mezclar(claro, oscuro, 0.5));
    }
    return filo;
  }

  function casa(g, x, y, s, o) {
    var a = o.a * s, h = o.h * s, cima = y - h, i, v;
    caja(g, x, cima, a, h, '#fffaf0');
    caja(g, x + a * 0.8, cima, a * 0.2, h, '#eadfc6');
    caja(g, x, cima, a, 5 * s, '#dccda9');
    caja(g, x, y - 13 * s, a, 13 * s, o.c);
    // techo de teja: tres franjas que cambian de tono
    var t = 24 * s, sale = 6 * s, entra = 9 * s;
    poli(g, [[x - sale, cima], [x + a + sale, cima], [x + a - entra, cima - t], [x + entra, cima - t]], '#c9562f');
    for (i = 0; i < Math.round(o.a / 26); i++) {
      v = (i + 0.5) / Math.round(o.a / 26);
      poli(g, [[x - sale + (a + 2 * sale) * v, cima], [x - sale + (a + 2 * sale) * v + 7 * s, cima],
               [x + entra + (a - 2 * entra) * v + 5 * s, cima - t], [x + entra + (a - 2 * entra) * v, cima - t]], '#b04623');
    }
    caja(g, x + entra - 2 * s, cima - t - 2 * s, a - 2 * entra + 4 * s, 4 * s, '#e58a5c');
    var pisos = o.h > 70 ? 2 : 1, alturaPiso = h / pisos;
    for (var p = 0; p < pisos; p++) {
      var huecos = Math.max(2, Math.round(o.a / 34)), y0 = y - alturaPiso * p;
      for (i = 0; i < huecos; i++) {
        var cx = x + a * (i + 0.5) / huecos, puerta = p === 0 && i === (o.puerta || 0);
        var w = (puerta ? 17 : 14) * s, alto = (puerta ? 36 : 24) * s, abajo = puerta ? y0 : y0 - 14 * s;
        if (pisos === 2 && p === 1) abajo = y0 - 8 * s;
        caja(g, cx - w / 2 - 2 * s, abajo - alto - 2 * s, w + 4 * s, alto + 2 * s, '#ffffff');
        caja(g, cx - w / 2, abajo - alto, w, alto, o.c);
        caja(g, cx - 0.5 * s, abajo - alto, 1 * s, alto, mezclar(o.c, '#0b1d5c', 0.45));
      }
    }
    if (pisos === 2) {                // balcón corrido de madera
      var by = y - alturaPiso - 6 * s;
      caja(g, x + 5 * s, by, a - 10 * s, 4 * s, '#7a3f22');
      caja(g, x + 5 * s, by - 13 * s, a - 10 * s, 2 * s, '#7a3f22');
      for (i = 0; i <= Math.round(o.a / 7); i++) caja(g, x + 5 * s + (a - 11.5 * s) * i / Math.round(o.a / 7), by - 13 * s, 1.5 * s, 13 * s, '#9a5530');
    }
  }

  function iglesia(g, x, y, s) {
    var a = 96 * s;
    caja(g, x, y - 88 * s, a, 88 * s, '#fffaf0');
    poli(g, [[x - 4 * s, y - 88 * s], [x + a * 0.5, y - 122 * s], [x + a + 4 * s, y - 88 * s]], '#f3e8cf');
    poli(g, [[x - 8 * s, y - 88 * s], [x + a * 0.5, y - 130 * s], [x + a * 0.5, y - 121 * s], [x - 2 * s, y - 84 * s]], '#c9562f');
    poli(g, [[x + a + 8 * s, y - 88 * s], [x + a * 0.5, y - 130 * s], [x + a * 0.5, y - 121 * s], [x + a + 2 * s, y - 84 * s]], '#a83f1e');
    caja(g, x, y - 11 * s, a, 11 * s, '#e2b23c');
    el('path', { d: 'M' + (x + a / 2 - 15 * s) + ',' + y + 'v' + (-32 * s) + 'a' + 15 * s + ',' + 15 * s + ' 0 0 1 ' + 30 * s + ',0v' + 32 * s + 'z', fill: '#7a3f22' }, g);
    el('circle', { cx: x + a / 2, cy: y - 76 * s, r: 9 * s, fill: '#1747d6' }, g);
    [x - 34 * s, x + a].forEach(function (tx, i) {
      var w = 34 * s, alto = 142 * s;
      caja(g, tx, y - alto, w, alto, i ? '#f3e8cf' : '#fffaf0');
      caja(g, tx + w * 0.72, y - alto, w * 0.28, alto, '#e3d6b8');
      caja(g, tx, y - 11 * s, w, 11 * s, '#e2b23c');
      caja(g, tx - 3 * s, y - alto, w + 6 * s, 5 * s, '#e2b23c');
      caja(g, tx - 2 * s, y - 92 * s, w + 4 * s, 4 * s, '#e2b23c');
      el('path', { d: 'M' + (tx + w / 2 - 7 * s) + ',' + (y - 100 * s) + 'v' + (-16 * s) + 'a' + 7 * s + ',' + 7 * s + ' 0 0 1 ' + 14 * s + ',0v' + 16 * s + 'z', fill: '#23367a' }, g);
      poli(g, [[tx, y - alto], [tx + w / 2, y - alto - 40 * s], [tx + w / 2, y - alto]], '#d9683d');
      poli(g, [[tx + w, y - alto], [tx + w / 2, y - alto - 40 * s], [tx + w / 2, y - alto]], '#a83f1e');
      caja(g, tx + w / 2 - 1 * s, y - alto - 54 * s, 2 * s, 16 * s, '#e2b23c');
      caja(g, tx + w / 2 - 5 * s, y - alto - 50 * s, 10 * s, 2 * s, '#e2b23c');
    });
  }

  function palma(g, x, y, s, alto) {
    var t = 4.5 * s;
    poli(g, [[x - t, y], [x + t, y], [x + t * 0.6, y - alto], [x - t * 0.6, y - alto]], '#cfd3b4');
    poli(g, [[x + t * 0.3, y], [x + t, y], [x + t * 0.6, y - alto], [x + t * 0.2, y - alto]], '#a9b08c');
    for (var i = 1; i < 9; i++) caja(g, x - t, y - alto * i / 9, t * 2, 1.4 * s, '#8f9777');
    var c = [x, y - alto];
    for (i = 0; i < 9; i++) {
      var ang = (200 + i * 17.5) * RAD, r = (44 + 8 * azar(i + x)) * s;
      var p = [c[0] + Math.cos(ang) * r, c[1] + Math.sin(ang) * r * 0.72 + Math.abs(Math.cos(ang)) * 20 * s];
      var q = [c[0] + Math.cos(ang) * r * 0.55, c[1] + Math.sin(ang) * r * 0.75 - 5 * s];
      poli(g, [c, q, p], '#3f9a63');
      poli(g, [c, p, [q[0] + 3 * s, q[1] + 11 * s]], '#287a4d');
    }
  }

  function piso(g) {
    var u = m.u, x = m.x, y = m.y, k = ESCORZO, i;
    caja(g, 0, m.base - 1, m.W, m.H - m.base + 1, '#e6d3a6');
    caja(g, 0, m.base - 1, m.W, 7, '#cdb684');
    for (i = -16; i <= 16; i++) {     // juntas de la piedra, hacia el punto de fuga
      var dx = i * u * 1.05;
      el('line', { x1: x + dx * 0.72, y1: m.base + 6, x2: x + dx * 1.9, y2: m.H, stroke: '#d6bf8c', 'stroke-width': 1.2 }, g);
    }
    var disco = function (r, color) { el('ellipse', { cx: x, cy: y, rx: r * u, ry: r * u * k, fill: color }, g); };
    disco(3.3, '#c9562f'); disco(3.18, '#f3e6c4'); disco(3.0, '#c9562f'); disco(2.96, '#f7ecd0');
    [2, 1].forEach(function (r) { el('ellipse', { cx: x, cy: y, rx: r * u, ry: r * u * k, fill: 'none', stroke: '#c79a5b', 'stroke-width': 1.6, 'stroke-dasharray': '5 5' }, g); });
    // rosa de los vientos: el norte apunta hacia quien mira
    var punta = function (az, largo, a, b) {
      var v = function (ang, r) { return [x - Math.sin(ang * RAD) * r * u, y + Math.cos(ang * RAD) * r * u * k]; };
      poli(g, [[x, y], v(az - 45, 0.42), v(az, largo)], a);
      poli(g, [[x, y], v(az + 45, 0.42), v(az, largo)], b);
    };
    [45, 135, 225, 315].forEach(function (a) { punta(a, 1.25, '#e2b23c', '#c08f22'); });
    [0, 90, 180, 270].forEach(function (a) { punta(a, 1.95, '#2b5be6', '#12349e'); });
    [['N', 0, 2.48], ['E', -2.48, 0], ['S', 0, -2.48], ['O', 2.48, 0]].forEach(function (c) {
      el('text', { transform: 'translate(' + (x + c[1] * u).toFixed(1) + ',' + (y + c[2] * u * k).toFixed(1) + ') scale(1,.62)', 'text-anchor': 'middle', dy: '.36em',
        'font-size': (u * 0.36).toFixed(1), 'font-family': 'Rubik, sans-serif', 'font-weight': 800, fill: '#c9562f' }, g).textContent = T.letras[c[0]];
    });
    [1, 2, 3].forEach(function (r) {
      var a = 38 * RAD;
      el('text', { x: (x + Math.cos(a) * r * u).toFixed(1), y: (y + Math.sin(a) * r * u * k + 4).toFixed(1), 'text-anchor': 'middle', 'font-size': 11.5, 'font-weight': 700,
        fill: '#7d5520', stroke: r === 3 ? '#f3e6c4' : '#f7ecd0', 'stroke-width': 5, 'paint-order': 'stroke' }, g).textContent = r + ' m';
    });
  }

  function persona(g) {
    // En centímetros, con los pies en (0,0). Cada mitad tiene su tono para que
    // el lado iluminado cambie cuando el sol cruza de un lado al otro.
    var mitad = function (lado) {
      var h = el('g', { transform: 'scale(' + lado + ',1)' }, g), t = [];
      var p = function (puntos, claro, oscuro) { t.push([poli(h, puntos, claro), claro, oscuro]); };
      p([[3, -8], [17, -8], [19, 0], [3, 0]], '#fff6e2', '#d8c9a6');
      p([[1, -84], [19, -84], [16, -7], [3, -7]], '#33468f', '#22306b');
      p([[31, -82], [40, -84], [41, -72], [34, -69]], '#c08457', '#9a6440');
      p([[0, -140], [9, -140], [29, -127], [42, -80], [0, -58]], '#d9683d', '#ad4522');
      p([[0, -99], [37.5, -109], [39.6, -100], [0, -87]], '#f4d780', '#cda544');
      p([[0, -80], [40.5, -92], [41.6, -85], [0, -70]], '#fff6e2', '#d8c9a6');
      p([[0, -157], [9, -157], [10, -146], [6, -137], [0, -135]], '#c08457', '#9a6440');
      p([[0, -161], [13, -161], [34, -166], [33, -160], [15, -153], [0, -152]], '#fff3d6', '#d9c697');
      p([[0, -174], [8, -174], [12.5, -169], [14, -158], [0, -157]], '#fff3d6', '#d9c697');
      p([[0, -165], [13.2, -165], [13.8, -161], [0, -160]], '#2a241c', '#2a241c');
      return t;
    };
    var izq = mitad(-1), der = mitad(1);
    return function (solALaIzquierda) {
      [[izq, solALaIzquierda], [der, !solALaIzquierda]].forEach(function (x) {
        x[0].forEach(function (c) { c[0].setAttribute('fill', x[1] ? c[1] : c[2]); });
      });
    };
  }

  /* ---------------------------------------------------------- armar -- */

  // medidas: { W, H, x, y, u, cenit, rx, x0 } en píxeles; las decide app.js
  // mirando dónde quedaron el texto y la tarjeta de la hora.
  function armar(elemento, medidas) {
    svg = elemento; m = medidas;
    m.base = m.y - m.u * ESCORZO * 3.3 - 10;
    m.cero = m.base - 4;
    m.ry = (m.cero - m.cenit) / COS_I;
    svg.setAttribute('viewBox', '0 0 ' + m.W + ' ' + m.H);
    while (svg.firstChild) svg.removeChild(svg.firstChild);

    var defs = el('defs', {}, svg);
    var gr = el('linearGradient', { id: 'gCielo', x1: 0, y1: 0, x2: 0, y2: 1 }, defs);
    partes.cielo = [0, 0.55, 1].map(function (o) { return el('stop', { offset: o }, gr); });
    var hl = el('radialGradient', { id: 'gHalo' }, defs);
    partes.halo = [[0, 0.62], [0.35, 0.26], [1, 0]].map(function (o) { return el('stop', { offset: o[0], 'stop-opacity': o[1] }, hl); });
    var ha = el('linearGradient', { id: 'gHaz', x1: 0, y1: 0, x2: 0, y2: 1 }, defs);
    el('stop', { offset: 0, 'stop-color': '#fff2c4', 'stop-opacity': 0.55 }, ha);
    el('stop', { offset: 1, 'stop-color': '#fff2c4', 'stop-opacity': 0.12 }, ha);

    el('rect', { width: m.W, height: m.base + 4, fill: 'url(#gCielo)' }, svg);
    partes.arco = el('path', { fill: 'none', stroke: '#fff6e2', 'stroke-width': 2, 'stroke-dasharray': '1 9', 'stroke-linecap': 'round', opacity: 0.75 }, svg);
    var mira = partes.mira = el('g', { stroke: '#fff6e2', 'stroke-width': 1.8, fill: 'none' }, svg);
    el('line', { x1: m.x, x2: m.x, y1: m.cenit + 30, y2: m.y - 1.8 * m.u, 'stroke-dasharray': '3 8', opacity: 0.42 }, mira);
    el('circle', { cx: m.x, cy: m.cenit, r: 25, 'stroke-dasharray': '5 5.5', opacity: 0.9 }, mira);
    partes.cenitTxt = el('text', { x: m.x + 31, y: m.cenit - 12, 'font-size': 14.5, 'font-weight': 700, fill: '#fff6e2', stroke: 'none' }, mira);
    partes.cenitTxt.textContent = T.cenit;
    var sol = partes.sol = el('g', {}, svg);
    el('circle', { r: 88, fill: 'url(#gHalo)' }, sol);
    partes.gajos = [];
    for (var i = 0; i < 12; i++) {
      var a0 = i * 30 * RAD, a1 = (i + 1) * 30 * RAD, r = 21;
      partes.gajos.push(poli(sol, [[0, 0], [Math.cos(a0) * r, Math.sin(a0) * r], [Math.cos(a1) * r, Math.sin(a1) * r]], '#fbdf78'));
    }

    var tierra = el('g', {}, svg), s = m.u / 72;
    var alto = Math.min(250 * s, (m.cero - m.cenit) * 0.62);
    var filo = cordillera(tierra, m.base + 2, alto, 210 * s, 3, '#6f97dd', '#5a83cf');
    cordillera(tierra, m.base + 2, alto * 0.62, 150 * s, 21, '#3f8f7c', '#2f7767');
    cordillera(tierra, m.base + 2, alto * 0.36, 105 * s, 47, '#59a860', '#458f50');
    var FILA = [{ a: 104, h: 58, c: '#1747d6', puerta: 1 }, { a: 118, h: 84, c: '#2f8f5b', puerta: 2 }, { a: 92, h: 56, c: '#c9562f' }, { a: 112, h: 60, c: '#2fa39a', puerta: 1 }, { a: 100, h: 82, c: '#8c4fb0', puerta: 0 }, { a: 96, h: 57, c: '#e2a11f', puerta: 1 }];
    var ancho = 0;
    FILA.forEach(function (c) { ancho += (c.a + 7) * s; });
    // La iglesia va a un lado para no quedar detrás de la persona.
    var xi = m.x + (m.W - m.x > 330 * s ? 168 : -262) * s;
    var x = m.x - 232 * s - Math.ceil(m.x / ancho) * ancho;
    for (var n = 0; x < m.W + 20; n++) { var c = FILA[n % FILA.length]; casa(tierra, x, m.base + 2, s, c); x += (c.a + 7) * s; }
    iglesia(tierra, xi, m.base + 3, s * 1.02);
    (m.W < 620 ? [[146, 158]] : [[-196, 176], [-300, 205], [392, 190], [560, 210]]).forEach(function (p) {
      var x = m.x + p[0] * s, copa = m.base - (p[1] + 40) * s;
      if (x > m.x0 || copa > m.texto) palma(tierra, x, m.base + 6, s, p[1] * s);           // ninguna detrás del texto
    });
    piso(tierra);
    // El atardecer se pinta encima de la tierra con el mismo filo de la cordillera.
    partes.velo = el('path', { d: 'M' + filo.map(function (p) { return p[0].toFixed(1) + ',' + p[1].toFixed(1); }).join('L') + 'V' + m.H + 'H-200Z', fill: '#141b55', opacity: 0 }, svg);

    partes.haz = el('polygon', { fill: 'url(#gHaz)', opacity: 0,
      points: [[m.x - 20, m.cenit], [m.x + 20, m.cenit], [m.x + 0.62 * m.u, m.y], [m.x - 0.62 * m.u, m.y]].map(function (p) { return p.join(','); }).join(' ') }, svg);
    partes.sombra = el('path', { fill: '#1b1636' }, svg);
    partes.iluminar = persona(el('g', { transform: 'translate(' + m.x + ',' + m.y + ') scale(' + (m.u / 100).toFixed(4) + ')' }, svg));
    var et = partes.etiqueta = el('g', {}, svg);
    partes.etiquetaCaja = el('rect', { height: 26, rx: 13, y: -13, fill: '#14231c' }, et);
    partes.etiquetaTxt = el('text', { 'text-anchor': 'middle', dy: '.36em', 'font-size': 14, 'font-weight': 700, fill: '#ffe08a' }, et);
  }

  /* --------------------------------------------------------- dibujar -- */

  // Dónde se ve el sol: la bóveda del cielo en proyección ortográfica.
  function enPantalla(elev, azim) {
    var e = elev * RAD, a = azim * RAD;
    var v = Math.sin(e) * COS_I + Math.cos(e) * Math.cos(a) * SEN_I;
    return [m.x - m.rx * Math.cos(e) * Math.sin(a), m.cero - m.ry * v];
  }

  function envolvente(p) {            // casco convexo, siempre en el mismo sentido
    p.sort(function (a, b) { return a[0] - b[0] || a[1] - b[1]; });
    var cruz = function (o, a, b) { return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]); };
    var media = function (lista) {
      var r = [];
      lista.forEach(function (q) { while (r.length > 1 && cruz(r[r.length - 2], r[r.length - 1], q) <= 0) r.pop(); r.push(q); });
      r.pop(); return r;
    };
    return media(p).concat(media(p.slice().reverse()));
  }

  // porMetro: cuánto se corre la sombra en el piso [px, px] por cada metro de alto
  function siluetaDeSombra(porMetro) {
    return CUERPO.map(function (tramo) {
      var p = [];
      tramo.forEach(function (d) {
        for (var i = 0; i < 16; i++) {
          var a = i * 22.5 * RAD;
          p.push([m.x + porMetro[0] * d[0] + Math.cos(a) * d[1] * m.u, m.y + porMetro[1] * d[0] + Math.sin(a) * d[1] * m.u * ESCORZO]);
        }
      });
      return 'M' + envolvente(p).map(function (q) { return q[0].toFixed(1) + ',' + q[1].toFixed(1); }).join('L') + 'Z';
    }).join('');
  }

  // d: { elev, azim, recorrido: [[elev, azim]…], largo (m), texto }
  function dibujar(d) {
    var c = luz(d.elev), visible = d.elev > 0.6;
    partes.cielo.forEach(function (s, i) { s.setAttribute('stop-color', c[i]); });
    partes.halo.forEach(function (s) { s.setAttribute('stop-color', c[3]); });
    partes.gajos.forEach(function (g, i) { g.setAttribute('fill', mezclar(c[3], i % 2 ? '#ffffff' : '#f0a92e', i % 2 ? 0.3 : 0.22)); });
    var p = enPantalla(d.elev, d.azim);
    partes.sol.setAttribute('transform', 'translate(' + p[0].toFixed(1) + ',' + p[1].toFixed(1) + ')');
    partes.arco.setAttribute('d', 'M' + d.recorrido.map(function (r) { var q = enPantalla(r[0], r[1]); return q[0].toFixed(1) + ',' + q[1].toFixed(1); }).join('L'));
    partes.velo.setAttribute('opacity', (0.5 * Math.max(0, Math.min(1, (22 - d.elev) / 24))).toFixed(3));
    var cerca = Math.max(0, Math.min(1, (d.elev - 84) / 5.4));
    partes.haz.setAttribute('opacity', cerca.toFixed(3));
    partes.mira.setAttribute('opacity', (1 - cerca).toFixed(3));
    partes.iluminar(Math.sin(d.azim * RAD) > 0);

    if (!visible) {
      partes.sombra.setAttribute('d', ''); partes.etiqueta.setAttribute('visibility', 'hidden');
      return;
    }
    var cot = 1 / Math.tan(d.elev * RAD), s = (d.azim + 180) * RAD;
    var porMetro = [-Math.sin(s) * cot * m.u, Math.cos(s) * cot * m.u * ESCORZO];
    partes.sombra.setAttribute('d', siluetaDeSombra(porMetro));
    partes.sombra.setAttribute('opacity', (0.24 + 0.3 * Math.min(1, d.elev / 45)).toFixed(3));

    // La medida, pegada a la punta. Si la punta se sale de la vista, se queda
    // en el borde; si cae detrás de la persona, baja al piso libre.
    var punta = [m.x + porMetro[0] * 1.7, m.y + porMetro[1] * 1.7];
    var ancho = d.texto.length * 7.6 + 22;
    var ex = Math.max(ancho / 2 + 10, Math.min(m.W - ancho / 2 - 10, punta[0]));
    var ey = Math.abs(ex - m.x) < 0.55 * m.u + ancho / 2 && punta[1] < m.y + 0.2 * m.u ? m.y + 0.36 * m.u : punta[1] + 24;
    partes.etiqueta.setAttribute('visibility', 'visible');
    partes.etiqueta.setAttribute('transform', 'translate(' + ex.toFixed(1) + ',' + Math.min(ey, m.piso - 16).toFixed(1) + ')');
    partes.etiquetaCaja.setAttribute('width', ancho); partes.etiquetaCaja.setAttribute('x', -ancho / 2);
    partes.etiquetaTxt.textContent = d.texto;
  }

  return { armar: armar, dibujar: dibujar, lista: function () { return m !== null; } };
})();
