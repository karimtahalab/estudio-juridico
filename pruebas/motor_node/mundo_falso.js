// Un «mundo» de mentira para correr el motor entero en Node: planillas contables de las tres ramas, planillas de leads con HISTORIAL,
// la planilla principal (TURNOS, AGENDADOS) y la de la contadora. Las mismas celdas se leen por SpreadsheetApp y por la API (modelo_google.js).
// Todo inventado: los clientes se llaman Alma, Bruno, Rita, Cora… y los nombres del equipo salen de la configuración del motor.
const crypto = require('crypto');
const cargar = require('./cargar.js'), G = require('./modelo_google.js');
const { N, T, P, FECHA, FORM } = G;
const pad = n => ('0' + n).slice(-2);
const MESES = ['ENERO', 'FEBRERO', 'MARZO', 'ABRIL', 'MAYO', 'JUNIO', 'JULIO', 'AGOSTO', 'SEPTIEMBRE', 'OCTUBRE', 'NOVIEMBRE', 'DICIEMBRE'];
const CLI = ['Alma Prueba', 'Bruno Prueba', 'Rita Prueba', 'Cora Prueba', 'Dora Prueba', 'Elio Prueba', 'Fina Prueba', 'Gil Prueba', 'Hugo Prueba', 'Inés Prueba'];

// Fecha del mes en curso (o de k meses atrás), día d: 'yyyy-MM-dd'
function ymd(k, d, hoy) { const x = new Date(hoy.getFullYear(), hoy.getMonth() - k, d); return x.getFullYear() + '-' + pad(x.getMonth() + 1) + '-' + pad(x.getDate()); }

// Pone una tabla: encabezados en (fila, col0) y filas debajo. listas: { título: [opciones] | 'Hoja!A1:A9' }. formulas: títulos con fórmula que da vacío hasta `hasta`
function tabla(H, fila, col0, titulos, filas, o) {
  o = o || {};
  H.fila(fila, col0, titulos.map(t => T(t)));
  filas.forEach((f, i) => H.fila(fila + 1 + i, col0, f));
  const hasta = fila + (o.hasta || 40);
  (o.formulas || []).forEach(t => { const c = col0 + titulos.indexOf(t); for (let r = fila + 1; r <= hasta; r++) if (!H.cel(r, c)) H.pon(r, c, FORM()); });
  Object.keys(o.listas || {}).forEach(t => {
    const c = col0 + titulos.indexOf(t), val = Array.isArray(o.listas[t]) ? { lista: o.listas[t] } : { rango: o.listas[t] };
    for (let r = fila + 1; r <= hasta; r++) { const cel = H.cel(r, c) || { v: '', d: '' }; cel.val = val; H.pon(r, c, cel); }
  });
  return H;
}

