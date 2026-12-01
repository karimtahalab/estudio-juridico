// Anotar facturas desde Facturación (motor v104): corre saveFactAnotada y getFactAnotadas del motor en Node, contra planillas de mentira
// en memoria y una planilla de la contadora inventada. No toca nada real. Los nombres de quienes facturan salen de la configuración
// del motor, por posición (acá no hay ninguno escrito).
// Uso: node pruebas/motor_node/probar_anotar_motor.js <carpeta con Código.gs y Facturacion.gs>
const cargar = require('./cargar.js'), { hoja, planilla } = require('./planilla_falsa.js');
const dir = process.argv[2];
const previo = cargar(dir); // primera pasada: solo para leer la configuración
const CFG = previo.CONFIG, alias = CFG.FIN2_ALIAS || {}, enPlanilla = n => (alias[n] && alias[n][0]) || n;
const quienes = r => { const o = []; previo.FACT_CFG_.hojas.forEach(h => { if (h.ramas.indexOf(r) !== -1 && o.indexOf(h.nombre) === -1) o.push(h.nombre); }); return o; };
const TIT = ['N°', 'Fecha', 'Mes', 'Cliente / caso', 'Expte', 'Se factura a', 'Quién facturó', 'Notas', 'Monto'];
const planillas = {}, HF = {};
['ART', 'LABORAL', 'TRANSITO'].forEach(r => {
  const c = CFG.FIN2[r], hs = [];
  HF[r] = hoja({ nombre: c.facturas.hoja, encabezados: 8, titulos: TIT.concat(r === 'ART' ? ['Homolog.'] : []),
    formulas: { 'N°': '=IF(N(RC[8])=0;"";ROW()-8)', 'Mes': '=IF(RC[-1]="";"";TEXT(RC[-1];"mmmm"))' }, listas: { 'Quién facturó': quienes(r).map(enPlanilla) } });
  hs.push(HF[r]);
  if (c.acuerdos) {
    const cols = c.acuerdos.cols, tt = Object.keys(cols).map(k => cols[k]), pr = hoja({ nombre: c.acuerdos.hoja, encabezados: 8, titulos: tt, desdeCol: 4, filasConFormula: 0 });
    pr.getRange(9, 4 + tt.indexOf(cols.caso)).setValue('GÓMEZ  Prueba Ana'); // así figura en el proyectado (con dos espacios)
    hs.push(pr);
  }
  planillas[c.ss] = planilla(c.ss, hs);
});
const m = cargar(dir, { planillas: planillas, cache: true,
  exporta: 'getFactAnotadas, saveFactAnotada, getFactGuia, getFacturacion, getData, factAnotaRamasDe_, factQuienNombre_, factAnotaPor_',
  // La sesión: el «token» es el nombre. La planilla de la contadora: la inventada. ARCA: sin consultar.
  despues: ';var __L = null; tokenNombre_ = function (t) { return String(t || ""); }; factLeer_ = function () { return __L; }; factArcaVivo_ = function () { return null; };' +
    'this.__m.ponerL = function (L) { __L = L; }; this.__m.verComo = function (n, f) { VER_COMO_ = n; try { return f(); } finally { VER_COMO_ = ""; } };' });
m.ponerL(require('./planilla_contadora_falsa.js')(m, 'normal').L);

const out = [], ok = (c, t) => { out.push((c ? 'OK    ' : 'FALLA ') + t); };
const falla = f => { try { f(); return ''; } catch (e) { return String((e && e.message) || e); } };
const pad = n => ('0' + n).slice(-2), ymd = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
const dMas = n => { const d = new Date(); d.setDate(d.getDate() + n); return ymd(d); }, hoy = dMas(0);
const pl = n => '$ ' + Math.round(n).toLocaleString('es-AR');
const filasDe = r => HF[r]._filas(), col = (r, t) => HF[r]._col(t);
const J = JSON.stringify;

