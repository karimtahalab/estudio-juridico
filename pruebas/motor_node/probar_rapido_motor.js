// Motor v105 (velocidad): lo que devuelve la app tiene que ser idéntico a lo de antes.
// Corre los mismos pedidos con el motor de antes y con el nuevo, cada uno contra su «mundo» de planillas de mentira (iguales),
// y compara las respuestas letra por letra. También: que el motor nuevo no abra las planillas contables cuando solo lee,
// cuántos pedidos le hace a la API, y qué pasa cuando la API falla, falta una pestaña o aparece una nueva.
// Uso: node pruebas/motor_node/probar_rapido_motor.js <carpeta del motor de antes> <carpeta del motor nuevo>
const cargar = require('./cargar.js'), W = require('./mundo_falso.js'), G = require('./modelo_google.js');
const VIEJO = process.argv[2], NUEVO = process.argv[3];
const cfgV = cargar(VIEJO), cfgN = cargar(NUEVO);
const out = [], ok = (c, t) => { out.push((c ? 'OK    ' : 'FALLA ') + t); };
const J = JSON.stringify;
const hoy = new Date(), pad = n => ('0' + n).slice(-2);
const mesAnt = (() => { const d = new Date(hoy.getFullYear(), hoy.getMonth() - 1, 1); return d.getFullYear() + '-' + pad(d.getMonth() + 1); })();
const lunes = (() => { const d = new Date(hoy.getFullYear(), hoy.getMonth(), hoy.getDate()); d.setDate(d.getDate() - ((d.getDay() + 6) % 7)); return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); })();
// Los dos mundos se arman igual, con la configuración del motor nuevo (los ids de las planillas no cambiaron)
const mundo = (cfg, op) => W.nuevoMundo(cfgN.CONFIG, cfgN.FACT_CFG_, Object.assign({ FACT_ARCA_: cfgN.FACT_ARCA_, hoy: hoy }, op || {}));
// Lo que cambia solo por la hora en que se corre no se compara
const limpio = o => J(o, (k, v) => (k === 'generado' || k === 'act' || k === 'ahora' || k === 'hastaAhora') ? undefined : v);
const pedir = (dir, M, fn, arg) => W.ejecutar(dir, M, m => { try { return m[fn](Object.assign({}, arg)); } catch (e) { return { __error: String((e && e.message) || e) }; } });
const idsFin = Object.keys(cfgN.CONFIG.FIN2).map(r => cfgN.CONFIG.FIN2[r].ss);
const intakers = cfgN.CONFIG.EQUIPO.filter(e => e.rol === 'intaker').map(e => e.nombre);
const intakersV = cfgV.CONFIG.EQUIPO.filter(e => e.rol === 'intaker').map(e => e.nombre);
const socioDe = r => cfgN.CONFIG.EQUIPO.filter(e => e.rol !== 'admin' && (e.fin || []).indexOf(r) !== -1).map(e => e.nombre)[0];
const carga = cfgN.CONFIG.EQUIPO.filter(e => (e.finCarga || []).length)[0], guia = cfgN.CONFIG.EQUIPO.filter(e => (e.factGuia || []).length).map(e => e.nombre);
const conta = (cfgN.CONFIG.EQUIPO.filter(e => e.rol === 'contable')[0] || {}).nombre;
const tDesde = new Date(hoy.getFullYear(), hoy.getMonth(), 1, 0, 0, 0).getTime() - 3 * 86400000, tHasta = Math.min(Date.now() - 60000, tDesde + 4 * 86400000);

