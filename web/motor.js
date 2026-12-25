/* =====================================================================
   MOTOR SOLAR — puerto directo de solar.py y zenith.py
   ---------------------------------------------------------------------
   Algoritmo NOAA / Meeus. Precisión típica: declinación ~0,01°,
   ecuación del tiempo ~pocos segundos.

   Todo se calcula en el dispositivo a partir de la latitud y la
   longitud: no hay tabla de fechas que se venza ni servidor que llamar.

   tests/test_paridad.py corre este mismo archivo en Node contra el motor
   de Python. Aquí no puede entrar nada que toque el DOM.
   ===================================================================== */

var RAD = Math.PI / 180;
var TZ_COL = -5;               // Colombia no usa horario de verano
var LIMITE_TROPICO = 23.437;   // más allá de esta latitud el sol nunca llega al cenit
var MS_DIA = 86400000;

// Época Unix = día juliano 2440587.5
function diaJuliano(ms) { return ms / MS_DIA + 2440587.5; }

// Devuelve {decl: grados, eot: minutos}
function posicionSolar(jd) {
  var t = (jd - 2451545.0) / 36525.0;
  var l0 = (280.46646 + t * (36000.76983 + t * 0.0003032)) % 360;
  var m = 357.52911 + t * (35999.05029 - 0.0001537 * t);
  var mr = m * RAD;
  var e = 0.016708634 - t * (0.000042037 + 0.0000001267 * t);

  var c = (1.914602 - t * (0.004817 + 0.000014 * t)) * Math.sin(mr)
        + (0.019993 - 0.000101 * t) * Math.sin(2 * mr)
        + 0.000289 * Math.sin(3 * mr);

  var omega = 125.04 - 1934.136 * t;
  var aparente = l0 + c - 0.00569 - 0.00478 * Math.sin(omega * RAD);

  var eps0 = 23 + (26 + (21.448 - t * (46.815 + t * (0.00059 - t * 0.001813))) / 60) / 60;
  var eps = eps0 + 0.00256 * Math.cos(omega * RAD);

  var decl = Math.asin(Math.sin(eps * RAD) * Math.sin(aparente * RAD)) / RAD;

  var y = Math.pow(Math.tan(eps * RAD / 2), 2);
  var l0r = l0 * RAD;
  var eot = 4 * (y * Math.sin(2 * l0r)
               - 2 * e * Math.sin(mr)
               + 4 * e * y * Math.sin(mr) * Math.cos(2 * l0r)
               - 0.5 * y * y * Math.sin(4 * l0r)
               - 1.25 * e * e * Math.sin(2 * mr)) / RAD;

  return { decl: decl, eot: eot };
}

// Instante UTC (ms) en que el sol cruza el meridiano del lugar
function mediodiaSolar(anio, mes, dia, lon) {
  var medianoche = Date.UTC(anio, mes, dia);
  var eot = posicionSolar(diaJuliano(medianoche + 12 * 3600000)).eot;
  return medianoche + (720 - 4 * lon - eot) * 60000;
}

function declinacionEnMediodia(anio, mes, dia, lon) {
  return posicionSolar(diaJuliano(mediodiaSolar(anio, mes, dia, lon))).decl;
}

/* Posición del sol en el cielo: {elev, azim} en grados. El azimut se mide
   desde el norte y en sentido horario, como una brújula: 0=N, 90=E, 180=S,
   270=O. Puerto de solar.horizontal_position(). */
function posicionEnElCielo(ms, lat, lon) {
  var p = posicionSolar(diaJuliano(ms));
  var d = new Date(ms);
  var minutosUTC = d.getUTCHours() * 60 + d.getUTCMinutes() + d.getUTCSeconds() / 60;
  var horaSolar = minutosUTC + 4 * lon + p.eot;
  // Ángulo horario: negativo antes del mediodía solar, positivo después.
  var angulo = (horaSolar / 4 - 180) * RAD;

  var elev = Math.asin(Math.sin(lat * RAD) * Math.sin(p.decl * RAD)
           + Math.cos(lat * RAD) * Math.cos(p.decl * RAD) * Math.cos(angulo)) / RAD;

  // atan2 y no acos: acos pierde el signo (no distingue este de oeste) y se
  // vuelve inestable justo cuando el sol pasa cerca del cenit.
  var azim = Math.atan2(
    -Math.cos(p.decl * RAD) * Math.sin(angulo),
    Math.sin(p.decl * RAD) * Math.cos(lat * RAD)
      - Math.cos(p.decl * RAD) * Math.sin(lat * RAD) * Math.cos(angulo)
  ) / RAD;

  return { elev: elev, azim: (azim % 360 + 360) % 360 };
}

function elevacionSolar(ms, lat, lon) {
  return posicionEnElCielo(ms, lat, lon).elev;
}

function azimutSolar(ms, lat, lon) {
  return posicionEnElCielo(ms, lat, lon).azim;
}

/* Hacia dónde apunta la sombra: justo al contrario que el sol. Es el dato
   que delata el paso cenital sin instrumentos — medio año la sombra del
   mediodía apunta al sur y el otro medio al norte, y el día que se da
   vuelta es el del paso. */
function azimutSombra(ms, lat, lon) {
  return (azimutSolar(ms, lat, lon) + 180) % 360;
}

/* Los ocho rumbos de la rosa de los vientos, girando en el sentido de las
   agujas del reloj desde el norte. Tiene que dar el mismo nombre que
   solar.rumbo() en el escritorio, y hay una prueba que lo comprueba. */
var RUMBOS = ['norte', 'noreste', 'este', 'sureste',
              'sur', 'suroeste', 'oeste', 'noroeste'];

function rumbo(azimut) {
  return RUMBOS[Math.floor(((azimut % 360 + 360) % 360) / 45 + 0.5) % 8];
}

/* Pasos cenitales del año: los días en que la declinación solar al
   mediodía local iguala la latitud del lugar. Mismo método que
   zenith.py, para que escritorio y móvil den exactamente lo mismo. */
function pasosCenitales(lat, lon, anio) {
  if (Math.abs(lat) > LIMITE_TROPICO) return [];

  var dias = Math.round((Date.UTC(anio + 1, 0, 1) - Date.UTC(anio, 0, 1)) / MS_DIA);
  var difs = [];
  for (var i = 0; i <= dias; i++) {
    var f = new Date(Date.UTC(anio, 0, 1 + i));
    difs.push(declinacionEnMediodia(f.getUTCFullYear(), f.getUTCMonth(), f.getUTCDate(), lon) - lat);
  }

  var pasos = [];
  for (var j = 0; j < difs.length - 1; j++) {
    var d0 = difs[j], d1 = difs[j + 1], k = null;
    // Nos quedamos con el día en que el sol pasa más cerca del cenit.
    // Comparar |d0| con |d1| en vez de redondear evita depender del modo de
    // redondeo, que difiere entre Python y JS y en un empate exacto daba
    // días distintos en cada plataforma.
    if (d0 === 0) k = j;
    else if (d0 * d1 < 0) k = (Math.abs(d0) <= Math.abs(d1)) ? j : j + 1;
    if (k === null) continue;
    var g = new Date(Date.UTC(anio, 0, 1 + k));
    pasos.push(mediodiaSolar(g.getUTCFullYear(), g.getUTCMonth(), g.getUTCDate(), lon));
  }
  return pasos;
}