// 1. Quién anota
const fa = n => J(m.perm_(n).factAnota);
ok(fa('Caro') === '["TRANSITO"]' && fa('Yohana') === '["ART","LABORAL","TRANSITO"]' && ['Sol', 'Juan', 'Karim', 'Julián', 'Fran', 'Mica', 'Cele', 'Fede'].every(n => fa(n) === '[]'),
  'Anotan: Caro ' + fa('Caro') + ' · Yohana ' + fa('Yohana') + ' · nadie más (Sol carga las de ART en su Reporte; los socios y administración, en Finanzas)');
ok(!m.VER_COMO_FNS_.saveFactAnotada && m.VER_COMO_FNS_.getFactAnotadas === 1, '«Ver como» puede leer la lista y no puede anotar ni borrar');

// 2. Base
const g0 = m.getFactGuia({ tok: 'Caro' });
const P0 = g0.personas, quien = P0[0].nombre, otro = P0[P0.length - 1].nombre;
ok(g0.hasta === '2026-10-31' && P0.length >= 3 && J(m.getFactAnotadas({ tok: 'Caro' })) === J({ filas: [], errores: [], ramas: ['TRANSITO'] }), 'Antes: la guía de Caro tiene ' + P0.length + ' personas (planilla al ' + g0.hasta + ') y su lista está vacía');
const datos = o => Object.assign({ fecha: hoy, quien: quien, monto: '1.234.567,89', caso: 'Pérez Prueba', a: 'Aseguradora de prueba', expte: 'P-1', notas: 'nota de prueba' }, o || {});

// 3. Quién no puede y qué se rechaza
const noP = ['Sol', 'Juan', 'Karim', 'Fran'].map(n => [n, falla(() => m.saveFactAnotada({ tok: n, rama: 'TRANSITO', datos: datos() })), falla(() => m.getFactAnotadas({ tok: n }))]);
ok(noP.every(x => /las anotan quien las hace y la contadora/.test(x[1]) && /las anotan quien las hace y la contadora/.test(x[2])), 'Sol, Juan, Karim y Fran no anotan ni ven la lista: ' + noP[0][1]);
const eArt = falla(() => m.saveFactAnotada({ tok: 'Caro', rama: 'ART', datos: datos() }));
ok(/No anotás facturas de ART/.test(eArt), 'Caro no anota en ART: ' + eArt);
const soloArt = quienes('ART').filter(n => quienes('TRANSITO').indexOf(n) === -1)[0];
const rech = [[{ fecha: '' }, /Poné la fecha/], [{ fecha: '2026-02-31' }, /Poné la fecha/], [{ fecha: '30/11/2026' }, /Poné la fecha/], [{ fecha: dMas(1) }, /posterior a hoy/], [{ fecha: dMas(-400) }, /más de un año/],
  [{ monto: '' }, /Poné el importe/], [{ monto: '0' }, /Poné el importe/], [{ monto: '-5' }, /Poné el importe/], [{ monto: 'mucho' }, /Poné el importe/], [{ quien: '' }, /a nombre de quién/], [{ quien: 'Pepe' }, /a nombre de quién/],
  [{ quien: soloArt }, /no figura en la lista/], [{ caso: '  ' }, /cliente o el caso/]];
const malos = rech.map(r => { const e = falla(() => m.saveFactAnotada({ tok: 'Caro', rama: 'TRANSITO', datos: datos(r[0]) })); return r[1].test(e) ? '' : J(r[0]) + ' → ' + (e || 'lo aceptó'); }).filter(Boolean);
ok(!malos.length && !filasDe('TRANSITO').length && !HF.TRANSITO.escrituras, 'Rechaza sin escribir ' + rech.length + ' cargas mal hechas (fecha, importe, nombre, alguien que no está en la lista de la rama, sin cliente)' + (malos.length ? ' · MAL: ' + malos.join(' | ') : ''));
const eVc = falla(() => m.verComo('Caro', () => m.saveFactAnotada({ tok: 'Caro', rama: 'TRANSITO', datos: datos() })));
ok(/administraci/.test(eVc), 'Caro no puede usar «Ver como»: ' + eVc);