// ---------------------------------------------------------------- 1. Los mismos pedidos, antes y ahora
function serie(op, titulo, antes) {
  const MV = mundo(cfgV, op), MN = mundo(cfgN, op);
  if (antes) { antes(MV); antes(MN); }
  const pasos = [
    ['getFin2', { tok: 'Karim', rama: 'ART' }], ['getFin2', { tok: 'Karim', rama: 'ART' }], ['getFin2', { tok: 'Karim', rama: 'ART', fresco: true }],
    ['getFin2', { tok: 'Karim', rama: 'ART', mes: mesAnt }], ['getFin2', { tok: 'Karim', rama: 'LABORAL' }], ['getFin2', { tok: 'Karim', rama: 'TRANSITO' }],
    ['getFin2', { tok: 'Karim', rama: 'TRANSITO', mes: mesAnt, fresco: true }], ['getFin2', { tok: 'Karim', rama: 'ART', semana: lunes }],
    ['getFin2', { tok: carga.nombre, rama: carga.finCarga[0], semana: lunes }], ['getFin2', { tok: carga.nombre, rama: carga.finCarga[0], mes: mesAnt }],
    ['getFin2', { tok: socioDe('TRANSITO'), rama: 'TRANSITO' }], ['getFin2', { tok: socioDe('LABORAL'), rama: 'LABORAL', mes: mesAnt }],
    ['getFin2Panel', { tok: 'Karim', rama: 'TODAS' }], ['getFin2Panel', { tok: 'Karim', rama: 'TODAS' }], ['getFin2Panel', { tok: 'Karim', rama: 'TRANSITO', fresco: true }],
    ['getFin2Panel', { tok: socioDe('LABORAL'), rama: 'TODAS', fresco: true }], ['getFin2Panel', { tok: socioDe('TRANSITO'), rama: 'TRANSITO' }],
    ['fin2Calentar', { tok: 'Karim' }], ['fin2Calentar', { tok: carga.nombre }],
    ['getFacturacion', { tok: 'Karim' }], ['getFacturacion', { tok: conta, fresco: true }], ['getFacturacion', { tok: socioDe('ART') }],
    ['getFactGuia', { tok: guia[0] }], ['getFactGuia', { tok: guia[1] || guia[0], fresco: true }],
    ['getFactAnotadas', { tok: conta }], ['getFactAnotadas', { tok: conta, fresco: true }], ['getFactAnotadas', { tok: guia[guia.length - 1], fresco: true }],
    ['reporteTurno', { tok: 0, desde: tDesde, hasta: tHasta }], ['reporteTurno', { tok: 1, hasta: tHasta }], ['reporteTurno', { tok: 'Karim', desde: tDesde + 86400000, hasta: tHasta }],
    ['getReporte', { tok: 0, semana: lunes }], ['getReporte', { tok: 'Karim', semana: W.ymd(1, 10, hoy), control: false }], ['getReporte', { tok: 'Karim', semana: lunes, control: true, fresco: true }]
  ];
  let mal = 0, primero = '', err = 0, errTxt = '';
  const cuenta = {};
  pasos.forEach(p => {
    // El token es el nombre; los intakers van por posición (uno cambió de nombre entre un motor y el otro)
    const aV = Object.assign({}, p[1]), aN = Object.assign({}, p[1]);
    if (typeof p[1].tok === 'number') { aV.tok = intakersV[p[1].tok]; aN.tok = intakers[p[1].tok]; }
    Object.keys(MN.cache).forEach(k => { if (/^apib:/.test(k)) delete MN.cache[k]; }); // cada pedido con el cupo de la API libre (en la vida real están separados en el tiempo)
    const e0 = { p: MN.estado.pedidos, i: MN.estado.idas, a: MN.estado.abiertas.length };
    const a = pedir(VIEJO, MV, p[0], aV), b = pedir(NUEVO, MN, p[0], aN);
    const quita = s => s.split(J(aV.tok)).join('"#"').split(J(aN.tok)).join('"#"');
    if (a && a.__error) { err++; if (!errTxt) errTxt = p[0] + ' ' + J(p[1]) + ': ' + a.__error; }
    if (quita(limpio(a)) !== quita(limpio(b))) { mal++; if (!primero) primero = p[0] + ' ' + J(p[1]) + ' → antes ' + limpio(a).slice(0, 300) + ' · ahora ' + limpio(b).slice(0, 300); }
    const k = p[0]; cuenta[k] = cuenta[k] || { n: 0, ped: 0, idas: 0, abre: 0, abreFin: 0 };
    cuenta[k].n++; cuenta[k].ped += MN.estado.pedidos - e0.p; cuenta[k].idas += MN.estado.idas - e0.i;
    const abiertas = MN.estado.abiertas.slice(e0.a); cuenta[k].abre += abiertas.length; cuenta[k].abreFin += abiertas.filter(id => idsFin.indexOf(id) !== -1).length;
  });
  ok(!mal && !err, titulo + ': ' + pasos.length + ' pedidos, ' + (mal ? mal + ' con respuesta DISTINTA (' + primero + ')' : 'todas las respuestas iguales a las de antes') + (err ? ' · ' + err + ' dieron error (' + errTxt + ')' : ''));
  // Las planillas quedan igual en los dos mundos (lo que se escribió, se escribió igual)
  const foto = M => J(Object.keys(M.planillas).sort().map(id => M.planillas[id].hojas.map(h => [h.nombre, h.C.map(row => (row || []).map(c => c ? [c.fecha ? 'día ' + Math.floor(c.v) : c.v, c.formula ? 1 : 0] : 0))]))); // de una fecha se compara el día (la hora de «cargado» cambia por milisegundos)
  ok(foto(MV) === foto(MN), titulo + ': las planillas quedaron iguales en los dos casos (lo que la app anotó sola, lo anotó igual)');
  return { MV: MV, MN: MN, cuenta: cuenta };
}
const S1 = serie({}, 'Todo normal');
const c1 = S1.cuenta;
ok(c1.getFacturacion.abreFin === 0 && c1.getFactGuia.abreFin === 0 && c1.getFactAnotadas.abreFin === 0 && c1.getFin2Panel.abreFin === 0,
  'El motor nuevo no abre ninguna planilla contable para Facturación, la guía, lo anotado ni el panel (antes: una por rama)');
