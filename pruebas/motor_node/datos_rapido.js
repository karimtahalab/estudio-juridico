// Respuestas del motor (finanzas del mes y de la semana, panel) armadas con el «mundo» de mentira de mundo_falso.js, para que el banco de la
// pantalla (pruebas/probar_rapido.py) pruebe con respuestas de la misma forma que las reales. Todo inventado; los nombres del equipo salen de
// la configuración del motor (por eso el archivo que sale no se sube: se genera cada vez).
// Uso: node pruebas/motor_node/datos_rapido.js <carpeta del motor> <salida.json> [yyyy-mm-dd de «hoy»]
const fs = require('fs');
const cargar = require('./cargar.js'), W = require('./mundo_falso.js');
const DIR = process.argv[2], SAL = process.argv[3], H = (process.argv[4] || '2026-11-05').split('-').map(Number);
const cfg = cargar(DIR), hoy = new Date(H[0], H[1] - 1, H[2], 11, 20), pad = n => ('0' + n).slice(-2);
const mes = hoy.getFullYear() + '-' + pad(hoy.getMonth() + 1);
const lunes = (() => { const d = new Date(hoy.getFullYear(), hoy.getMonth(), hoy.getDate()); d.setDate(d.getDate() - ((d.getDay() + 6) % 7)); return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); })();
const M = W.nuevoMundo(cfg.CONFIG, cfg.FACT_CFG_, { FACT_ARCA_: cfg.FACT_ARCA_, hoy: hoy });
const pedir = (fn, arg) => W.ejecutar(DIR, M, m => m[fn](Object.assign({}, arg)));
const ramas = Object.keys(cfg.CONFIG.FIN2), E = cfg.CONFIG.EQUIPO;
const admin = E.filter(e => e.rol === 'admin')[0].nombre, carga = E.filter(e => (e.finCarga || []).length)[0];
const out = { mes: mes, semana: lunes, fin2: {}, sem: {}, panel: {}, porQuien: {} };
ramas.forEach(r => { out.fin2[r] = pedir('getFin2', { tok: admin, rama: r, mes: mes }); out.sem[r] = pedir('getFin2', { tok: admin, rama: r, semana: lunes }); out.panel[r] = pedir('getFin2Panel', { tok: admin, rama: r }); });
out.panel.TODAS = pedir('getFin2Panel', { tok: admin, rama: 'TODAS' });
if (carga) out.porQuien[carga.nombre] = { rama: carga.finCarga[0], sem: pedir('getFin2', { tok: carga.nombre, rama: carga.finCarga[0], semana: lunes }) };
E.filter(e => e.rol !== 'admin' && (e.fin || []).length).forEach(e => { out.porQuien[e.nombre] = { rama: e.fin[0], mes: pedir('getFin2', { tok: e.nombre, rama: e.fin[0], mes: mes }) }; });
fs.writeFileSync(SAL, JSON.stringify(out));
console.log('listo', SAL, Object.keys(out.fin2).map(r => r + ' ' + JSON.stringify(out.fin2[r].resumen)).join(' · '), '· panel TODAS', (out.panel.TODAS.meses || []).length, 'meses');