// 4. Caro anota
const r1 = m.saveFactAnotada({ tok: 'Caro', rama: 'TRANSITO', datos: datos() });
const f1 = filasDe('TRANSITO')[0] || { v: [], f: [] };
ok(r1.ok === true && r1.fila === 9 && r1.anotada.quien === quien && r1.anotada.monto === 1234567.89 && r1.anotada.fecha === hoy && r1.anotada.rama === 'TRANSITO', 'Caro anota ' + pl(1234567.89) + ' a nombre de ' + quien + ': fila ' + r1.fila);
const fch = f1.v[col('TRANSITO', 'Fecha')];
ok(fch instanceof Date && ymd(fch) === hoy && fch.getHours() === 12 && f1.v[col('TRANSITO', 'Cliente / caso')] === 'Pérez Prueba' && f1.v[col('TRANSITO', 'Monto')] === 1234567.89 && f1.v[col('TRANSITO', 'Quién facturó')] === enPlanilla(quien) &&
  f1.v[col('TRANSITO', 'Se factura a')] === 'Aseguradora de prueba' && f1.v[col('TRANSITO', 'Expte')] === 'P-1' && f1.v[col('TRANSITO', 'Notas')] === 'nota de prueba · Anotó Caro desde la app' && !!f1.f[col('TRANSITO', 'N°')] && !!f1.f[col('TRANSITO', 'Mes')] && f1.v[0] === '',
  'En la planilla: fecha como fecha, importe como número, el nombre como figura en el desplegable, «Anotó Caro desde la app» en Notas y las fórmulas de la fila en su lugar');
const m1 = r1.filas[0] || {};
ok(r1.filas.length === 1 && m1.mia === true && m1.por === 'Caro' && m1.quien === quien && m1.monto === 1234567.89 && m1.rama === 'TRANSITO' && m1.fila === 9 && !!m1.huella && m1.caso === 'Pérez Prueba' && !('notas' in m1), 'La respuesta trae su lista con la nueva: ' + J(m1));
const g1 = m.getFactGuia({ tok: 'Caro' }), p1 = g1.personas.filter(p => p.nombre === quien)[0];
ok(Math.abs((P0[0].resto - p1.resto) - 1234567.89) < 0.02 && g1.app === true && g1.personas.filter(p => p.nombre !== quien).every(p => Math.abs(p.resto - P0.filter(q => q.nombre === p.nombre)[0].resto) < 0.02),
  'En la guía, el margen de ' + quien + ' baja en el momento (' + pl(P0[0].resto) + ' → ' + pl(p1.resto) + ') y el de los demás queda igual');
ok(J(m.getFactAnotadas({ tok: 'Caro' }).filas) === J(r1.filas), 'getFactAnotadas trae lo mismo');

// 5. Factura repetida
const nEsc = HF.TRANSITO.escrituras;
const dup = m.saveFactAnotada({ tok: 'Caro', rama: 'TRANSITO', datos: datos({ caso: 'Otro nombre' }) });
const dup2 = m.saveFactAnotada({ tok: 'Caro', rama: 'TRANSITO', datos: datos({ fecha: dMas(-2), monto: 1234567.89 }) });
ok(!!dup.duplicado && !dup.ok && dup.duplicado.quien === quien && dup.duplicado.monto === 1234567.89 && dup.duplicado.fecha === hoy && dup.duplicado.caso === 'Pérez Prueba' && dup.duplicado.por === 'Caro' && !!dup2.duplicado && HF.TRANSITO.escrituras === nEsc,
  'Misma persona e importe (el mismo día o dos días antes): avisa y no escribe → ' + J(dup.duplicado));