ok(c1.reporteTurno.abre === 0, 'El reporte de turno no abre ninguna planilla (antes: la principal y las tres de leads)');
out.push('      Pedidos a la API del motor nuevo → ' + Object.keys(c1).map(k => k + ': ' + c1[k].ped + ' en ' + c1[k].idas + ' idas (' + c1[k].n + ' pedidos de la app, abrió ' + c1[k].abre + ' planillas)').join(' · '));
ok(Object.keys(c1).every(k => c1[k].ped / c1[k].n <= 14), 'Ningún pedido de la app le hace más de 14 pedidos a la API en promedio (el tope de Google es 60 por minuto)');

// Finanzas de un mes ya revisado (sin clientes nuevos que anotar): tampoco abre la planilla
(function () {
  const M = S1.MN, a0 = M.estado.abiertas.length, p0 = M.estado.pedidos;
  Object.keys(M.cache).forEach(k => { if (/^(fin2:|f2d2:|f2p3:|fact:|factan:|apib:)/.test(k)) delete M.cache[k]; }); // como si se hubiera vencido lo guardado
  const r = pedir(NUEVO, M, 'getFin2', { tok: 'Karim', rama: 'ART' }), r2 = pedir(NUEVO, M, 'getFin2', { tok: 'Karim', rama: 'TRANSITO' });
  const ab = M.estado.abiertas.slice(a0);
  ok(!r.__error && !r2.__error && ab.filter(id => idsFin.indexOf(id) !== -1).length === 0, 'Finanzas del mes (ART y Tránsito) con lo guardado vencido: no abre ninguna planilla contable · ' + (M.estado.pedidos - p0) + ' pedidos a la API entre las dos' + (ab.length ? ' · abrió ' + ab.length + ' de otras' : ''));
})();

