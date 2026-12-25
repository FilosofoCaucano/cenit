/* Une el motor solar (motor.js) con la plaza (escena.js) y el resto de la página.
   El mismo archivo corre en la web y dentro de la app de Android. */
(function () {
  'use strict';

  var $ = function (id) { return document.getElementById(id); };
  var ES_APP = document.documentElement.getAttribute('data-donde') === 'app';
  var ALTURA = 1.7;                   // metros: la persona del dibujo
  var KM_GRADO = 111.32;
  var GRACIA = 5 * 60000;             // cuánto dura el «es ahora» después del paso
  var MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];
  var MESES_LARGO = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
  var SEMANA = ['domingo', 'lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado'];
  var quieto = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;

  var lugar;                          // { n, lat, lon, depto, cap }
  var pasos = [];                     // los dos próximos pasos cenitales, en ms
  var hoy0 = 0;                       // medianoche de hoy en Colombia, en ms
  var minutos = 720, mezcla = 1;      // lo que muestra la plaza: hora, y 0 = hoy … 1 = el día del paso
  var modo = 'cenit';
  var diaGlobo = 0, modoGlobo = 'hoy';

  function leer(k) { try { return localStorage.getItem('cenit.' + k); } catch (e) { return null; } }
  function guardar(k, v) { try { localStorage.setItem('cenit.' + k, v); } catch (e) { /* modo privado */ } }
  function svg(nombre, attrs, padre) {
    var e = document.createElementNS('http://www.w3.org/2000/svg', nombre);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (padre) padre.appendChild(e);
    return e;
  }
  function vaciar(e) { while (e.firstChild) e.removeChild(e.firstChild); return e; }

  /* ------------------------------------------- fechas y horas, siempre
     las de Colombia aunque el celular esté en otra zona horaria -------- */

  function fecha(ms) {
    var d = new Date(ms + TZ_COL * 3600000);
    return { anio: d.getUTCFullYear(), mes: d.getUTCMonth(), dia: d.getUTCDate(), semana: d.getUTCDay(),
             minutos: d.getUTCHours() * 60 + d.getUTCMinutes(), cero: ms - ((ms + TZ_COL * 3600000) % MS_DIA) };
  }
  function horaTxt(min) {
    var h = Math.floor(min / 60), m = Math.floor(min % 60);
    return (h % 12 || 12) + ':' + (m < 10 ? '0' : '') + m + '\u00a0' + (h >= 12 ? 'p.\u00a0m.' : 'a.\u00a0m.');
  }
  function corta(ms) { var f = fecha(ms); return f.dia + '\u00a0' + MESES[f.mes]; }
  function larga(ms) { var f = fecha(ms); return f.dia + ' de ' + MESES_LARGO[f.mes]; }
  function miles(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, '.'); }
  function cuantos(n, uno, varios) { return n + '\u00a0' + (n === 1 ? uno : varios); }
  function dos(n) { return n < 10 ? '0' + n : String(n); }

  function pasosDesde(l, desde, n) {
    var r = [], a = fecha(desde).anio;
    for (var y = a; r.length < n && y < a + 4; y++) {
      pasosCenitales(l.lat, l.lon, y).forEach(function (p) { if (p > desde && r.length < n) r.push(p); });
    }
    return r;
  }

  /* ------------------------------------------------------- municipios -- */

  function plano(t) { return t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(); }
  function guiones(t) { return plano(t).replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''); }

  var TODOS = [], repetidos = {};
  Object.keys(DEPTOS).forEach(function (d) {
    DEPTOS[d].forEach(function (m) {
      m.depto = d; m.clave = plano(m.n); m.claveDepto = plano(d);
      repetidos[m.clave] = (repetidos[m.clave] || 0) + 1;
      TODOS.push(m);
    });
  });
  TODOS.forEach(function (m) { m.id = guiones(repetidos[m.clave] > 1 ? m.n + ' ' + m.depto : m.n); });

  function porId(id) { for (var i = 0; i < TODOS.length; i++) if (TODOS[i].id === id) return TODOS[i]; return null; }
  function nombreLargo(l) { return l.depto === 'Bogotá D.C.' ? 'Bogotá D.C.' : l.n + ', ' + l.depto; }

  // Sin tildes ni mayúsculas: en el celular casi nadie escribe «Bogotá» con tilde.
  function buscar(texto) {
    var q = plano(texto.trim()), r = [];
    TODOS.forEach(function (m) {
      var i = m.clave.indexOf(q);
      var nota = i === 0 ? 0 : i > 0 && m.clave[i - 1] === ' ' ? 1 : i > 0 ? 2 : m.claveDepto.indexOf(q) === 0 ? 3 : -1;
      if (nota >= 0) r.push([nota, m]);
    });
    return r.sort(function (a, b) { return a[0] - b[0] || a[1].n.localeCompare(b[1].n, 'es'); }).slice(0, 60).map(function (x) { return x[1]; });
  }

  /* -------------------------------------------------------- la plaza -- */

  var recorrido = [], recorridoDe = '';

  function medir() {
    var c = $('cielo'), W = c.clientWidth, H = c.clientHeight, a = c.getBoundingClientRect();
    var caja = function (id) { var b = $(id).getBoundingClientRect(); return { x2: b.right - a.left, y1: b.top - a.top, y2: b.bottom - a.top }; };
    var r = caja('respuesta'), t = caja('reloj'), b = caja('barra'), g = { W: W, H: H };
    if (W >= 900) {                   // texto a la izquierda, plaza a la derecha
      var x0 = Math.max(r.x2, t.x2) + 20;
      g.u = Math.max(54, Math.min(86, H * 0.098, (W - x0) / 7.4));
      g.x = Math.round(x0 + (W - x0) / 2);
      g.y = H - 0.42 * 3.3 * g.u - 26;
      g.cenit = b.y2 + 38;
      g.rx = Math.min((W - x0) / 2 - 30, 430);
      g.piso = H; g.x0 = x0 + 30; g.texto = Infinity;
    } else {                          // la plaza va entre el texto y la tarjeta
      g.u = Math.max(40, Math.min(66, W / 7.4));
      g.x = W / 2;
      g.y = t.y1 - 0.42 * 3.3 * g.u - 4;
      g.cenit = r.y2 + 46;
      g.rx = Math.min(W / 2 - 24, 300);
      g.piso = t.y1; g.x0 = W / 2; g.texto = r.y2;
    }
    Escena.armar($('escena'), g);
    if (lugar) pintarPlaza();
  }

  function medida(m) {
    if (m === null) return '—';
    if (m < 0.995) return Math.round(m * 100) + '\u00a0cm';
    if (m > 20) return 'más de 20\u00a0m';
    return m.toFixed(2).replace('.', ',') + '\u00a0m';
  }

  function pintarPlaza() {
    if (!Escena.lista()) return;
    var entre = Math.round((fecha(pasos[0]).cero - hoy0) / MS_DIA);
    var cero = hoy0 + Math.round(mezcla * entre) * MS_DIA;
    var min = Math.round(minutos);
    var sol = posicionEnElCielo(cero + minutos * 60000, lugar.lat, lugar.lon);

    var de = cero + '/' + lugar.id;
    if (de !== recorridoDe) {
      recorrido = []; recorridoDe = de;
      for (var q = 340; q <= 1100; q += 8) {
        var s = posicionEnElCielo(cero + q * 60000, lugar.lat, lugar.lon);
        if (s.elev > -3) recorrido.push([s.elev, s.azim]);
      }
    }
    var largo = sol.elev > 0.6 ? ALTURA / Math.tan(sol.elev * RAD) : null;
    Escena.dibujar({ elev: sol.elev, azim: sol.azim, recorrido: recorrido, texto: medida(largo) });

    $('hora').value = min;
    $('hora').setAttribute('aria-valuetext', horaTxt(min));
    $('leeHora').textContent = horaTxt(min);
    $('leeAltura').textContent = largo === null ? '—' : Math.round(sol.elev) + '°';
    $('leeSombra').textContent = medida(largo);

    var hacia = rumbo((sol.azim + 180) % 360), razon = largo === null ? 0 : largo / ALTURA, t;
    if (largo === null) t = 'El sol está en el horizonte: todavía no hay sombra que medir.';
    else if (sol.elev > 89.4) t = 'Tu sombra desapareció: el sol está justo encima de tu cabeza.';
    else if (Math.abs(sol.elev - 45) < 0.6) t = 'A 45°, tu sombra mide lo mismo que tú y apunta al ' + hacia + '.';
    else if (razon < 0.1) t = 'Tu sombra es apenas el ' + Math.round(razon * 100) + '\u00a0% de tu altura. Ya casi.';
    else t = 'Tu sombra mide ' + razon.toFixed(1).replace('.', ',') + ' veces tu altura y apunta al ' + hacia + '.';
    if ($('nota').textContent !== t) $('nota').textContent = t;
  }

  var cuadro = 0;
  function viajar(aMinutos, aMezcla, dura) {
    cancelAnimationFrame(cuadro);
    var m0 = minutos, z0 = mezcla, t0 = null;
    var fin = function () { minutos = aMinutos; mezcla = aMezcla; pintarPlaza(); };
    if (quieto || document.hidden || !dura) return fin();
    cuadro = requestAnimationFrame(function paso(t) {
      if (t0 === null) t0 = t;
      var p = Math.min(1, (t - t0) / dura);
      if (p === 1) return fin();
      var e = 1 - Math.pow(1 - p, 3);
      minutos = m0 + (aMinutos - m0) * e; mezcla = z0 + (aMezcla - z0) * e;
      pintarPlaza();
      cuadro = requestAnimationFrame(paso);
    });
  }

  function mostrarDia(cual, dura) {
    modo = cual;
    $('fichaCenit').setAttribute('aria-pressed', cual === 'cenit');
    $('fichaHoy').setAttribute('aria-pressed', cual === 'hoy');
    if (cual === 'cenit') return viajar(fecha(pasos[0]).minutos, 1, dura);
    var ahora = fecha(Date.now()).minutos;
    var f = new Date(hoy0 + TZ_COL * 3600000);
    var medio = fecha(mediodiaSolar(f.getUTCFullYear(), f.getUTCMonth(), f.getUTCDate(), lugar.lon)).minutos;
    viajar(ahora > 380 && ahora < 1050 ? ahora : medio, 0, dura);
  }

  /* ----------------------------------------------------- la respuesta -- */

  function pintarCuenta() {
    var falta = pasos[0] - Date.now();
    if (falta < -GRACIA || fecha(Date.now()).cero !== hoy0) return aplicar(lugar, true);
    if (falta <= 0) {
      $('antes').textContent = '¡Sal a mirar tu sombra!'; $('cuanto').textContent = 'Es ahora'; $('cuenta').textContent = '';
      return;
    }
    var s = Math.floor(falta / 1000), d = Math.floor(s / 86400), h = Math.floor(s % 86400 / 3600), m = Math.floor(s % 3600 / 60);
    $('antes').textContent = 'Tu sombra desaparece en';
    var t = d ? cuantos(d, 'día', 'días') : h ? cuantos(h, 'hora', 'horas') : m ? cuantos(m, 'minuto', 'minutos') : cuantos(s, 'segundo', 'segundos');
    if ($('cuanto').textContent !== t) $('cuanto').textContent = t;
    $('cuenta').textContent = 'Faltan ' + (d ? d + '\u00a0d ' : '') + dos(h) + '\u00a0h ' + dos(m) + '\u00a0min ' + dos(s % 60) + '\u00a0s';
  }

  function aplicar(l, seguir) {
    var otro = !!lugar && lugar !== l;
    lugar = l;
    var ahora = Date.now();
    hoy0 = fecha(ahora).cero;
    pasos = pasosDesde(l, ahora - GRACIA, 2);
    guardar('lugar', l.id);

    var f = fecha(pasos[0]);
    $('lugarNombre').textContent = nombreLargo(l);
    $('cuando').textContent = 'El ' + SEMANA[f.semana] + ' ' + larga(pasos[0]) + ' a las ' + horaTxt(f.minutos);
    $('fichaCenit').textContent = 'El ' + larga(pasos[0]);
    pintarCuenta();

    // El sol pasa por el norte desde el paso de la primera mitad del año hasta el de la segunda.
    var subida = fecha(pasos[0]).mes < 6 ? pasos[0] : pasos[1], bajada = subida === pasos[0] ? pasos[1] : pasos[0];
    $('anioTxt').textContent = 'Entre el ' + larga(subida) + ' y el ' + larga(bajada) + ', el sol del mediodía pasa al norte de ' + l.n +
      '. El resto del año pasa al sur. Tu sombra desaparece los dos días en que cambia de lado.';
    var ul = vaciar($('fechas'));
    pasos.forEach(function (p) {
      var g = fecha(p), li = document.createElement('li');
      [['b', corta(p)], ['span', SEMANA[g.semana] + ' de ' + g.anio], ['span', horaTxt(g.minutos)]].forEach(function (x) {
        var e = document.createElement(x[0]); e.textContent = x[1]; li.appendChild(e);
      });
      ul.appendChild(li);
    });

    pintarCurva();
    armarGlobo();
    irGlobo(modoGlobo);
    if (seguir) mostrarDia(modo, 0); else pintarPlaza();
    // Los avisos viejos solo se quitan al cambiar de lugar: uno que Android
    // todavía no ha entregado se perdería.
    if (avisoActivo) (otro ? quitarAvisos() : Promise.resolve()).then(function () { programarAviso(true); });
  }

  /* -------------------------------------------------- la curva del año -- */

  function alturaMediodia(dia) {       // dia: cuántos días desde hoy
    var f = new Date(hoy0 + dia * MS_DIA + TZ_COL * 3600000);
    var d = declinacionEnMediodia(f.getUTCFullYear(), f.getUTCMonth(), f.getUTCDate(), lugar.lon);
    return 90 - Math.abs(lugar.lat - d);
  }

  var lupa = null;                     // la lectura que sigue al dedo o al ratón
  function pintarCurva() {
    var s = vaciar($('curva')), W = s.clientWidth, H = s.clientHeight;
    if (!W) return;
    s.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    var x0 = 4, x1 = W - 6, y90 = 46, yBase = H - 30, MIN = 50;
    var X = function (d) { return x0 + (x1 - x0) * d / 365; };
    var Y = function (g) { return yBase - (g - MIN) / (90 - MIN) * (yBase - y90); };
    var t = function (x, y, txt, a) { var e = svg('text', { x: x.toFixed(1), y: y.toFixed(1), 'font-size': 14.5, fill: 'var(--suave)' }, s); for (var k in a) e.setAttribute(k, a[k]); e.textContent = txt; return e; };

    var gr = svg('linearGradient', { id: 'gCurva', x1: 0, y1: 0, x2: 0, y2: 1 }, svg('defs', {}, s));
    svg('stop', { offset: 0, 'stop-color': '#e2b23c', 'stop-opacity': 0.42 }, gr);
    svg('stop', { offset: 1, 'stop-color': '#e2b23c', 'stop-opacity': 0 }, gr);

    [60, 75, 90].forEach(function (g) {
      svg('line', { x1: 0, x2: W, y1: Y(g), y2: Y(g), stroke: g === 90 ? 'var(--texto)' : 'var(--linea)', 'stroke-width': g === 90 ? 1.5 : 1, 'stroke-dasharray': g === 90 ? '2 6' : 'none', 'stroke-linecap': 'round' }, s);
    });
    var puntos = [];
    for (var d = 0; d <= 365; d++) puntos.push(X(d).toFixed(1) + ',' + Y(alturaMediodia(d)).toFixed(1));
    svg('path', { d: 'M' + puntos.join('L') + 'L' + x1 + ',' + yBase + 'L' + x0 + ',' + yBase + 'Z', fill: 'url(#gCurva)' }, s);
    svg('path', { d: 'M' + puntos.join('L'), fill: 'none', stroke: 'var(--curva)', 'stroke-width': 2.5, 'stroke-linejoin': 'round' }, s);
    [60, 75].forEach(function (g) { t(W, Y(g) + (g === 60 ? 16 : -5), g + '°', { 'text-anchor': 'end' }); });

    var paso = W < 520 ? 2 : 1;
    for (d = 0; d < 365; d++) {
      var f = fecha(hoy0 + d * MS_DIA + 1);
      if (f.dia === 1 && (f.mes % paso === 0) && X(d) < W - 24) {
        svg('line', { x1: X(d), x2: X(d), y1: yBase, y2: yBase + 5, stroke: 'var(--linea)' }, s);
        t(X(d) + 3, H - 9, MESES[f.mes]);
      }
    }
    var dias = pasos.map(function (p) { return Math.round((fecha(p).cero - hoy0) / MS_DIA); });
    var lado = fecha(pasos[0]).mes < 6 ? ['al sur', 'al norte', 'al sur'] : ['al norte', 'al sur', 'al norte'];
    [[0, dias[0]], [dias[0], dias[1]], [dias[1], 365]].forEach(function (r, i) {
      if (X(r[1]) - X(r[0]) > 66) t((X(r[0]) + X(r[1])) / 2, yBase - 12, lado[i], { 'text-anchor': 'middle' });
    });
    pasos.forEach(function (p, i) {
      if (dias[i] > 365) return;
      var x = X(dias[i]), y = Y(alturaMediodia(dias[i]));
      svg('circle', { cx: x, cy: y, r: 8, fill: '#e2b23c', stroke: 'var(--fondo)', 'stroke-width': 3 }, s);
      t(Math.max(24, Math.min(W - 24, x)), y - 17, corta(p), { 'text-anchor': 'middle', 'font-weight': 700, 'font-size': 16, fill: 'var(--texto)' });
    });
    t(0, y90 - 34, '90°, justo encima', {});

    lupa = { g: svg('g', { visibility: 'hidden', 'pointer-events': 'none' }, s), W: W, X: X, Y: Y, x0: x0, x1: x1 };
    lupa.linea = svg('line', { y1: y90 - 8, y2: yBase, stroke: 'var(--texto)', 'stroke-width': 1.5 }, lupa.g);
    lupa.punto = svg('circle', { r: 6, fill: 'var(--texto)', stroke: 'var(--fondo)', 'stroke-width': 2 }, lupa.g);
    lupa.caja = svg('rect', { y: yBase - 52, height: 30, rx: 8, fill: 'var(--texto)' }, lupa.g);
    lupa.txt = svg('text', { y: yBase - 32, 'text-anchor': 'middle', 'font-size': 15, 'font-weight': 700, fill: 'var(--fondo)' }, lupa.g);
  }
  function leerCurva(d) {
    if (!lupa) return;
    if (d === null) return lupa.g.setAttribute('visibility', 'hidden');
    d = Math.max(0, Math.min(365, Math.round(d))); lupa.d = d;
    var g = alturaMediodia(d), x = lupa.X(d), txt = corta(hoy0 + d * MS_DIA + 1) + ': ' + (g > 89.75 ? 'sin sombra' : Math.round(g) + '°');
    var w = txt.length * 8 + 20, cx = Math.max(w / 2, Math.min(lupa.W - w / 2, x));
    lupa.linea.setAttribute('x1', x); lupa.linea.setAttribute('x2', x);
    lupa.punto.setAttribute('cx', x); lupa.punto.setAttribute('cy', lupa.Y(g));
    lupa.caja.setAttribute('x', cx - w / 2); lupa.caja.setAttribute('width', w);
    lupa.txt.setAttribute('x', cx); lupa.txt.textContent = txt;
    lupa.g.setAttribute('visibility', 'visible');
  }

  /* --------------------------------------------------------- el globo --
     Visto siempre desde tu meridiano: a mediodía el sol está sobre él por
     definición, así que sube y baja en línea recta entre los trópicos. */

  var G = 220, R = 200, solG, nocheG;
  function gy(lat) { return G - R * Math.sin(lat * RAD); }

  function armarGlobo() {
    var s = vaciar($('globo'));
    var proyectar = function (lista) {
      return lista.map(function (a) {
        var p = [];
        for (var i = 0; i < a.length; i += 2) {
          var la = a[i + 1] / 10 * RAD, lo = (a[i] / 10 - lugar.lon) * RAD;
          var x = Math.cos(la) * Math.sin(lo), y = Math.sin(la);
          if (Math.cos(la) * Math.cos(lo) < 0) { var k = Math.hypot(x, y) || 1; x /= k; y /= k; }
          p.push((G + R * x).toFixed(1) + ',' + (G - R * y).toFixed(1));
        }
        return 'M' + p.join('L') + 'Z';
      }).join('');
    };
    var rec = svg('clipPath', { id: 'rGlobo' }, svg('defs', {}, s));
    svg('circle', { cx: G, cy: G, r: R }, rec);
    svg('circle', { cx: G, cy: G, r: R + 12, fill: '#2f68ea', opacity: 0.28 }, s);
    var d = svg('g', { 'clip-path': 'url(#rGlobo)' }, s);
    svg('circle', { cx: G, cy: G, r: R, fill: '#2459dd' }, d);
    svg('path', { d: proyectar(TIERRA), fill: '#4f9f68' }, d);
    svg('path', { d: proyectar(COLOMBIA), fill: '#ffd45c' }, d);
    var yN = gy(LIMITE_TROPICO), yS = gy(-LIMITE_TROPICO);
    svg('rect', { x: 0, width: 440, y: yN, height: yS - yN, fill: '#ffd45c', opacity: 0.13 }, d);
    [[yN, 'Trópico de Cáncer'], [G, 'Ecuador'], [yS, 'Trópico de Capricornio']].forEach(function (l, i) {
      svg('line', { x1: 0, x2: 440, y1: l[0], y2: l[0], stroke: i === 1 ? '#fff8e7' : '#ffd45c', 'stroke-width': 1.6, 'stroke-dasharray': i === 1 ? 'none' : '6 6', opacity: 0.85 }, d);
      var mitad = Math.sqrt(R * R - Math.pow(l[0] - G, 2));
      svg('text', { x: (G - mitad + 14).toFixed(1), y: l[0] + (i === 2 ? 24 : -8), 'font-size': 14.5, 'font-weight': 700, fill: '#fff8e7' }, d).textContent = l[1];
    });
    nocheG = svg('path', { fill: '#081442', opacity: 0.5 }, d);
    svg('line', { x1: G, x2: G, y1: yN, y2: yS, stroke: '#fff8e7', 'stroke-width': 2, 'stroke-dasharray': '1 7', 'stroke-linecap': 'round' }, s);
    solG = svg('g', {}, s);
    svg('circle', { r: 25, fill: '#ffe08a', opacity: 0.32 }, solG);
    for (var i = 0; i < 12; i++) {
      var a0 = i * 30 * RAD, a1 = a0 + 30 * RAD;
      svg('polygon', { points: '0,0 ' + 15 * Math.cos(a0) + ',' + 15 * Math.sin(a0) + ' ' + 15 * Math.cos(a1) + ',' + 15 * Math.sin(a1), fill: i % 2 ? '#fbdf78' : '#f0b93a' }, solG);
    }
    var y = gy(lugar.lat);
    svg('circle', { cx: G, cy: y, r: 6.5, fill: '#c9562f', stroke: '#fff8e7', 'stroke-width': 2.5 }, s);
    var n = svg('text', { x: G + 14, y: y + 5, 'font-size': 16, 'font-weight': 700, fill: '#fff8e7', stroke: '#0b1d5c', 'stroke-width': 4, 'stroke-linejoin': 'round', 'paint-order': 'stroke' }, s);
    n.textContent = lugar.n;
  }

  function pintarGlobo() {
    var f = new Date(hoy0 + diaGlobo * MS_DIA + TZ_COL * 3600000);
    var decl = declinacionEnMediodia(f.getUTCFullYear(), f.getUTCMonth(), f.getUTCDate(), lugar.lon);
    solG.setAttribute('transform', 'translate(' + G + ',' + gy(decl).toFixed(1) + ')');
    // El casquete donde ese día no amanece: detrás del límite entre luz y sombra
    var ry = (R * Math.cos(decl * RAD)).toFixed(1), arriba = decl < 0 ? 1 : 0;
    nocheG.setAttribute('d', 'M' + (G - R) + ',' + G + 'A' + R + ',' + R + ' 0 0 ' + arriba + ' ' + (G + R) + ',' + G + 'A' + R + ',' + ry + ' 0 0 ' + (1 - arriba) + ' ' + (G - R) + ',' + G + 'Z');
    var sep = decl - lugar.lat, km = Math.round(Math.abs(sep) * KM_GRADO / 10) * 10;
    $('dia').value = diaGlobo;
    $('diaTxt').textContent = larga(hoy0 + diaGlobo * MS_DIA + 1);
    $('dia').setAttribute('aria-valuetext', $('diaTxt').textContent);
    $('globoNota').textContent = Math.abs(sep) < 0.25
      ? 'El sol cae recto sobre ' + lugar.n + ': a mediodía no hay sombra.'
      : 'El sol cae recto a ' + miles(km) + '\u00a0km al ' + (sep > 0 ? 'norte' : 'sur') + ' de ' + lugar.n + '. A mediodía, las sombras apuntan al ' + (sep > 0 ? 'sur' : 'norte') + '.';
  }

  function irGlobo(cual) {
    modoGlobo = cual;
    $('gHoy').setAttribute('aria-pressed', cual === 'hoy');
    $('gCenit').setAttribute('aria-pressed', cual === 'cenit');
    if (cual === 'hoy') diaGlobo = 0;
    if (cual === 'cenit') diaGlobo = Math.round((fecha(pasos[0]).cero - hoy0) / MS_DIA);
    pintarGlobo();
  }

  /* ------------------------------------------------ que no se te pase --
     En la web: un evento de calendario por cada fecha, con dos avisos.
     En la app: notificaciones para las próximas cuatro fechas, que son dos
     años, así nadie tiene que volver a abrirla. Las alarmas son inexactas (las
     exactas piden un permiso especial) y Android puede entregarlas hasta una
     hora tarde. Por eso la del mismo día sale dos horas antes. */

  var avisoActivo = ES_APP && leer('aviso') === '1';

  function notificaciones() { return window.Capacitor && window.Capacitor.Plugins && window.Capacitor.Plugins.LocalNotifications; }
  function vispera(p) { return fecha(p).cero - 5 * 3600000; }        // 7 p. m. del día anterior

  function pintarBoton() {
    $('avisoTxt').textContent = !ES_APP ? 'Guardar la fecha' : avisoActivo ? 'Te vamos a avisar' : 'Avísame el día antes';
    $('aviso').setAttribute('aria-pressed', avisoActivo);
  }

  function programarAviso(callado) {
    var ln = notificaciones(), ahora = Date.now(), lista = [];
    if (!ln) return Promise.resolve(false);
    pasosDesde(lugar, ahora, 4).forEach(function (p) {
      var f = fecha(p), h = horaTxt(f.minutos), id = f.anio * 1000 + f.mes * 10;     // el mismo cada vez: al reprogramar se reemplaza
      [[vispera(p), 'Mañana desaparece tu sombra', 'A las ' + h + ' en ' + lugar.n + ', el sol queda justo encima.'],
        [p - 2 * 3600000, 'Hoy desaparece tu sombra', 'A las ' + h + ' en ' + lugar.n + '. Sal unos minutos antes y mírala.']].forEach(function (a, i) {
        if (a[0] > ahora) lista.push({ id: id + i, title: a[1], body: a[2], schedule: { at: new Date(a[0]) } });
      });
    });
    return ln.schedule({ notifications: lista })
      .then(function () { if (!callado) recado('Listo: te avisamos la noche anterior y el mismo día.'); return true; })
      .catch(function () { if (!callado) recado('No se pudo programar el aviso. Intenta otra vez.'); return false; });
  }

  function quitarAvisos() {
    var ln = notificaciones();
    if (!ln) return Promise.resolve();
    return ln.getPending().then(function (r) {
      if (r.notifications.length) return ln.cancel({ notifications: r.notifications.map(function (n) { return { id: n.id }; }) });
    }).catch(function () {});
  }

  function alternarAviso() {
    var ln = notificaciones();
    if (!ES_APP || !ln) return guardarCalendario();
    var cambiar = function (v) { avisoActivo = v; guardar('aviso', v ? '1' : '0'); pintarBoton(); };
    if (avisoActivo) {
      quitarAvisos().then(function () { cambiar(false); recado('Aviso quitado.'); });
      return;
    }
    ln.requestPermissions().then(function (r) {
      if (r.display !== 'granted') return recado('Para avisarte, permite las notificaciones en los ajustes del teléfono.');
      return programarAviso(false).then(function (ok) { if (ok) cambiar(true); });
    }).catch(function () { recado('No se pudo pedir el permiso de notificaciones.'); });
  }

  function sello(ms) { return new Date(ms).toISOString().replace(/[-:]|\.\d{3}/g, ''); }
  function calendario(l, lista, ahora) {
    var limpio = function (t) { return t.replace(/\u00a0/g, ' ').replace(/([,;\\])/g, '\\$1'); };
    var r = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Cenit//Dia sin sombra//ES', 'CALSCALE:GREGORIAN'];
    lista.forEach(function (p) {
      var h = horaTxt(fecha(p).minutos);
      r.push('BEGIN:VEVENT', 'UID:' + l.id + '-' + sello(p) + '@cenit', 'DTSTAMP:' + sello(ahora), 'DTSTART:' + sello(p), 'DTEND:' + sello(p + 10 * 60000),
        'SUMMARY:' + limpio('Día sin sombra en ' + l.n),
        'DESCRIPTION:' + limpio('A las ' + h + ' el sol queda justo encima. Sal a ver cómo tu sombra desaparece.'));
      [vispera(p), p - 45 * 60000].forEach(function (a) { r.push('BEGIN:VALARM', 'ACTION:DISPLAY', 'DESCRIPTION:' + limpio('Día sin sombra: ' + h), 'TRIGGER;VALUE=DATE-TIME:' + sello(a), 'END:VALARM'); });
      r.push('END:VEVENT');
    });
    return r.concat('END:VCALENDAR').map(function (x) {        // renglones de 75 bytes como máximo
      var partes = [], actual = '', peso = 0;
      Array.from(x).forEach(function (c) { var b = unescape(encodeURIComponent(c)).length; if (peso + b > 73) { partes.push(actual); actual = ' '; peso = 1; } actual += c; peso += b; });
      return partes.concat(actual).join('\r\n');
    }).join('\r\n') + '\r\n';
  }
  function guardarCalendario() {
    var a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([calendario(lugar, pasos, Date.now())], { type: 'text/calendar;charset=utf-8' }));
    a.download = 'dia-sin-sombra-' + lugar.id + '.ics';
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 30000);
    recado('Abre el archivo descargado para guardar las dos fechas.');
  }

  function enlace() { return location.origin === 'null' || location.protocol === 'file:' ? 'https://filosofocaucano.github.io/cenit/#' + lugar.id : location.origin + location.pathname + '#' + lugar.id; }
  function compartir() {
    var f = fecha(pasos[0]);
    var t = 'En ' + lugar.n + ' tu sombra desaparece el ' + larga(pasos[0]) + ' a las ' + horaTxt(f.minutos);     // ya termina en punto: «p. m.»
    if (navigator.share) return navigator.share({ title: 'Cenit', text: t, url: enlace() }).catch(function () {});
    if (navigator.clipboard) return navigator.clipboard.writeText(t + ' ' + enlace()).then(function () { recado('Enlace copiado.'); }, function () { recado(enlace()); });
    recado(enlace());
  }

  var relojRecado = 0;
  function recado(t) {
    $('recado').textContent = t; $('recado').classList.add('ver');
    clearTimeout(relojRecado);
    relojRecado = setTimeout(function () { $('recado').classList.remove('ver'); }, 3600);
  }

  /* ------------------------------------------------- elegir municipio --
     Al abrir la hoja se empuja una entrada al historial, para que el botón
     atrás del celular suba un nivel o la cierre, y no se salga de la app. */

  var hoja = $('hoja'), abierto = null;

  function boton(texto, detalle, fin, actual, alTocar) {
    var b = document.createElement('button'), s = document.createElement('span');
    b.type = 'button'; s.textContent = texto; b.appendChild(s);
    if (detalle) { var m = document.createElement('small'); m.textContent = detalle; s.appendChild(m); }
    if (fin) { var n = document.createElement('span'); n.className = 'num'; n.textContent = fin; b.appendChild(n); }
    if (actual) b.setAttribute('aria-current', 'true');
    b.addEventListener('click', alTocar);
    return b;
  }
  function pintarLista() {
    var q = $('buscar').value.trim(), l = vaciar($('lista'));
    $('hojaAtras').hidden = !abierto && !q;
    $('ubicar').hidden = !!abierto || !!q || !navigator.geolocation;
    $('hojaTitulo').textContent = q ? 'Resultados' : abierto || '¿Dónde estás?';
    if (q || abierto) {
      var hay = q ? buscar(q) : DEPTOS[abierto];
      hay.forEach(function (m) { l.appendChild(boton(m.n, q ? m.depto : '', m.cap && !q ? 'capital' : '', m === lugar, function () { elegir(m); })); });
      if (!hay.length) { var p = document.createElement('p'); p.textContent = 'Ese municipio no está en la lista. Prueba con uno cercano: la fecha cambia muy poco.'; l.appendChild(p); }
    } else {
      Object.keys(DEPTOS).sort(function (a, b) { return a.localeCompare(b, 'es'); }).forEach(function (d) {
        l.appendChild(boton(d, '', DEPTOS[d].length > 1 ? String(DEPTOS[d].length) : '', d === lugar.depto, function () {
          if (DEPTOS[d].length === 1) return elegir(DEPTOS[d][0]);
          abierto = d; pintarLista(); $('hojaTitulo').focus && l.firstChild.focus();
        }));
      });
    }
    l.scrollTop = 0;
  }
  function subirNivel() { abierto = null; $('buscar').value = ''; pintarLista(); }
  function abrirHoja() {
    abierto = null; $('buscar').value = ''; pintarLista(); hoja.showModal();
    if (matchMedia('(pointer: fine)').matches) $('buscar').focus(); else $('hojaCerrar').focus();
    try { history.pushState({ hoja: 1 }, ''); } catch (e) { /* archivo local */ }
  }
  function cerrarHoja() {
    hoja.close();
    if (history.state && history.state.hoja) history.back(); else escribirEnlace();
  }
  function escribirEnlace() {
    if (!ES_APP) try { history.replaceState(null, '', '#' + lugar.id); } catch (e) { /* archivo local */ }
  }
  window.addEventListener('popstate', function () {
    if (!hoja.open) return escribirEnlace();
    if (abierto || $('buscar').value) { subirNivel(); try { history.pushState({ hoja: 1 }, ''); } catch (e) { /* archivo local */ } } else hoja.close();
  });
  function elegir(m) {
    aplicar(m, true); cerrarHoja();
    window.scrollTo(0, 0);
    amanecer();
  }
  function ubicar() {
    recado('Buscando dónde estás…');
    navigator.geolocation.getCurrentPosition(function (p) {
      var la = p.coords.latitude, lo = p.coords.longitude, mejor = null, menor = Infinity;
      TODOS.forEach(function (m) { var d = Math.hypot(m.lat - la, (m.lon - lo) * Math.cos(la * RAD)); if (d < menor) { menor = d; mejor = m; } });
      if (menor * KM_GRADO > 250) return recado('Estás lejos de Colombia. Elige un municipio de la lista.');
      elegir(mejor); recado('Lo más cerca de ti en la lista: ' + mejor.n + '.');
    }, function () { recado('No pudimos ver tu ubicación. Elige tu municipio de la lista.'); }, { timeout: 12000, maximumAge: 600000 });
  }

  /* --------------------------------------------------------- arranque -- */

  function amanecer() { minutos = 372; mezcla = 1; mostrarDia('cenit', 1900); }

  $('lugar').addEventListener('click', abrirHoja);
  $('hojaCerrar').addEventListener('click', cerrarHoja);
  $('hojaAtras').addEventListener('click', subirNivel);
  $('buscar').addEventListener('input', pintarLista);
  $('ubicar').addEventListener('click', ubicar);
  hoja.addEventListener('cancel', function (e) { e.preventDefault(); if (abierto || $('buscar').value) subirNivel(); else cerrarHoja(); });
  hoja.addEventListener('click', function (e) { if (e.target === hoja) cerrarHoja(); });
  $('aviso').addEventListener('click', alternarAviso);
  $('compartir').addEventListener('click', compartir);
  $('fichaCenit').addEventListener('click', function () { mostrarDia('cenit', 900); });
  $('fichaHoy').addEventListener('click', function () { mostrarDia('hoy', 900); });
  $('hora').addEventListener('input', function () { cancelAnimationFrame(cuadro); minutos = Number(this.value); pintarPlaza(); });
  $('dia').addEventListener('input', function () { modoGlobo = null; diaGlobo = Number(this.value); irGlobo(null); });
  $('gHoy').addEventListener('click', function () { irGlobo('hoy'); });
  $('gCenit').addEventListener('click', function () { irGlobo('cenit'); });
  $('diaIni').textContent = 'Hoy'; $('diaFin').textContent = 'En un año';
  var c = $('curva');
  c.setAttribute('tabindex', '0');
  var alDedo = function (e) { if (lupa) leerCurva((e.clientX - c.getBoundingClientRect().left - lupa.x0) / (lupa.x1 - lupa.x0) * 365); };
  c.addEventListener('pointermove', alDedo); c.addEventListener('pointerdown', alDedo);
  c.addEventListener('pointerleave', function () { leerCurva(null); });
  c.addEventListener('blur', function () { leerCurva(null); });
  c.addEventListener('keydown', function (e) {
    var k = { ArrowRight: 1, ArrowLeft: -1, PageUp: 30, PageDown: -30 }[e.key];
    if (k) { e.preventDefault(); leerCurva((lupa.d || 0) + k); }
  });
  $('tema').addEventListener('click', function () {
    var t = document.documentElement.getAttribute('data-tema') === 'oscuro' ? 'claro' : 'oscuro';
    document.documentElement.setAttribute('data-tema', t); guardar('tema', t);
  });
  window.addEventListener('hashchange', function () { var m = porId(location.hash.slice(1)); if (m && m !== lugar) { aplicar(m, true); amanecer(); } });
  document.addEventListener('visibilitychange', function () { if (!document.hidden) pintarCuenta(); });

  pintarBoton();
  aplicar(porId(location.hash.slice(1)) || porId(leer('lugar')) || porId('bogota'));
  medir();
  amanecer();
  setInterval(pintarCuenta, 1000);

  var ancho = 0, espera = 0;
  var remedir = function () {
    clearTimeout(espera);
    espera = setTimeout(function () { medir(); if (innerWidth !== ancho) { ancho = innerWidth; pintarCurva(); } }, 60);
  };
  if (window.ResizeObserver) { var ro = new ResizeObserver(remedir); ['cielo', 'respuesta', 'reloj'].forEach(function (id) { ro.observe($(id)); }); }
  else window.addEventListener('resize', remedir);

  if (!ES_APP && 'serviceWorker' in navigator && location.protocol === 'https:') navigator.serviceWorker.register('sw.js');

  window.Cenit = { buscar: buscar, calendario: calendario, porId: porId, pasosDesde: pasosDesde };   // para las pruebas
})();