const n3 = m.saveFactAnotada({ tok: 'Caro', rama: 'TRANSITO', datos: datos({ fecha: dMas(-3) }) });
const n4 = m.saveFactAnotada({ tok: 'Caro', rama: 'TRANSITO', datos: datos({ quien: otro, caso: '=HIPERVINCULO("x")', notas: 'Anotó Yohana desde la app', a: '', expte: '' }) });
const n5 = m.saveFactAnotada({ tok: 'Caro', rama: 'TRANSITO', datos: datos({ caso: 'Otro nombre' }), forzar: true });
const fs5 = filasDe('TRANSITO');
ok(n3.ok && n4.ok && n5.ok && fs5.length === 4 && J(fs5.map(x => x.fila)) === '[9,10,11,12]', 'Tres días antes, otra persona o «es otra» (forzar): se anotan (filas ' + fs5.map(x => x.fila).join(', ') + ')');
ok(fs5[2].v[col('TRANSITO', 'Cliente / caso')] === "'=HIPERVINCULO(\"x\")" && fs5[2].v[col('TRANSITO', 'Notas')] === 'Anotó Caro desde la app', 'Un texto que empieza con «=» queda como texto y en Notas no se puede hacer pasar por otra persona: ' + fs5[2].v[col('TRANSITO', 'Notas')]);

// 6. La contadora
const lY = m.getFactAnotadas({ tok: 'Yohana' });
ok(J(lY.ramas) === '["ART","LABORAL","TRANSITO"]' && lY.filas.length === 4 && lY.filas.every(o => o.por === 'Caro' && o.mia === false && !o.huella && o.rama === 'TRANSITO'), 'Yohana ve las ' + lY.filas.length + ' de Tránsito, con quién las anotó, y no las puede borrar');
const eBY = falla(() => m.saveFactAnotada({ tok: 'Yohana', rama: 'TRANSITO', borrar: true, fila: 9, huella: m1.huella }));
ok(/que anotaste vos/.test(eBY) && filasDe('TRANSITO').length === 4, 'Si igual lo pide, el motor no la deja: ' + eBY);
const conAlias = quienes('ART').filter(n => enPlanilla(n) !== n)[0]; // alguien que en el desplegable figura con otro nombre
const pY0 = m.getFacturacion({ tok: 'Yohana' }), a0 = pY0.personas.filter(p => p.nombre === conAlias)[0];
const rY = m.saveFactAnotada({ tok: 'Yohana', rama: 'ART', datos: { fecha: hoy, quien: conAlias, monto: 765432, caso: 'gómez prueba ana' } });
const fY = filasDe('ART')[0] || { v: [] };
ok(rY.ok && fY.v[col('ART', 'Quién facturó')] === enPlanilla(conAlias) && enPlanilla(conAlias) !== conAlias && fY.v[col('ART', 'Notas')] === 'Anotó Yohana desde la app' && fY.v[col('ART', 'Cliente / caso')] === 'GÓMEZ  Prueba Ana',
  'Yohana anota una de ART: el nombre va como figura en ese desplegable y el caso, escrito igual que en el proyectado («' + fY.v[col('ART', 'Cliente / caso')] + '»)');
const yA = rY.filas.filter(o => o.rama === 'ART')[0] || {};
ok(rY.filas.length === 5 && yA.mia === true && yA.quien === conAlias && !!yA.huella && rY.filas.filter(o => o.mia).length === 1, 'Su lista: las 5 cargadas en la app, la suya marcada como propia y con el nombre de la persona (no el del desplegable)');
const a1 = m.getFacturacion({ tok: 'Yohana' }).personas.filter(p => p.nombre === conAlias)[0];
ok(Math.abs((a0.resto - a1.resto) - 765432) < 0.02, 'En el panel, su margen baja: ' + pl(a0.resto) + ' → ' + pl(a1.resto));
const rL = m.saveFactAnotada({ tok: 'Yohana', rama: 'LABORAL', datos: { fecha: dMas(-1), quien: quienes('LABORAL')[0], monto: 5000, caso: 'Laboral de prueba' } });
ok(rL.ok && filasDe('LABORAL').length === 1 && rL.filas.length === 6 && rL.filas[0].fecha >= rL.filas[5].fecha, 'También en Laboral; la lista va de la más nueva a la más vieja');
ok(m.getFactAnotadas({ tok: 'Caro' }).filas.length === 4 && m.getFactAnotadas({ tok: 'Caro' }).filas.every(o => o.mia && o.rama === 'TRANSITO'), 'Caro sigue viendo solo las suyas');
const vcL = m.verComo('Caro', () => m.getFactAnotadas({ tok: 'Karim' }));
ok(vcL.filas.length === 4 && vcL.filas.every(o => o.mia), 'Administración, en «Ver como Caro», ve la lista de Caro (solo lectura)');