// ---------------------------------------------------------------- 2. Cuando algo falla o cambia
serie({}, 'Con la API caída (todo se lee como antes)', M => { M.estado.caida = true; });
serie({}, 'Sin red para la API (el pedido revienta)', M => { M.estado.rompe = true; });
serie({}, 'Con la API caída solo para la planilla de Tránsito', M => { M.estado.caidaDe[cfgN.CONFIG.FIN2.TRANSITO.ss] = true; });
serie({ sinFacturacion: ['LABORAL'], sinAgendados: true }, 'Laboral sin pestaña de Facturación y sin AGENDADOS');
(function () {
  // Una pestaña que estaba y ya no está (la lista guardada quedó vieja), y una que aparece después
  const MV = mundo(cfgV), MN = mundo(cfgN), idA = cfgN.CONFIG.FIN2.ART.ss, idL = cfgN.CONFIG.FIN2.LABORAL.ss;
  const sacar = (M, id, n) => { M.planillas[id].hojas = M.planillas[id].hojas.filter(h => h.nombre !== n); };
  const lim = M => { Object.keys(M.cache).forEach(k => { if (/^(fin2:|f2d2:|f2p3:|apib:)/.test(k)) delete M.cache[k]; }); };
  const igual = (fn, arg) => { lim(MV); lim(MN); const a = pedir(VIEJO, MV, fn, arg), b = pedir(NUEVO, MN, fn, arg); return limpio(a) === limpio(b) && !a.__error ? b : null; };
  let bien = !!igual('getFin2Panel', { tok: 'Karim', rama: 'TODAS' });
  // a) Se borra la pestaña de dólares de ART: la API contesta con error, se vuelve a preguntar qué pestañas hay y sale bien
  [MV, MN].forEach(M => sacar(M, idA, '💵 Dólares'));
  const i0 = MN.estado.idas;
  bien = !!igual('getFin2Panel', { tok: 'Karim', rama: 'TODAS' }) && bien;
  const idasSaca = MN.estado.idas - i0;
  ok(bien && idasSaca === 3, 'Se borra a mano la pestaña de dólares de ART: la respuesta sigue igual a la de antes (' + idasSaca + ' idas a la API al notar el cambio)');
  // b) La app carga dólares en Laboral (que no tenía la pestaña): la crea y se ven enseguida
  const persona = MN.planillas[idL].hoja('Caja').cel(5, 2).v;
  const dol = { tok: 'Karim', rama: 'LABORAL', n: W.ejecutar(NUEVO, MN, m => m.cajaPersona_(persona), { exporta: 'cajaPersona_' }), usd: 321, pesos: 450000, nota: 'prueba' };
  const sv = pedir(VIEJO, MV, 'saveDolares', dol), sn = pedir(NUEVO, MN, 'saveDolares', dol);
  const pb = igual('getFin2Panel', { tok: 'Karim', rama: 'LABORAL' });
  ok(J(sv) === J(sn) && sn.ok && pb && pb.caja && (pb.caja.personas || []).some(x => x.usd === 321) && !MN.cache['f2tabs:' + idL] === false,
    'La app carga dólares en Laboral (crea la pestaña): al pedir el panel se ven enseguida y la respuesta es igual a la de antes');
  // c) Alguien crea a mano la pestaña de dólares en ART: se ve cuando la lista de pestañas guardada cumple 10 minutos
  [MV, MN].forEach(M => { const us = G.crearHoja('💵 Dólares'); us.fila(1, 1, ['Quién', 'Dólares', 'Pesos', 'Fecha', 'Cargó', 'Nota'].map(G.T)); us.fila(2, 1, [M.planillas[idA].hoja('Caja').cel(5, 2), G.N(77), G.P(100000), G.FECHA(W.ymd(0, 1, hoy)), G.T('x'), null]); M.planillas[idA].hojas.push(us); });
  lim(MN);
  const ya = pedir(NUEVO, MN, 'getFin2Panel', { tok: 'Karim', rama: 'ART' });
  const veYa = (ya.caja.personas || []).some(x => x.usd === 77);
  const k = 'f2tabs:' + idA, viejo = JSON.parse(MN.cache[k]); viejo.t -= 11 * 60000; MN.cache[k] = J(viejo);
  const pc = igual('getFin2Panel', { tok: 'Karim', rama: 'ART' });
  ok(!veYa && pc && (pc.caja.personas || []).some(x => x.usd === 77), 'Alguien crea a mano una pestaña que la app usa: se ve cuando la lista guardada cumple 10 minutos (antes de eso, todavía no) y ahí la respuesta es igual a la de antes');
})();