function armarMundo(CFG, FC, opciones) {
  opciones = opciones || {};
  const hoy = opciones.hoy || new Date();
  const planillas = {};
  const TZ_AR = 'America/Argentina/Mendoza', TZ_LA = 'America/Los_Angeles';
  const quienes = r => { const o = []; FC.hojas.forEach(h => { if (h.ramas.indexOf(r) !== -1 && o.indexOf(h.nombre) === -1) o.push(h.nombre); }); return o; };
  const alias = CFG.FIN2_ALIAS || {}, enPl = n => (alias[n] && alias[n][0]) || n;

  // ---------- Planillas contables de ART y Laboral (misma forma) ----------
  ['ART', 'LABORAL'].forEach((r, nr) => {
    const c = CFG.FIN2[r], hs = [], socios = quienes(r).slice(0, 4).map(enPl), k = nr + 1;
    const cfgH = G.crearHoja('Config');
    socios.concat(['Otro']).forEach((s, i) => cfgH.pon(2 + i, 2, T(s)));
    ['Accidente de trabajo', 'Enfermedad profesional', 'In itinere'].forEach((s, i) => cfgH.pon(2 + i, 4, T(s)));
    hs.push(cfgH);
    // Clientes
    const cc = c.clientes.cols, tCli = ['N°', cc.fecha, 'Mes', cc.nombre, cc.tipo, cc.lesion, cc.atiende, cc.edad, cc.salario, cc.notas];
    hs.push(tabla(G.crearHoja(c.clientes.hoja), 6, 2, tCli, [
      [N(1), FECHA(ymd(1, 4, hoy)), T('mes'), T(CLI[0]), T('Accidente de trabajo'), T('Esguince'), T(socios[0]), N(34), P(850000 * k), T('')],
      [N(2), FECHA(ymd(1, 19, hoy)), T('mes'), T(CLI[1]), T('In itinere'), T('Fractura'), T(socios[1]), N(51), null, T('Cargado por la app')],
      [N(3), FECHA(ymd(0, 1, hoy)), T('mes'), T(CLI[2]), null, null, T('Otro'), null, T('$ 700.000'), T('Cargado por la app · atendió alguien')],
      [N(4), T(ymd(0, 1, hoy).split('-').reverse().join('/')), T('mes'), T(CLI[3]), T('Enfermedad profesional'), null, T(socios[0]), T('45'), P(0), null], // fecha escrita como texto
      [null, null, null, null, null, T('una nota suelta sin cliente'), null, null, null, null]
    ], { formulas: ['N°', 'Mes'], listas: { [cc.tipo]: 'Config!D2:D9', [cc.atiende]: "'Config'!$B$2:$B$9" } }));
    // Proyectado (acuerdos), con los meses y un resumen suelto a la derecha
    const ca = c.acuerdos.cols, la = c.acuerdos.leer;
    const tPro = [ca.caso, ca.fecha, ca.mes, ca.total, ca.parteCliente, ca.parteArt, ca.cuotas, ca.mes1, ca.cobra, la.cobroCliente, la.cobroArt, la.debido, la.estado, la.atrasado, la.caido, ca.notas].concat(MESES.map(m => m.charAt(0) + m.slice(1).toLowerCase()));
    const cuotas = (m1, n, monto) => MESES.map((m, i) => (i >= m1 && i < m1 + n) ? P(monto) : null);
    const pro = tabla(G.crearHoja(c.acuerdos.hoja), 8, 4, tPro, [
      [T(CLI[0]), FECHA(ymd(2, 10, hoy)), T('mes'), P(2400000 * k), P(1200000 * k), P(1200000 * k), N(3), T(MESES[(hoy.getMonth() + 11) % 12].toLowerCase()), T(socios[0]), P(400000), P(0), P(800000), T('Al día'), P(0), T('No'), T('Homologado $6.000.000 · Aceptado · expte 123/26')].concat(cuotas((hoy.getMonth() + 11) % 12, 3, 800000 * k)),
      [T(CLI[1]), FECHA(ymd(1, 2, hoy)), T('mes'), P(900000), P(450000), P(450000), N(1), T(MESES[hoy.getMonth()].toLowerCase()), T(socios[1]), P(0), P(0), P(900000), T('Atrasado'), P(900000), T(''), T('')].concat(cuotas(hoy.getMonth(), 1, 900000)),
      [T(CLI[4]), null, T(MESES[hoy.getMonth()].toLowerCase()), P(500000), P(500000), P(0), N(2), T(''), T(socios[0]), N(0, ''), null, P(0), T(''), null, T('Sí'), null].concat(cuotas(0, 0, 0)),
      [T(CLI[5]), FECHA(ymd(0, 1, hoy), '10:30:00'), T('mes'), T('1.250.000,50'), P(625000), P(625000), T('2'), T(''), T(''), null, null, null, null, null, null, T('cobro aprox. 15/01/2027')].concat(cuotas(0, 0, 0))
    ], { formulas: [ca.mes, la.debido], listas: { [ca.cobra]: 'Config!B2:B9' } });
    pro.pon(8, 4 + tPro.length + 1, T('RESUMEN')); pro.pon(9, 4 + tPro.length + 1, P(123456)); // después de una columna vacía: no es parte de la tabla
    hs.push(pro);
    // Cobros
    const co = c.cobros.cols, tCob = ['N°', co.fecha, 'Mes', co.caso, co.paga, co.medio, co.entro, co.detalle, co.monto];
    hs.push(tabla(G.crearHoja(c.cobros.hoja), 5, 2, tCob, [
      [N(1), FECHA(ymd(1, 6, hoy)), T('mes'), T(CLI[0]), T('Cliente'), T('Transferencia'), T(socios[0]), T('cuota 1'), P(400000 * k)],
      [N(2), FECHA(ymd(1, 28, hoy)), T('mes'), T(CLI[0]), T('ART'), T('Transferencia'), T(socios[1]), T(''), P(350000.5, '$ 350.000,50')],
      [N(3), FECHA(ymd(0, 1, hoy)), T('mes'), T(CLI[1]), T('Cliente'), T('Efectivo'), T('Efectivo'), null, T('$ 120.000')], // monto escrito como texto
      [N(4), FECHA(ymd(0, 1, hoy), '18:45:10'), T('mes'), T(CLI[3]), T('Cliente'), null, T(socios[0]), T('con hora'), P(99999.99, '$ 100.000')]
    ], { formulas: ['N°', 'Mes'], listas: { [co.paga]: ['Cliente', 'ART'], [co.medio]: ['Transferencia', 'Efectivo', 'Cheque'], [co.entro]: socios.concat(['Efectivo']) } }));
    // Facturación (Laboral, en una de las pruebas, no la tiene)
    if (!(opciones.sinFacturacion && opciones.sinFacturacion.indexOf(r) !== -1)) {
      const cf = c.facturas.cols, tFac = ['N°', cf.fecha, 'Mes', cf.caso, cf.expte, cf.a, cf.quien, cf.notas, cf.monto];
      hs.push(tabla(G.crearHoja(c.facturas.hoja), 8, 2, tFac, [
        [N(1), FECHA(ymd(1, 12, hoy)), T('mes'), T(CLI[0]), T('123/26'), T('Aseguradora de prueba'), T(enPl(quienes(r)[0])), T(''), P(1200000 * k)],
        [N(2), FECHA(ymd(0, 1, hoy)), T('mes'), T(CLI[1]), null, T('Aseguradora de prueba'), T(enPl(quienes(r)[1])), T('Anotó alguien desde la app'), P(450000)],
        [N(3), FECHA(ymd(0, 1, hoy)), T('mes'), T(CLI[2]), null, null, T(enPl(quienes(r)[0])), null, null] // sin monto: no cuenta
      ], { formulas: ['N°', 'Mes'], listas: { [cf.quien]: quienes(r).map(enPl) } }));
    }
    // Gastos
    const cg = c.gastos.cols, tGas = [cg.fecha, cg.categoria, cg.reparto, cg.pago, cg.detalle, cg.monto, c.gastos.leer.propio];
    hs.push(tabla(G.crearHoja(c.gastos.hoja), 5, 2, tGas, [
      [FECHA(ymd(1, 3, hoy)), T('Publicidad'), T(c.repartos.solo), T(socios[0]), T('Meta'), P(300000), P(300000)],
      [FECHA(ymd(1, 15, hoy)), T('Sueldos'), T(c.repartos.i40), T(socios[1]), T('intakers #C1A2B3'), P(1000000), P(r === 'ART' ? 400000 : 200000)],
      [FECHA(ymd(0, 1, hoy)), T('Varios'), T(c.repartos.solo), T(socios[0]), null, P(55000), T('')] // sin «Monto de la rama»: vale el total
    ], { listas: { [cg.categoria]: ['Publicidad', 'Sueldos', 'Varios'], [cg.reparto]: Object.keys(c.repartos).map(x => c.repartos[x]), [cg.pago]: 'Config!B2:B9' } }));
    // Caja (tenedores) con créditos y movimientos con otras ramas
    const caja = G.crearHoja(c.caja.hoja);
    caja.pon(2, 2, T('CAJA ' + r));
    caja.fila(4, 2, ['TENEDOR', 'COBROS', 'GASTOS', 'RETIROS', 'SALDO TEÓRICO', 'ARQUEO', 'DIFERENCIA'].map(T));
    socios.slice(0, 3).forEach((s, i) => caja.fila(5 + i, 2, [T(s), P(1000000 * (i + 1)), P(200000 * i), P(50000), P(750000 * (i + 1) * k), i ? null : P(750000 * k), i ? null : P(0, '–')]));
    caja.fila(8, 2, [T('Efectivo (caja chica)'), P(120000), P(0), P(0), P(120000), P(118000), P(-2000, '($2.000)')]);
    caja.fila(9, 2, [T('Otro'), P(0), P(0), P(0), P(0, '$ 0')]);
    caja.fila(10, 2, [T('TOTAL EN MANO'), null, null, null, P(4620000 * k)]);
    caja.pon(13, 2, T('CRÉDITOS Y DEUDAS CON OTRAS RAMAS')); caja.fila(14, 2, [T('Concepto'), T('Saldo')]);
    caja.fila(15, 2, [T('Nos debe Tránsito'), P(150000)]); caja.fila(16, 2, [T('Le debemos a ' + (r === 'ART' ? 'Laboral' : 'ART')), P(-80000, '($80.000)')]); caja.fila(17, 2, [T('SUBTOTAL'), P(70000)]);
    caja.fila(19, 2, [T('TOTAL EN CAJA'), P(4690000 * k)]);
    const ce = c.entreRamas.cols;
    caja.pon(22, 2, T('MOVIMIENTOS CON OTRAS RAMAS'));
    tabla(caja, 23, 2, [ce.fecha, ce.rama, ce.concepto, ce.monto], [[FECHA(ymd(1, 15, hoy)), T('Tránsito'), T('intakers #C1A2B3'), P(150000)], [FECHA(ymd(0, 1, hoy)), T(r === 'ART' ? 'Laboral' : 'ART'), T('community'), P(-80000, '($80.000)')]]);
    hs.push(caja);
    // Honorarios, con el registro de retiros bien abajo
    const cr = c.retiros.cols, hon = G.crearHoja(c.retiros.hoja);
    hon.pon(2, 2, T('HONORARIOS')); hon.fila(4, 2, [T('Socio'), T('%'), T('Le toca')]); socios.slice(0, 2).forEach((s, i) => hon.fila(5 + i, 2, [T(s), N(0.5, '50%'), P(900000)]));
    hon.pon(43, 2, T('REGISTRO DE RETIROS'));
    tabla(hon, 45, 2, [cr.fecha, c.retiros.leer.mesRep, cr.socio, cr.sale, cr.detalle, cr.monto], [
      [FECHA(ymd(1, 20, hoy)), T('mes'), T(socios[0]), T(socios[0]), T('retiro'), P(50000)], [FECHA(ymd(0, 1, hoy)), FECHA(ymd(0, 1, hoy)), T(socios[1]), T('Efectivo'), null, P(30000)] // «Mes» como fecha: se usa lo que se ve
    ], { listas: { [cr.socio]: socios.slice(0, 3), [cr.sale]: socios.slice(0, 3).concat(['Efectivo']) } });
    hs.push(hon);
    // Dólares (ART sí; Laboral no tiene la pestaña)
    if (r === 'ART') {
      const us = G.crearHoja('💵 Dólares');
      us.fila(1, 1, ['Quién', 'Dólares', 'Pesos', 'Fecha', 'Cargó', 'Nota'].map(T));
      us.fila(2, 1, [T(socios[0]), N(1500, 'US$ 1.500'), P(2100000), FECHA(ymd(0, 1, hoy), '09:15:00'), T('alguien'), T('en la caja fuerte')]);
      us.fila(3, 1, [T(socios[2]), T('200'), T('$ 280.000'), T('30/11/2026'), T(''), null]);
      hs.push(us);
    }
    hs.push(G.crearHoja('Tablero')); // una pestaña que la app no usa
    planillas[c.ss] = G.crearPlanilla(c.ss, TZ_AR, hs);
  });

  // ---------- Planilla contable de Tránsito (en el huso de Los Ángeles) ----------
  (function () {
    const c = CFG.FIN2.TRANSITO, hs = [], gente = quienes('TRANSITO'), socios = gente.slice(0, 3), otros = gente.slice(3).concat(['Dora Prueba']);
    const cuentas = socios.concat(otros, ['Caja fuerte']);
    const co = c.cobros.cols;
    hs.push(tabla(G.crearHoja(c.cobros.hoja), 9, 2, ['N°', co.fecha, co.entro, co.caso, co.detalle, co.monto], [
      [N(1), FECHA(ymd(1, 5, hoy)), T(socios[0]), T(CLI[6]), T('honorarios'), P(2000000)],
      [N(2), FECHA(ymd(1, 30, hoy), '23:30:00'), T(otros[0]), T(CLI[7]), null, P(1500000)], // 23:30 en Los Ángeles: en Mendoza ya es el día siguiente
      [N(3), FECHA(ymd(0, 1, hoy)), T('Dora Prueba'), T(CLI[8]), T(''), P(800000)],
      [N(4), FECHA(ymd(0, 1, hoy)), T('Caja fuerte'), T(CLI[9]), T('efectivo'), P(100000)]
    ], { formulas: ['N°'], listas: { [co.entro]: cuentas } }));
    const cg = c.gastos.cols;
    hs.push(tabla(G.crearHoja(c.gastos.hoja), 9, 2, ['N°', cg.fecha, cg.pago, cg.categoria, cg.detalle, cg.monto], [
      [N(1), FECHA(ymd(1, 8, hoy)), T(socios[1]), T('Publicidad'), T('Meta'), P(600000)], [N(2), FECHA(ymd(0, 1, hoy)), T('Caja fuerte'), T('Varios'), null, P(20000)]
    ], { formulas: ['N°'], listas: { [cg.pago]: cuentas, [cg.categoria]: ['Publicidad', 'Sueldos', 'Varios'] } }));
    const cf = c.facturas.cols;
    hs.push(tabla(G.crearHoja(c.facturas.hoja), 8, 2, ['N°', cf.fecha, 'Mes', cf.caso, cf.expte, cf.a, cf.quien, cf.notas, cf.monto], [
      [N(1), FECHA(ymd(1, 9, hoy)), T('mes'), T(CLI[6]), null, T('Seguros de prueba'), T(gente[3] || gente[0]), T(''), P(1800000)],
      [N(2), FECHA(ymd(0, 1, hoy)), T('mes'), T(CLI[8]), T('44/26'), T('Seguros de prueba'), T(gente[0]), T('nota'), P(750000)]
    ], { formulas: ['N°', 'Mes'], listas: { [cf.quien]: gente } }));
    // Balance entre socios
    const bal = G.crearHoja(c.caja.hoja);
    bal.pon(2, 2, T('⚖ BALANCE ENTRE SOCIOS')); bal.pon(4, 2, T('Texto de ayuda'));
    const cab = cuentas.concat(['TOTAL']);
    bal.fila(6, 2, [T('')].concat(cab.map(T)));
    const esSocio = i => i < socios.length, fila = (r0, lab, f) => bal.fila(r0, 2, [T(lab)].concat(cab.map((n, i) => f(n, i))));
    fila(7, '% Participación', (n, i) => esSocio(i) ? N(1 / 3, '33,33%') : (n === 'TOTAL' ? N(1, '100%') : T('—')));
    fila(8, 'Saldo inicial', (n, i) => P(0));
    fila(9, 'Ingresos cobrados (acumulado)', (n, i) => P(n === 'TOTAL' ? 4400000 : [2000000, 0, 0, 1500000, 0, 0, 800000, 100000][i] || 0));
    fila(10, 'Gastos pagados (acumulado)', (n, i) => P(n === 'TOTAL' ? 620000 : [0, 600000, 0, 0, 0, 0, 0, 20000][i] || 0));
    fila(11, '💰 Saldo actual en su cuenta', (n, i) => { const v = n === 'TOTAL' ? 3780000 : ([2000000, -600000, 0, 1500000, 0, 0, 800000, 80000][i] || 0); return P(v, v < 0 ? '($' + Math.abs(v).toLocaleString('es-AR') + ')' : undefined); });
    bal.pon(13, 2, T('REPARTO'));
    fila(14, 'Saldo que debería tener', (n, i) => esSocio(i) ? P(1260000) : (n === 'TOTAL' ? P(3780000) : T('No se reparte')));
    fila(15, 'Diferencia', (n, i) => esSocio(i) ? P([740000, -1860000, -1260000][i], [undefined, '($1.860.000)', '($1.260.000)'][i]) : null);
    fila(16, 'Estado', (n, i) => esSocio(i) ? T(['Tiene de más', 'Le falta', 'Le falta'][i]) : null);
    bal.pon(19, 2, T('DEUDAS Y CRÉDITOS CON OTRAS RAMAS')); bal.fila(20, 2, ['Concepto', 'Tipo', 'Detalle'].map(T));
    bal.fila(21, 2, [T('ART'), T('Nos deben'), T('intakers')]); bal.pon(21, 2 + cab.length, P(150000));
    bal.fila(22, 2, [T('Laboral'), T('Debemos'), T('')]); bal.pon(22, 2 + cab.length, P(90000));
    bal.fila(24, 2, [T('PATRIMONIO NETO')]); bal.pon(24, 2 + cab.length, P(3840000));
    hs.push(bal);
    const cr = c.retiros.cols;
    hs.push(tabla(G.crearHoja(c.retiros.hoja), 9, 2, ['N°', cr.fecha, 'Mes', cr.socio, cr.sale, cr.detalle, cr.monto], [[N(1), FECHA(ymd(0, 1, hoy)), T('mes'), T(socios[0]), T(otros[0]), T('retiro'), P(250000)]], { formulas: ['N°', 'Mes'], listas: { [cr.socio]: socios, [cr.sale]: cuentas } }));
    const ce = c.entreRamas.cols;
    hs.push(tabla(G.crearHoja(c.entreRamas.hoja), 9, 2, ['N°', ce.fecha, ce.rama, ce.concepto, ce.cuenta, ce.detalle, ce.monto], [[N(1), FECHA(ymd(1, 15, hoy)), T('ART'), T('intakers'), T(socios[0]), null, P(-150000, '($150.000)')]]));
    const us = G.crearHoja('💵 Dólares');
    us.fila(1, 1, ['Quién', 'Dólares', 'Pesos', 'Fecha', 'Cargó', 'Nota'].map(T));
    us.fila(2, 1, [T(otros[0]), N(900, 'US$ 900'), P(1260000), FECHA(ymd(0, 1, hoy), '22:10:00'), T('alguien'), null]);
    hs.push(us);
    hs.push(G.crearHoja('⚙ Config'));
    planillas[c.ss] = G.crearPlanilla(c.ss, TZ_LA, hs);
  })();

  // ---------- Planillas de leads: pestañas del mes y HISTORIAL ----------
  CFG.FUENTES.forEach((f, nf) => {
    const hs = [], tit = ['ID', 'Fase', 'Nombre', 'Email', 'Teléfono', 'Abogada', 'Fecha consulta', 'Hora', 'Consulta interna', 'Tipo de Siniestro', 'Intaker', 'Rama'];
    const abog = (CFG.ABOGADAS || []).filter(a => (CFG.RAMAS_POR_PERSONA[a] || []).indexOf(f.rama) !== -1);
    const hist = G.crearHoja(CFG.HISTORIAL_SHEET);
    hist.fila(1, 1, CFG.HISTORIAL_HEADERS.concat(['App']).map(T));
    let hf = 2;
    const ev = (k, d, hms, pest, fila, email, nombre, fase, prev, app) => { hist.fila(hf++, 1, [FECHA(ymd(k, d, hoy), hms), T(pest), N(fila), T(email), T(nombre), T(fase), T(prev), null, null, null, null, T('x'), app ? T('app') : null]); };
    for (let k = 3; k >= 0; k--) {
      const mes = MESES[new Date(hoy.getFullYear(), hoy.getMonth() - k, 1).getMonth()], H = G.crearHoja(mes);
      H.fila(1, 1, tit.map(T));
      const cuantos = 4;
      for (let i = 0; i < cuantos; i++) {
        const nom = CLI[(nf * 3 + k + i) % CLI.length], mail = ('p' + nf + k + i + '@prueba.test'), fila = 2 + i;
        const firmo = i === 0, fase = firmo ? 'Caso en proceso' : (i === 1 ? 'Consulta agendada' : (i === 2 ? 'No show' : 'BC'));
        H.fila(fila, 1, [T('L' + nf + k + i), T(fase), T(nom), T(mail), T('26150000' + nf + i), T(abog[i % Math.max(1, abog.length)] || ''), T(i < 3 ? ymd(k, 20, hoy).split('-').reverse().join('/') : ''), T(i < 3 ? '10:30' : ''),
          T(i === 3 && k === 0 ? pad(new Date(hoy.getFullYear(), hoy.getMonth(), 1).getDate()) + '/' + pad(hoy.getMonth() + 1) + '/' + hoy.getFullYear() + ' 09:40 · Llamada → ' + (abog[0] || 'alguien') + ' · Pendiente' : ''), T('Accidente de trabajo'), T('x'), T(f.rama)]);
        ev(k, 1, '09:00:00', mes, fila, mail, nom, i === 3 ? 'BC' : 'Consulta agendada', '', false);
        if (firmo) ev(k, 1, '11:20:00', mes, fila, mail, nom, 'Caso en proceso', 'Consulta agendada', true);
        if (i === 2) ev(k, 1, '12:00:00', mes, fila, mail, nom, 'No show', 'Consulta agendada', true);
      }
      hs.push(H);
    }
    hist.fila(hf++, 1, [T(pad(1) + '/' + pad(hoy.getMonth() + 1) + '/' + hoy.getFullYear() + ' 08:15:00'), T(MESES[hoy.getMonth()]), N(4), T('p' + nf + '02@prueba.test'), T('Con fecha de texto'), T('Llamada pendiente'), T(''), null, null, null, null, T('x')]); // fecha como texto
    hs.push(hist);
    const carga = G.crearHoja('CARGA SEMANAL');
    carga.fila(1, 1, [T('CARGA SEMANAL')]); carga.fila(2, 1, ['Semana', 'A', 'B', 'C', 'D', 'E', 'F', 'G'].map(T));
    carga.fila(3, 1, [FECHA(ymd(0, 1, hoy)), N(10), N(4), N(3), N(1), N(2), N(0), T('nota')]);
    hs.push(carga);
    planillas[f.ss] = G.crearPlanilla(f.ss, nf === 2 ? TZ_LA : TZ_AR, hs);
  });

  // ---------- Planilla principal: cierres de turno y turnos dados ----------
  (function () {
    const hs = [], tur = G.crearHoja('TURNOS'), age = G.crearHoja('AGENDADOS');
    tur.fila(1, 1, ['Cerrado el', 'Quién', 'Desde', 'Hasta', 'Reporte'].map(T));
    const int = CFG.EQUIPO.filter(e => e.rol === 'intaker').map(e => e.nombre);
    for (let i = 0; i < 45; i++) { const d = ymd(0, 1 - 45 + i, hoy); tur.fila(2 + i, 1, [T(d + ' 15:00:00'), T(int[i % int.length]), T(d + ' 09:00:00'), T(d + ' 15:00:00'), T('{}')]); }
    age.fila(1, 1, ['Cuándo', 'Quién', 'Rama', 'Pestaña', 'Fila', 'Email', 'Nombre', 'Fase', 'Turno', 'Qué fue'].map(T));
    age.fila(2, 1, [T(ymd(0, 1, hoy) + ' 10:05:00'), T(int[0]), T('ART'), T(MESES[hoy.getMonth()]), T('3'), T('p001@prueba.test'), T(CLI[1]), T('Reagenda'), T('05/12 10:30'), T('reagenda')]);
    hs.push(tur, age);
    if (!opciones.sinAgendados) planillas[CFG.SPREADSHEET_ID] = G.crearPlanilla(CFG.SPREADSHEET_ID, TZ_AR, hs);
    else planillas[CFG.SPREADSHEET_ID] = G.crearPlanilla(CFG.SPREADSHEET_ID, TZ_AR, [tur]);
  })();

  // ---------- Planilla de la contadora (inventada, con la forma de la real) ----------
  (function () {
    const L = require('./planilla_contadora_falsa.js')({ FACT_ARCA_: opciones.FACT_ARCA_, FACT_CFG_: FC }, 'normal').L, hs = [];
    Object.keys(L).forEach(n => { const H = G.crearHoja(n); L[n].forEach((row, i) => H.fila(i + 1, 1, row.map(v => v === '' ? null : (typeof v === 'number' ? N(v) : T(v))))); hs.push(H); });
    planillas[FC.ss] = G.crearPlanilla(FC.ss, TZ_AR, hs);
  })();
  return planillas;
}

