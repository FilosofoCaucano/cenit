/* Los textos en los tres idiomas. index.html trae el español escrito; aquí
   están las otras dos versiones de esos textos (FIJOS) y las frases que arma
   app.js con fechas y medidas (FRASES), que sí van en los tres.
   Se carga antes que los demás archivos y cambia la página antes de pintarla. */
var IDIOMAS = { es: 'es-CO', en: 'en', pt: 'pt-BR' };

var IDIOMA = (function () {
  var pedido = null;
  try { pedido = new URLSearchParams(location.search).get('lang'); if (!IDIOMAS[pedido]) pedido = localStorage.getItem('cenit.idioma'); } catch (e) { /* modo privado */ }
  if (IDIOMAS[pedido]) return pedido;
  var del = (navigator.language || 'es').slice(0, 2).toLowerCase();
  return IDIOMAS[del] ? del : 'en';
})();

var FIJOS = {
  en: {
    titulo: 'Cenit: the day without shadows in Colombia',
    resumen: 'Twice a year the sun is right above you and your shadow disappears. See the exact date and time in 280 towns of Colombia.',
    escena: 'A colonial square with a compass rose on the ground. In the middle, a person with a hat and a ruana; their shadow moves with the sun.',
    idioma: 'Language', tema: 'Switch between light and dark background', descargar: 'Download', cambiar: 'Change', compartir: 'Share',
    queDia: 'Which day to show', hoy: 'Today', hora: 'Time of day', seis: '6 am', mueve: 'Move the sun', dieciocho: '6 pm',
    leeHora: 'Time', leeAltura: 'Height of the sun', leeSombra: 'Your shadow',
    dosVeces: 'Twice a year', alturaDia: 'Height of the sun at noon, day by day',
    curva: 'Curve of the height of the sun at noon over the next twelve months. It touches 90 degrees on the two days without shadows.',
    globo: 'The globe seen from your meridian, with the point where the sun is directly overhead',
    mapaTitulo: 'The sun goes up and down the map',
    mapaTxt: 'At noon, the sun is directly above a single point of the Earth. In June that point reaches the Tropic of Cancer, and in December the Tropic of Capricorn. On the way there and back it passes over your home.',
    diaAnio: 'Day of the year', irDia: 'Go to a day', tuDia: 'Your day without shadows',
    porque: 'Why it happens',
    p1t: 'The zenith is what is above you', p1: 'It is the point of the sky straight above your head, 90° from the horizon. When the sun gets there, that is a zenith passage. The word comes from the Arabic <i>samt ar-ra’s</i>, “the way over the head”.',
    p2t: 'The shadow hides under your feet', p2: 'Almost always the sun passes a little to the north or to the south, and some shadow is left. Two days a year it goes right through the middle: for a few moments, neither you nor a pole casts a shadow.',
    p3t: 'You only see it between the tropics', p3: 'All of Colombia is in that belt. In Madrid, New York or Buenos Aires it never happens: there is always some shadow there, every day of the year.',
    llevar: 'Take it with you', llevarTxt: 'It is free, has no ads and works without internet. The Android one reminds you the night before and on the day.',
    apk: 'APK to install', exe: 'A single .exe file',
    iphone: 'On an iPhone, open this page in Safari, tap Share and then “Add to Home Screen”. It works like an app and also opens without a signal.',
    pie1: 'Made in Colombia by <a href="https://github.com/FilosofoCaucano">FilosofoCaucano</a>. <a href="https://github.com/FilosofoCaucano/cenit">Open source</a>, MIT license.',
    pie2: 'Position of the sun with the NOAA algorithm. Towns from <a href="https://www.geonames.org/">GeoNames</a> (CC BY 4.0) and coastlines from Natural Earth.',
    atras: 'Back to the departments', cerrar: 'Close', buscarTxt: 'Find your town', buscar: 'Find a town', ubicar: 'Use my location'
  },
  pt: {
    titulo: 'Cenit: o dia sem sombra na Colômbia',
    resumen: 'Duas vezes por ano o sol fica bem em cima de você e a sua sombra desaparece. Veja a data e a hora exatas em 280 municípios da Colômbia.',
    escena: 'Uma praça colonial com uma rosa dos ventos no chão. No centro, uma pessoa de chapéu e ruana; a sua sombra se move com o sol.',
    idioma: 'Idioma', tema: 'Alternar entre fundo claro e escuro', descargar: 'Baixar', cambiar: 'Trocar', compartir: 'Compartilhar',
    queDia: 'Que dia mostrar', hoy: 'Hoje', hora: 'Hora do dia', seis: '6h', mueve: 'Mova o sol', dieciocho: '18h',
    leeHora: 'Hora', leeAltura: 'Altura do sol', leeSombra: 'Sua sombra',
    dosVeces: 'Duas vezes por ano', alturaDia: 'Altura do sol ao meio-dia, dia a dia',
    curva: 'Curva da altura do sol ao meio-dia durante os próximos doze meses. Toca os 90 graus nos dois dias sem sombra.',
    globo: 'Globo terrestre visto do seu meridiano, com o ponto onde o sol cai a prumo',
    mapaTitulo: 'O sol sobe e desce pelo mapa',
    mapaTxt: 'Ao meio-dia, o sol cai a prumo sobre um único ponto da Terra. Em junho esse ponto chega ao trópico de Câncer e em dezembro ao de Capricórnio. Na ida e na volta ele passa pela sua casa.',
    diaAnio: 'Dia do ano', irDia: 'Ir para um dia', tuDia: 'Seu dia sem sombra',
    porque: 'Por que acontece',
    p1t: 'O zênite é o que está acima de você', p1: 'É o ponto do céu que fica bem acima da sua cabeça, a 90° do horizonte. Quando o sol chega ali, há passagem zenital. A palavra vem do árabe <i>samt ar-ra’s</i>, “o caminho sobre a cabeça”.',
    p2t: 'A sombra se esconde sob os seus pés', p2: 'Quase sempre o sol passa um pouco ao norte ou ao sul, e sobra alguma sombra. Dois dias por ano ele passa pelo centro exato: por alguns instantes, nem você nem um poste fazem sombra.',
    p3t: 'Só se vê entre os trópicos', p3: 'A Colômbia inteira está nessa faixa. Em Madri, Nova York ou Buenos Aires isso nunca acontece: lá sempre sobra sombra, todos os dias do ano.',
    llevar: 'Leve com você', llevarTxt: 'É grátis, não tem publicidade e funciona sem internet. A de Android avisa na noite anterior e no próprio dia.',
    apk: 'APK para instalar', exe: 'Um só arquivo .exe',
    iphone: 'No iPhone, abra esta página no Safari, toque em Compartilhar e depois em “Adicionar à Tela de Início”. Fica como um aplicativo e também abre sem sinal.',
    pie1: 'Feito na Colômbia por <a href="https://github.com/FilosofoCaucano">FilosofoCaucano</a>. <a href="https://github.com/FilosofoCaucano/cenit">Código aberto</a>, licença MIT.',
    pie2: 'Posição do sol com o algoritmo da NOAA. Municípios do <a href="https://www.geonames.org/">GeoNames</a> (CC BY 4.0) e linhas de costa do Natural Earth.',
    atras: 'Voltar aos departamentos', cerrar: 'Fechar', buscarTxt: 'Procure o seu município', buscar: 'Procurar município', ubicar: 'Usar a minha localização'
  }
};