// ---------------------------------------------------------------- 3. La «planilla leída», pieza por pieza
(function () {
  const M = mundo(cfgN), C = cfgN.CONFIG;
  const norm = t => J({ head: t.head, ini: t.ini, fin: t.fin, col: t.col, leer: t.leer, meses: t.meses, enc: t.headers.slice(0, t.fin + 1), vals: t.vals, disp: t.disp }, (k, v) => v);
  const res = W.ejecutar(NUEVO, M, m => {
    const r = { tablas: 0, malas: [], caja: [], usd: [], ops: 0, opsMal: [], tz: [] };
    m.api(true);
    m.pre(['ART', 'LABORAL', 'TRANSITO']);
    Object.keys(C.FIN2).forEach(rama => {
      const c = C.FIN2[rama], real = m.abrirSS_(c.ss), leida = m.ssR(c.ss);
      r.esLeida = (r.esLeida === undefined ? true : r.esLeida) && leida.__leida === true && !real.__leida;
      ['clientes', 'acuerdos', 'cobros', 'facturas', 'gastos', 'retiros', 'entreRamas'].forEach(k => {
        if (!c[k]) return;
        let a, b;
        try { a = norm(m.fin2Tabla_(real, c[k], true)) + J(m.fin2Filas_(m.fin2Tabla_(real, c[k], true))); } catch (e) { a = 'ERROR ' + e.message; }
        try { b = norm(m.fin2Tabla_(leida, c[k], true)) + J(m.fin2Filas_(m.fin2Tabla_(leida, c[k], true))); } catch (e) { b = 'ERROR ' + e.message; }
        r.tablas++; if (a !== b) r.malas.push(rama + ' ' + k + ': ' + a.slice(0, 200) + ' ≠ ' + b.slice(0, 200));
        // desplegables: primero por la API, después (sin lo guardado) por la planilla de verdad
        const tL = m.fin2Tabla_(leida, c[k], false), tR = m.fin2Tabla_(real, c[k], false);
        Object.keys(c[k].cols).forEach(campo => {
          const oL = J(m.fin2Opciones_(tL, campo)); m.olvidar(/^f2op:/); const oR = J(m.fin2Opciones_(tR, campo)); m.olvidar(/^f2op:/);
          r.ops++; if (oL !== oR) r.opsMal.push(rama + ' ' + k + '.' + campo + ': ' + oL + ' ≠ ' + oR);
        });
      });
      const cj = x => { try { return J(m.fin2Caja_(rama, x, c.caja)); } catch (e) { return 'ERROR ' + e.message; } };
      if (cj(real) !== cj(leida)) r.caja.push(rama);
      if (J(m.fin2UsdLeer_(real)) !== J(m.fin2UsdLeer_(leida))) r.usd.push(rama);
      if (m.fin2TzDe_(real) !== m.fin2TzDe_(leida)) r.tz.push(rama);
    });
    // Lo que la planilla leída no sabe lo contesta la de verdad; y lo que se escribe a través de ella llega a la planilla
    const cA = C.FIN2.ART, L = m.ssR(cA.ss), sh = L.getSheetByName(cA.cobros.hoja);
    r.maxFilas = sh.getMaxRows(); r.hojas = L.getSheets().length; r.noEsta = L.getSheetByName('No existe') === null; r.otra = L.getSheetByName('Tablero').getName();
    r.fuera = J(sh.getRange(500, 30, 2, 2).getValues()) + J(sh.getRange(500, 30).getDisplayValue());
    sh.getRange(60, 2).setValue('escrito a través de la leída');
    r.escrito = M.planillas[cA.ss].hoja(cA.cobros.hoja).cel(60, 2).v;
    r.leidaVieja = sh.getRange(60, 2).getValue(); // la leída sigue con lo que trajo la API…
    m.soltar(cA.ss);
    r.trasSoltar = sh.getRange(60, 2).getValue() + ' / ' + (m.ssR(cA.ss).__leida ? 'leída' : 'de verdad') + ' / ' + L.getSheetByName(cA.cobros.hoja).getLastRow(); // …hasta que se suelta: ahí todo va a la de verdad
    return r;
  }, { exporta: 'fin2Precargar_, fin2SS_, fin2PreSoltar_', despues: ';this.__m.api = function (v) { API_LECTURA_ = v; }; this.__m.pre = fin2Precargar_; this.__m.ssR = fin2SS_; this.__m.soltar = fin2PreSoltar_; this.__m.olvidar = function (re) { const c = CacheService.getScriptCache(); c.removeAll(Object.keys(this.mem || {})); };' });
  ok(res.esLeida && !res.malas.length, res.tablas + ' tablas de las tres planillas contables: encabezados, columnas, valores (con sus fechas) y lo que se ve, iguales por la API y abriendo la planilla' + (res.malas.length ? ' · DISTINTAS: ' + res.malas.join(' | ') : ''));
  ok(!res.caja.length && !res.usd.length && !res.tz.length, 'Caja, dólares y huso horario de cada planilla: iguales por los dos caminos' + (res.caja.length ? ' · caja distinta en ' + res.caja : '') + (res.usd.length ? ' · dólares distintos en ' + res.usd : ''));
  ok(!res.opsMal.length && res.ops > 30, res.ops + ' desplegables (listas escritas y listas que salen de otra pestaña): iguales por la API y por la planilla' + (res.opsMal.length ? ' · DISTINTOS: ' + res.opsMal.slice(0, 3).join(' | ') : ''));
  ok(res.maxFilas === 1000 && res.hojas >= 9 && res.noEsta && res.otra === 'Tablero' && res.fuera === '[["",""],["",""]]""', 'Lo que la planilla leída no sabe (cuántas filas tiene la hoja, otras pestañas) lo contesta la de verdad; una pestaña que no existe, no existe; fuera de los datos, vacío');
  ok(res.escrito === 'escrito a través de la leída' && res.leidaVieja === '' && /^escrito a través de la leída \/ de verdad \/ 60$/.test(res.trasSoltar), 'Si alguien escribe a través de la planilla leída, llega a la planilla; y al soltarla, todo se lee de la de verdad (' + res.trasSoltar + ')');
})();

