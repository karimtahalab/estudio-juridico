// Motor v105: el huso horario «sin preguntar fila por fila» da exactamente lo mismo que preguntar cada vez.
// Compara tzOffMin_ (tabla de cambios de hora del año) con tzOffDe_ (una pregunta por instante) y serialAFecha_ con la cuenta de antes.
// Uso: node pruebas/motor_node/probar_tz_motor.js <carpeta con Código.gs y Facturacion.gs>
const cargar = require('./cargar.js'), G = require('./modelo_google.js');
const dir = process.argv[2];
let preguntas = 0;
const m = cargar(dir, { exporta: 'tzOffMin_, tzOffDe_, tzAnio_, serialAFecha_, TZ_MEMO_',
  sandbox: { Utilities: { formatDate: (d, tz, f) => { preguntas++; return G.formatDate(d, tz, f); }, getUuid: () => 'x' } } });
const out = [], ok = (c, t) => { out.push((c ? 'OK    ' : 'FALLA ') + t); };
const husos = ['America/Argentina/Mendoza', 'America/Argentina/Buenos_Aires', 'America/Los_Angeles', 'America/Santiago', 'Europe/Madrid', 'Australia/Lord_Howe', 'Asia/Kolkata', 'America/Sao_Paulo', 'Etc/UTC'];
let seed = 12345; const rnd = () => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff; };

// 1. Instantes al azar entre 2015 y 2035, y pegados a cada cambio de hora
husos.forEach(tz => {
  let mal = 0, n = 0, primero = '';
  const prueba = ms => { n++; const a = m.tzOffMin_(tz, ms), b = m.tzOffDe_(tz, ms); if (a !== b) { mal++; if (!primero) primero = new Date(ms).toISOString() + ' tabla ' + a + ' · pregunta ' + b; } };
  for (let i = 0; i < 4000; i++) prueba(Math.round(Date.UTC(2015, 0, 1) + rnd() * 20 * 365.25 * 86400000));
  let cambios = 0;
  for (let y = 2015; y <= 2035; y++) {
    const T = m.tzAnio_(tz, y);
    cambios += T.c.length;
    T.c.forEach(c => { [-3600001, -1001, -1000, -1, 0, 1, 999, 1000, 3599999, 3600000].forEach(d => prueba(c + d)); });
    [T.a, T.a + 1, T.b - 1, T.b].forEach(prueba);
  }
  ok(!mal, tz + ': ' + n + ' instantes, ' + cambios + ' cambios de hora entre 2015 y 2035' + (mal ? ' · ' + mal + ' DISTINTOS (' + primero + ')' : ' · todos iguales'));
});

// 2. Fuera de 2000–2100 (celdas de solo hora, años mal escritos): se pregunta directo
ok([Date.UTC(1899, 11, 30, 14, 30), Date.UTC(1999, 11, 31, 23, 59, 59), Date.UTC(2100, 0, 1), -1, 0].every(ms => husos.every(tz => m.tzOffMin_(tz, ms) === m.tzOffDe_(tz, ms))), 'Fechas fuera de 2000–2100: igual que preguntar');

// 3. serialAFecha_ = la cuenta de antes (aFecha de repLeerTodo_)
const antes = (v, tz) => { const ms = Math.round((v - 25569) * 86400000); const z = G.formatDate(new Date(ms), tz, 'Z'), off = (z.charAt(0) === '-' ? -1 : 1) * (Number(z.substr(1, 2)) * 60 + Number(z.substr(3, 2))); return new Date(ms - off * 60000); };
let malS = 0, nS = 0;
husos.forEach(tz => { for (let i = 0; i < 3000; i++) { const v = 42000 + rnd() * 6000; nS++; if (m.serialAFecha_(v, tz).getTime() !== antes(v, tz).getTime()) malS++; } });
ok(!malS, 'Número de serie → fecha: ' + nS + ' valores en ' + husos.length + ' husos, ' + (malS ? malS + ' DISTINTOS' : 'todos iguales a la cuenta de antes'));
// … y, para fechas sin hora, es el instante de verdad (medianoche de esa planilla), también el día que cambia la hora
let malV = 0, nV = 0;
// (los husos de las planillas del estudio: Mendoza y Los Ángeles; Madrid, de yapa. Donde la hora cambia justo a medianoche, como en Chile, ese día no existe la medianoche)
['America/Argentina/Mendoza', 'America/Argentina/Buenos_Aires', 'America/Los_Angeles', 'Europe/Madrid'].forEach(tz => { for (let d = 45000; d < 47200; d++) { nV++; if (m.serialAFecha_(d, tz).getTime() !== G.serialAInstante(d, tz)) malV++; } });
ok(!malV, 'Fechas sin hora (' + nV + ' días seguidos en 4 husos): ' + (malV ? malV + ' no caen en la medianoche de la planilla' : 'todas caen en la medianoche de la planilla'));

// 4. Cuántas preguntas ahorra: 20.000 filas de dos años
preguntas = 0; Object.keys(m.TZ_MEMO_).forEach(k => delete m.TZ_MEMO_[k]);
for (let i = 0; i < 20000; i++) m.serialAFecha_(45700 + rnd() * 700, 'America/Argentina/Mendoza');
const pA = preguntas; preguntas = 0;
for (let i = 0; i < 20000; i++) m.serialAFecha_(45700 + rnd() * 700, 'America/Los_Angeles');
ok(pA < 200 && preguntas < 400, '20.000 filas: ' + pA + ' preguntas en el huso de Mendoza y ' + preguntas + ' en el de Los Ángeles (antes, 20.000 cada una)');

console.log(out.join('\n'));
if (out.some(x => x.indexOf('FALLA') === 0)) process.exit(1);