var FRASES = {
  es: {
    meses: ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'],
    mesesLargo: ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'],
    semana: ['domingo', 'lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado'],
    rumbos: { norte: 'norte', noreste: 'noreste', este: 'este', sureste: 'sureste', sur: 'sur', suroeste: 'suroeste', oeste: 'oeste', noroeste: 'noroeste' },
    letras: { N: 'N', E: 'E', S: 'S', O: 'O' }, cenit: 'cenit', coma: ',', punto: '.',
    hora: function (h, m) { return (h % 12 || 12) + ':' + m + '\u00a0' + (h >= 12 ? 'p.\u00a0m.' : 'a.\u00a0m.'); },
    larga: function (d, mes) { return d + ' de ' + mes; },
    masDe: 'más de 20\u00a0m',
    horizonte: 'El sol está en el horizonte: todavía no hay sombra que medir.',
    sinSombra: 'Tu sombra desapareció: el sol está justo encima de tu cabeza.',
    igual: function (r) { return 'A 45°, tu sombra mide lo mismo que tú y apunta al ' + r + '.'; },
    apenas: function (p) { return 'Tu sombra es apenas el ' + p + '\u00a0% de tu altura. Ya casi.'; },
    veces: function (v, r) { return 'Tu sombra mide ' + v + ' veces tu altura y apunta al ' + r + '.'; },
    sal: '¡Sal a mirar tu sombra!', ahora: 'Es ahora', en: 'Tu sombra desaparece en',
    dia: ['día', 'días'], hor: ['hora', 'horas'], min: ['minuto', 'minutos'], seg: ['segundo', 'segundos'],
    faltan: function (t) { return 'Faltan ' + t; },
    cuando: function (s, f, h) { return 'El ' + s + ' ' + f + ' a las ' + h; },
    el: function (f) { return 'El ' + f; },
    anio: function (a, b, l) { return 'Entre el ' + a + ' y el ' + b + ', el sol del mediodía pasa al norte de ' + l + '. El resto del año pasa al sur. Tu sombra desaparece los dos días en que cambia de lado.'; },
    semanaAnio: function (s, a) { return s + ' de ' + a; },
    alNorte: 'al norte', alSur: 'al sur', encima: '90°, justo encima', nada: 'sin sombra',
    lineas: ['Trópico de Cáncer', 'Ecuador', 'Trópico de Capricornio'],
    sobre: function (l) { return 'El sol cae recto sobre ' + l + ': a mediodía no hay sombra.'; },
    lejos: function (km, n, l) { return 'El sol cae recto a ' + km + '\u00a0km al ' + (n ? 'norte' : 'sur') + ' de ' + l + '. A mediodía, las sombras apuntan al ' + (n ? 'sur' : 'norte') + '.'; },
    guardar: 'Guardar la fecha', avisado: 'Te vamos a avisar', avisame: 'Avísame el día antes',
    manana: 'Mañana desaparece tu sombra', mananaTxt: function (h, l) { return 'A las ' + h + ' en ' + l + ', el sol queda justo encima.'; },
    esHoy: 'Hoy desaparece tu sombra', esHoyTxt: function (h, l) { return 'A las ' + h + ' en ' + l + '. Sal unos minutos antes y mírala.'; },
    listo: 'Listo: te avisamos la noche anterior y el mismo día.', noAviso: 'No se pudo programar el aviso. Intenta otra vez.', quitado: 'Aviso quitado.',
    permite: 'Para avisarte, permite las notificaciones en los ajustes del teléfono.', noPermiso: 'No se pudo pedir el permiso de notificaciones.',
    evento: function (l) { return 'Día sin sombra en ' + l; }, eventoTxt: function (h) { return 'A las ' + h + ' el sol queda justo encima. Sal a ver cómo tu sombra desaparece.'; },
    alarma: function (h) { return 'Día sin sombra: ' + h; }, archivo: 'dia-sin-sombra-', abre: 'Abre el archivo descargado para guardar las dos fechas.',
    mensaje: function (l, f, h) { return 'En ' + l + ' tu sombra desaparece el ' + f + ' a las ' + h; }, copiado: 'Enlace copiado.',
    resultados: 'Resultados', donde: '¿Dónde estás?', capital: 'capital', noEsta: 'Ese municipio no está en la lista. Prueba con uno cercano: la fecha cambia muy poco.',
    buscando: 'Buscando dónde estás…', lejosCol: 'Estás lejos de Colombia. Elige un municipio de la lista.',
    cerca: function (l) { return 'Lo más cerca de ti en la lista: ' + l + '.'; }, noUbica: 'No pudimos ver tu ubicación. Elige tu municipio de la lista.',
    hoy: 'Hoy', enUnAnio: 'En un año'
  },
  en: {
    meses: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
    mesesLargo: ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'],
    semana: ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'],
    rumbos: { norte: 'north', noreste: 'northeast', este: 'east', sureste: 'southeast', sur: 'south', suroeste: 'southwest', oeste: 'west', noroeste: 'northwest' },
    letras: { N: 'N', E: 'E', S: 'S', O: 'W' }, cenit: 'zenith', coma: '.', punto: ',',
    hora: function (h, m) { return (h % 12 || 12) + ':' + m + '\u00a0' + (h >= 12 ? 'pm' : 'am'); },
    larga: function (d, mes) { return d + ' ' + mes; },
    masDe: 'over 20\u00a0m',
    horizonte: 'The sun is on the horizon: there is no shadow to measure yet.',
    sinSombra: 'Your shadow disappeared: the sun is right above your head.',
    igual: function (r) { return 'At 45°, your shadow is as long as you are tall and points ' + r + '.'; },
    apenas: function (p) { return 'Your shadow is only ' + p + '% of your height. Almost there.'; },
    veces: function (v, r) { return 'Your shadow is ' + v + ' times your height and points ' + r + '.'; },
    sal: 'Go out and look at your shadow!', ahora: 'It is now', en: 'Your shadow disappears in',
    dia: ['day', 'days'], hor: ['hour', 'hours'], min: ['minute', 'minutes'], seg: ['second', 'seconds'],
    faltan: function (t) { return t + ' to go'; },
    cuando: function (s, f, h) { return 'On ' + s + ' ' + f + ' at ' + h; },
    el: function (f) { return 'On ' + f; },
    anio: function (a, b, l) { return 'Between ' + a + ' and ' + b + ', the noon sun passes north of ' + l + '. The rest of the year it passes south. Your shadow disappears on the two days when it changes sides.'; },
    semanaAnio: function (s, a) { return s + ', ' + a; },
    alNorte: 'to the north', alSur: 'to the south', encima: '90°, right above', nada: 'no shadow',
    lineas: ['Tropic of Cancer', 'Equator', 'Tropic of Capricorn'],
    sobre: function (l) { return 'The sun is directly above ' + l + ': at noon there is no shadow.'; },
    lejos: function (km, n, l) { return 'The sun is directly above a point ' + km + '\u00a0km ' + (n ? 'north' : 'south') + ' of ' + l + '. At noon, shadows point ' + (n ? 'south' : 'north') + '.'; },
    guardar: 'Save the date', avisado: 'We will remind you', avisame: 'Remind me the day before',
    manana: 'Your shadow disappears tomorrow', mananaTxt: function (h, l) { return 'At ' + h + ' in ' + l + ', the sun will be right above.'; },
    esHoy: 'Your shadow disappears today', esHoyTxt: function (h, l) { return 'At ' + h + ' in ' + l + '. Go out a few minutes early and look at it.'; },
    listo: 'Done: we will remind you the night before and on the day.', noAviso: 'The reminder could not be set. Try again.', quitado: 'Reminder removed.',
    permite: 'To remind you, allow notifications in the settings of your phone.', noPermiso: 'The notification permission could not be requested.',
    evento: function (l) { return 'Day without shadows in ' + l; }, eventoTxt: function (h) { return 'At ' + h + ' the sun is right above. Go out and see how your shadow disappears.'; },
    alarma: function (h) { return 'Day without shadows: ' + h; }, archivo: 'day-without-shadows-', abre: 'Open the downloaded file to save both dates.',
    mensaje: function (l, f, h) { return 'In ' + l + ' your shadow disappears on ' + f + ' at ' + h + '.'; }, copiado: 'Link copied.',
    resultados: 'Results', donde: 'Where are you?', capital: 'capital', noEsta: 'That town is not on the list. Try one nearby: the date changes very little.',
    buscando: 'Finding where you are…', lejosCol: 'You are far from Colombia. Choose a town from the list.',
    cerca: function (l) { return 'The closest one on the list: ' + l + '.'; }, noUbica: 'We could not see your location. Choose your town from the list.',
    hoy: 'Today', enUnAnio: 'In a year'
  },
  pt: {
    meses: ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'],
    mesesLargo: ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro'],
    semana: ['domingo', 'segunda-feira', 'terça-feira', 'quarta-feira', 'quinta-feira', 'sexta-feira', 'sábado'],
    rumbos: { norte: 'norte', noreste: 'nordeste', este: 'leste', sureste: 'sudeste', sur: 'sul', suroeste: 'sudoeste', oeste: 'oeste', noroeste: 'noroeste' },
    letras: { N: 'N', E: 'L', S: 'S', O: 'O' }, cenit: 'zênite', coma: ',', punto: '.',
    hora: function (h, m) { return h + 'h' + m; },
    larga: function (d, mes) { return d + ' de ' + mes; },
    masDe: 'mais de 20\u00a0m',
    horizonte: 'O sol está no horizonte: ainda não há sombra para medir.',
    sinSombra: 'Sua sombra desapareceu: o sol está bem em cima da sua cabeça.',
    igual: function (r) { return 'A 45°, sua sombra mede o mesmo que você e aponta para o ' + r + '.'; },
    apenas: function (p) { return 'Sua sombra é só ' + p + '% da sua altura. Quase lá.'; },
    veces: function (v, r) { return 'Sua sombra mede ' + v + ' vezes a sua altura e aponta para o ' + r + '.'; },
    sal: 'Saia para ver a sua sombra!', ahora: 'É agora', en: 'Sua sombra desaparece em',
    dia: ['dia', 'dias'], hor: ['hora', 'horas'], min: ['minuto', 'minutos'], seg: ['segundo', 'segundos'],
    faltan: function (t) { return 'Faltam ' + t; },
    cuando: function (s, f, h) { return s.charAt(0).toUpperCase() + s.slice(1) + ', ' + f + ', às ' + h; },
    el: function (f) { return 'Em ' + f; },
    anio: function (a, b, l) { return 'Entre ' + a + ' e ' + b + ', o sol do meio-dia passa ao norte de ' + l + '. No resto do ano ele passa ao sul. Sua sombra desaparece nos dois dias em que ele muda de lado.'; },
    semanaAnio: function (s, a) { return s + ', ' + a; },
    alNorte: 'ao norte', alSur: 'ao sul', encima: '90°, bem em cima', nada: 'sem sombra',
    lineas: ['Trópico de Câncer', 'Equador', 'Trópico de Capricórnio'],
    sobre: function (l) { return 'O sol cai a prumo sobre ' + l + ': ao meio-dia não há sombra.'; },
    lejos: function (km, n, l) { return 'O sol cai a prumo ' + km + '\u00a0km ao ' + (n ? 'norte' : 'sul') + ' de ' + l + '. Ao meio-dia, as sombras apontam para o ' + (n ? 'sul' : 'norte') + '.'; },
    guardar: 'Salvar a data', avisado: 'Vamos avisar você', avisame: 'Avise-me um dia antes',
    manana: 'Amanhã a sua sombra desaparece', mananaTxt: function (h, l) { return 'Às ' + h + ' em ' + l + ', o sol fica bem em cima.'; },
    esHoy: 'Hoje a sua sombra desaparece', esHoyTxt: function (h, l) { return 'Às ' + h + ' em ' + l + '. Saia alguns minutos antes e olhe para ela.'; },
    listo: 'Pronto: avisamos na noite anterior e no próprio dia.', noAviso: 'Não foi possível programar o aviso. Tente outra vez.', quitado: 'Aviso removido.',
    permite: 'Para avisar você, permita as notificações nas configurações do celular.', noPermiso: 'Não foi possível pedir a permissão de notificações.',
    evento: function (l) { return 'Dia sem sombra em ' + l; }, eventoTxt: function (h) { return 'Às ' + h + ' o sol fica bem em cima. Saia para ver a sua sombra desaparecer.'; },
    alarma: function (h) { return 'Dia sem sombra: ' + h; }, archivo: 'dia-sem-sombra-', abre: 'Abra o arquivo baixado para salvar as duas datas.',
    mensaje: function (l, f, h) { return 'Em ' + l + ' a sua sombra desaparece em ' + f + ', às ' + h + '.'; }, copiado: 'Link copiado.',
    resultados: 'Resultados', donde: 'Onde você está?', capital: 'capital', noEsta: 'Esse município não está na lista. Tente um próximo: a data muda muito pouco.',
    buscando: 'Procurando onde você está…', lejosCol: 'Você está longe da Colômbia. Escolha um município da lista.',
    cerca: function (l) { return 'O mais perto de você na lista: ' + l + '.'; }, noUbica: 'Não conseguimos ver a sua localização. Escolha o seu município na lista.',
    hoy: 'Hoje', enUnAnio: 'Em um ano'
  }
};
var T = FRASES[IDIOMA];

/* data-t cambia el texto; data-t-aria y data-t-pista, la etiqueta para lectores
   de pantalla y la pista de un campo. Los textos salen de aquí arriba, nunca de
   lo que alguien escriba, así que innerHTML es seguro. */
(function () {
  document.documentElement.lang = IDIOMAS[IDIOMA];
  var fijo = FIJOS[IDIOMA];
  if (!fijo) return;
  document.title = fijo.titulo;
  document.querySelector('meta[name=description]').content = fijo.resumen;
  document.querySelectorAll('[data-t]').forEach(function (e) { e.innerHTML = fijo[e.getAttribute('data-t')]; });
  document.querySelectorAll('[data-t-aria]').forEach(function (e) { e.setAttribute('aria-label', fijo[e.getAttribute('data-t-aria')]); });
  document.querySelectorAll('[data-t-pista]').forEach(function (e) { e.placeholder = fijo[e.getAttribute('data-t-pista')]; });
})();