// ---------------------------------------------------------------- 4. Fuera de los pedidos que solo leen, nada cambia
(function () {
  const M = mundo(cfgN), C = cfgN.CONFIG;
  const r = W.ejecutar(NUEVO, M, m => {
    m.pre(['ART', 'TRANSITO']); // sin API_LECTURA_: no pide nada
    const antes = M.estado.pedidos, s = m.ssR(C.FIN2.ART.ss);
    return { ped: antes, leida: !!s.__leida, filas: m.fin2Filas_(m.fin2Tabla_(s, C.FIN2.ART.cobros, true)).length };
  }, { despues: ';this.__m.pre = fin2Precargar_; this.__m.ssR = fin2SS_;' });
  ok(r.ped === 0 && !r.leida && r.filas === 4, 'Un pedido que escribe (no marcado como «solo lee») no usa la API para las planillas contables: lee la de verdad, como siempre');
  // sinEnviarFiltrar_ (aviso de consultas sin enviar): igual por la API y abriendo la planilla
  const f = C.FUENTES[0], xs = [{ f: f, id: 'x1', nombre: 'Otro nombre', rama: f.rama, tab: W.MESES[(hoy.getMonth() + 11) % 12], fila: 3, email: '' }, { f: f, id: 'x2', nombre: 'Nadie', rama: f.rama, tab: 'OTRA', fila: 9, email: '' }];
  const a = W.ejecutar(VIEJO, mundo(cfgV), m => J(m.sinEnviarFiltrar_(xs.map(x => Object.assign({}, x, { f: cfgV.CONFIG.FUENTES[0] })))));
  const MN = mundo(cfgN), b = W.ejecutar(NUEVO, MN, m => J(m.sinEnviarFiltrar_(xs)));
  ok(a === b && MN.estado.abiertas.length === 0 && JSON.parse(b).length === 1, 'Consultas sin enviar: mismo resultado que antes (' + JSON.parse(b).length + ' aviso) y sin abrir la planilla de leads');
})();