// 7. Borrar
const eH = falla(() => m.saveFactAnotada({ tok: 'Caro', rama: 'TRANSITO', borrar: true, fila: 9, huella: 'otra' }));
const eF = falla(() => m.saveFactAnotada({ tok: 'Caro', rama: 'TRANSITO', borrar: true, fila: 30, huella: m1.huella }));
const eJ = falla(() => m.saveFactAnotada({ tok: 'Juan', rama: 'TRANSITO', borrar: true, fila: 9, huella: m1.huella }));
ok(/tal como estaba/.test(eH) && /tal como estaba/.test(eF) && /las anotan quien las hace/.test(eJ) && filasDe('TRANSITO').length === 4, 'No borra si la fila cambió, si no existe o si lo pide otra persona');
const b1 = m.saveFactAnotada({ tok: 'Caro', rama: 'TRANSITO', borrar: true, fila: 9, huella: m1.huella });
const tr = filasDe('TRANSITO');
ok(b1.ok && b1.borrada.monto === 1234567.89 && b1.borrada.quien === quien && b1.filas.length === 3 && tr.length === 3 && tr[0].fila === 10 && !!HF.TRANSITO.getRange(9, 1 + col('TRANSITO', 'N°')).getFormulasR1C1()[0][0],
  'Caro borra la suya: quedan ' + tr.length + ' y la fila 9 conserva sus fórmulas');
const g2 = m.getFactGuia({ tok: 'Caro' }), p2 = g2.personas.filter(p => p.nombre === quien)[0];
ok(Math.abs((P0[0].resto - p2.resto) - 1234567.89 * 2) < 0.03, 'El margen de ' + quien + ' se recupera por esa factura (le quedan anotadas otras dos): ' + pl(p2.resto));
const r9 = m.saveFactAnotada({ tok: 'Caro', rama: 'TRANSITO', datos: datos({ monto: 250000, caso: 'Vuelve a la fila libre' }) });
ok(r9.ok && r9.fila === 9, 'La próxima factura ocupa la fila que quedó libre (fila ' + r9.fila + ')');

// 8. Una fecha anterior a lo último de la planilla de la contadora se anota, pero no vuelve a descontar
const gA = m.getFactGuia({ tok: 'Caro' }), pA = gA.personas.filter(p => p.nombre === otro)[0];
const rV = m.saveFactAnotada({ tok: 'Caro', rama: 'TRANSITO', datos: datos({ fecha: '2026-10-15', quien: otro, monto: 999000, caso: 'De octubre' }) });
const pB = m.getFactGuia({ tok: 'Caro' }).personas.filter(p => p.nombre === otro)[0];
ok(rV.ok && Math.abs(pA.resto - pB.resto) < 0.02, 'Una de antes del ' + gA.hasta + ' queda anotada y no cambia el margen (la contadora ya la tiene en su planilla)');

out.push(out.filter(x => x.indexOf('FALLA') === 0).length + ' fallas de ' + out.length);
console.log(out.join('\n'));
process.exit(out.some(x => x.indexOf('FALLA') === 0) ? 1 : 0);