// Un «mundo»: las planillas más lo que Google guarda entre un pedido y otro (caché y propiedades) y la cuenta de lo que se le pidió.
function nuevoMundo(CFG, FC, opciones) {
  return { planillas: armarMundo(CFG, FC, opciones), cache: {}, props: {}, estado: { pedidos: 0, urls: [], idas: 0, abiertas: [], caida: false, caidaDe: {}, rompe: false } };
}
// Cada pedido a la app es una ejecución nueva del motor (las variables arrancan de cero); la caché y las propiedades quedan.
// ejecutar(dir, mundo, f) → carga el motor de esa carpeta contra el mundo y corre f(m). Devuelve lo que devuelva f.
function ejecutar(dir, mundo, f, o) {
  o = o || {};
  const E = mundo.estado, mem = mundo.cache, props = mundo.props, planillas = mundo.planillas;
  const cache = { get: k => (k in mem ? mem[k] : null), getAll: ks => { const r = {}; ks.forEach(k => { if (k in mem) r[k] = mem[k]; }); return r; },
    put: (k, v) => { mem[k] = String(v); }, putAll: x => { Object.keys(x).forEach(k => { mem[k] = String(x[k]); }); }, remove: k => { delete mem[k]; }, removeAll: ks => { ks.forEach(k => { delete mem[k]; }); } };
  const sandbox = {
    console: { log: console.log, error: console.error, warn: t => { (E.avisos = E.avisos || []).push(String(t)); } }, // los avisos del motor se guardan, no se imprimen
    Utilities: {
      formatDate: G.formatDate, getUuid: () => crypto.randomUUID(),
      DigestAlgorithm: { MD5: 'md5', SHA_256: 'sha256' }, Charset: { UTF_8: 'utf8' },
      computeDigest: (alg, txt) => Array.from(crypto.createHash(alg).update(String(txt), 'utf8').digest()).map(b => (b > 127 ? b - 256 : b)),
      base64Encode: bytes => Buffer.from(bytes.map(b => (b + 256) % 256)).toString('base64')
    },
    CacheService: { getScriptCache: () => cache },
    SpreadsheetApp: { openById: id => { if (!planillas[id]) throw new Error('No existe la planilla ' + id); E.abiertas.push(id); return G.caraPlanilla(planillas[id]); }, flush: () => {},
      DataValidationCriteria: { VALUE_IN_LIST: 'LISTA', VALUE_IN_RANGE: 'RANGO' } },
    ScriptApp: { getOAuthToken: () => 'token-de-mentira' },
    UrlFetchApp: { fetchAll: reqs => { E.idas++; if (E.rompe) throw new Error('sin red'); return reqs.map(r => { const x = G.api(planillas, r.url, E); return { getResponseCode: () => x.code, getContentText: () => x.body }; }); } },
    PropertiesService: { getScriptProperties: () => ({ getProperty: k => (k in props ? props[k] : null), getProperties: () => Object.assign({}, props), getKeys: () => Object.keys(props), setProperty: (k, v) => { props[k] = String(v); }, deleteProperty: k => { delete props[k]; } }) }
  };
  const base = 'getFin2, getFin2Panel, fin2Calentar, getFacturacion, getFactGuia, getFactAnotadas, reporteTurno, getReporte, saveDolares, finPinEntrar, hashPin_, fin2Tabla_, fin2Filas_, fin2Caja_, fin2UsdLeer_, fin2Opciones_, fin2TzDe_, abrirSS_, sinEnviarFiltrar_, fin2Firmaron_, SS_MEMO_';
  const m = cargar(dir, { sandbox: sandbox, exporta: base + (o.exporta ? ', ' + o.exporta : ''),
    // La sesión: el «token» es el nombre. Finanzas: sin pedir el PIN. Ingresos de la administración y ARCA: fuera de esta prueba.
    despues: ';tokenNombre_ = function (t) { return String(t || ""); }; ' + (o.conLlave ? '' : 'finLlave_ = function () {}; ') + 'fin2AIngresos_ = function () {}; factArcaVivo_ = function () { return null; };' + (o.despues || '') });
  return f(m);
}
module.exports = { armarMundo, nuevoMundo, ejecutar, ymd, CLI, MESES };