// ---------------------------------------------------------------- 5. El cupo de la API (60 lecturas por minuto)
(function () {
  const nFin = M => M.estado.urls.filter(u => idsFin.some(id => u.indexOf(id) !== -1)).length;
  const minuto = () => Math.floor(Date.now() / 60000);
  // a) Si en el último minuto ya se pidió mucho, Finanzas lee abriendo la planilla (como antes) y da lo mismo
  const MV = mundo(cfgV), MN = mundo(cfgN);
  MN.cache["apib:" + minuto()] = "38";
  const a = pedir(VIEJO, MV, 'getFin2Panel', { tok: 'Karim', rama: 'TODAS' }), b = pedir(NUEVO, MN, 'getFin2Panel', { tok: 'Karim', rama: 'TODAS' });
  ok(limpio(a) === limpio(b) && !a.__error && nFin(MN) === 0 && MN.estado.abiertas.filter(id => idsFin.indexOf(id) !== -1).length === 3,
    'Con el cupo casi usado (38 de 40), el panel de todas las ramas no le pide nada a la API: abre las 3 planillas como antes y da lo mismo');
  // b) Con lugar, anota lo que pide
  const M2 = mundo(cfgN);
  pedir(NUEVO, M2, 'getFin2Panel', { tok: 'Karim', rama: 'TODAS' });
  const anotado = Number(M2.cache['apib:' + minuto()] || 0) + Number(M2.cache['apib:' + (minuto() - 1)] || 0);
  ok(anotado === 9 && M2.estado.abiertas.length === 0, 'Con lugar, el panel de todas las ramas pide por la API y anota 9 lecturas en la cuenta del minuto (anotó ' + anotado + ')');
  // c) Si Google corta (error 429), lo que puede esperar deja de pedir por medio minuto; la respuesta sale igual
  const M3v = mundo(cfgV), M3 = mundo(cfgN);
  M3.estado.tope = 99;
  const r1v = pedir(VIEJO, M3v, 'getFin2', { tok: 'Karim', rama: 'TRANSITO' }), r1 = pedir(NUEVO, M3, 'getFin2', { tok: 'Karim', rama: 'TRANSITO' });
  const marcado = M3.cache['api429'] === '1', antes = M3.estado.pedidos;
  const r2v = pedir(VIEJO, M3v, 'getFin2Panel', { tok: 'Karim', rama: 'TRANSITO' }), r2 = pedir(NUEVO, M3, 'getFin2Panel', { tok: 'Karim', rama: 'TRANSITO' });
  ok(limpio(r1) === limpio(r1v) && limpio(r2) === limpio(r2v) && marcado && M3.estado.pedidos === antes,
    'Google corta por cupo (error 429): Finanzas sale igual (leyendo como antes), queda anotado el corte y el pedido siguiente ya no insiste con la API');
  // d) El huso de las planillas de leads se guarda: el segundo reporte hace menos pedidos
  const M4 = mundo(cfgN);
  pedir(NUEVO, M4, 'getReporte', { tok: 'Karim', semana: lunes, control: false, fresco: true });
  const p1 = M4.estado.pedidos;
  pedir(NUEVO, M4, 'getReporte', { tok: 'Karim', semana: W.ymd(1, 10, hoy), control: false, fresco: true });
  const p2 = M4.estado.pedidos - p1;
  pedir(NUEVO, M4, 'reporteTurno', { tok: 'Karim', desde: tDesde, hasta: tHasta });
  const p3 = M4.estado.pedidos - p1 - p2;
  ok(p2 === 3 && p3 === 5, 'El huso de cada planilla se guarda 6 horas: el reporte semanal baja a ' + p2 + ' pedidos a la API (antes 6) y el reporte de turno hace ' + p3 + ' (los 3 HISTORIAL, los cierres y los turnos dados)');
  // e) Facturación y la lista de anotadas comparten la lectura
  const M5 = mundo(cfgN);
  pedir(NUEVO, M5, 'getFacturacion', { tok: conta });
  const q0 = M5.estado.pedidos;
  Object.keys(M5.cache).forEach(k => { if (/^apib:/.test(k)) delete M5.cache[k]; });
  pedir(NUEVO, M5, 'getFacturacion', { tok: conta, fresco: true });
  const q1 = M5.estado.pedidos - q0, q2 = M5.estado.pedidos;
  const la = pedir(NUEVO, M5, 'getFactAnotadas', { tok: conta });
  ok(q0 === 13 && q1 === 10 && M5.estado.pedidos === q2 && !la.__error && la.filas.length > 0, 'Facturación de la contadora: ' + q1 + ' pedidos a la API (3 por planilla contable + la suya; la primera vez de todas, ' + q0 + ') y la lista de facturas anotadas sale de esa misma lectura, sin pedir nada más (' + la.filas.length + ' facturas)');
})();

// ---------------------------------------------------------------- 6. Con el PIN de finanzas llega lo primero que se va a mirar
(function () {
  const M = mundo(cfgN), PIN = '246810';
  M.props['FPIN:Karim'] = W.ejecutar(NUEVO, M, m => m.hashPin_('F|Karim', PIN));
  const con = (fn, arg) => W.ejecutar(NUEVO, M, m => { try { return m[fn](Object.assign({}, arg)); } catch (e) { return { __error: String((e && e.message) || e) }; } }, { conLlave: true });
  const libre = () => { Object.keys(M.cache).forEach(k => { if (/^apib:/.test(k)) delete M.cache[k]; }); };
  const mesHoy = hoy.getFullYear() + '-' + pad(hoy.getMonth() + 1);
  // a) mes de una rama
  const r1 = con('finPinEntrar', { tok: 'Karim', pin: PIN, con: { t: 'fin2', rama: 'TRANSITO', mes: mesHoy } });
  const d1 = con('getFin2', { tok: 'Karim', ftok: r1.ftok, rama: 'TRANSITO', mes: mesHoy });
  ok(r1.ftok && r1.dato && !d1.__error && limpio(r1.dato) === limpio(d1) && r1.dato.rama === 'TRANSITO', 'Con el PIN de finanzas llega en la misma respuesta el mes de la rama que se estaba mirando, igual al que da pedirlo aparte');
  // b) panel y facturación
  libre(); const r2 = con('finPinEntrar', { tok: 'Karim', pin: PIN, con: { t: 'panel', rama: 'TODAS' } }), d2 = con('getFin2Panel', { tok: 'Karim', ftok: r2.ftok, rama: 'TODAS' });
  libre(); const r3 = con('finPinEntrar', { tok: 'Karim', pin: PIN, con: { t: 'fact' } }), d3 = con('getFacturacion', { tok: 'Karim', ftok: r3.ftok });
  libre(); const r4 = con('finPinEntrar', { tok: 'Karim', pin: PIN, con: { t: 'fin2', rama: 'ART', semana: lunes } }), d4 = con('getFin2', { tok: 'Karim', ftok: r4.ftok, rama: 'ART', semana: lunes });
  ok(r2.dato && limpio(r2.dato) === limpio(d2) && r3.dato && limpio(r3.dato) === limpio(d3) && r3.dato.personas.length > 3 && r4.dato && limpio(r4.dato) === limpio(d4) && r4.dato.periodo.tipo === 'semana',
    'Lo mismo con el panel de todas las ramas, con la facturación y con la semana de una rama');
  // c) PIN equivocado: no entra y no trae nada. Sin «con» (pantalla anterior) o con algo raro: entra y no trae nada
  const malo = con('finPinEntrar', { tok: 'Karim', pin: '111111', con: { t: 'fin2', rama: 'ART', mes: mesHoy } });
  const sinCon = con('finPinEntrar', { tok: 'Karim', pin: PIN }), raro = con('finPinEntrar', { tok: 'Karim', pin: PIN, con: { t: 'otra cosa' } }), raro2 = con('finPinEntrar', { tok: 'Karim', pin: PIN, con: 'fin2' });
  ok(/PIN de finanzas incorrecto/.test(malo.__error || '') && !malo.dato && sinCon.ftok && !('dato' in sinCon) && raro.ftok && !raro.dato && raro2.ftok && !raro2.dato,
    'Con el PIN equivocado no entra ni trae nada (' + (malo.__error || '').slice(0, 60) + '); sin pedido (pantalla anterior) o con un pedido raro, entra y no trae nada');
  // d) Quien no puede ver una rama no la recibe por este camino: le llega la suya
  const socio = socioDe('TRANSITO');
  M.props['FPIN:' + socio] = W.ejecutar(NUEVO, M, m => m.hashPin_('F|' + socio, PIN));
  libre(); const r5 = con('finPinEntrar', { tok: socio, pin: PIN, con: { t: 'fin2', rama: 'ART', mes: mesHoy } });
  libre(); const r6 = con('finPinEntrar', { tok: carga.nombre, pin: PIN, con: { t: 'panel', rama: 'TODAS' } });
  ok(r5.ftok && r5.dato && r5.dato.rama === 'TRANSITO' && J(r5.dato.ramas) === '["TRANSITO"]' && !r6.ftok,
    socio + ' (solo Tránsito) pide ART al entrar: le llega Tránsito, como siempre. Quien no tiene PIN de finanzas no entra por acá');
})();

console.log(out.join('\n'));
if (out.some(x => x.indexOf('FALLA') === 0)) process.exit(1);
