// Planilla de facturación INVENTADA (con la forma de la de la contadora) para probar el panel y la guía sin datos reales.
// Corre el código del motor (factCalcular_, factParaQuien_, factGuia_) en Node, con Google «de mentira» (cargar.js).
// Uso: node pruebas/motor_node/datos_fact.js <carpeta con Código.gs y Facturacion.gs> <salida.json> [normal|todos_llenos|sin_app]
// En la salida no queda ningún nombre de quien no es del equipo de la app ni ningún nombre completo: se cambian por inventados.
const cargar = require('./cargar.js');
const m = cargar(process.argv[2]);
const esc = process.argv[4] || 'normal';
const H = m.FACT_ARCA_.topes;
const { L, porPersona } = require('./planilla_contadora_falsa.js')(m, esc);
const meses = ['ENERO', 'FEBRERO', 'MARZO', 'ABRIL', 'MAYO', 'JUNIO', 'JULIO', 'AGOSTO', 'SEPTIEMBRE', 'OCTUBRE', 'NOVIEMBRE', 'DICIEMBRE'];
const hojas = m.FACT_CFG_.hojas;
// Facturas cargadas en la app después del corte (31/10): ya descuentan del margen. «Quién facturó»: por posición en FACT_CFG_.hojas
const alias = (m.CONFIG.FIN2_ALIAS || {}), comoEnPlanilla = n => (alias[n] && alias[n][0]) || n;
const app = { ramas: ['ART', 'LABORAL', 'TRANSITO'], errores: [], filas: esc === 'sin_app' ? [] : [
  { rama: 'ART', fecha: '2026-11-05', quien: hojas[9].nombre, monto: 2500000 }, { rama: 'ART', fecha: '2026-11-12', quien: comoEnPlanilla(hojas[4].nombre), monto: 1200000 },
  { rama: 'TRANSITO', fecha: '2026-11-18', quien: hojas[6].nombre, monto: 3100000 }, { rama: 'ART', fecha: '2026-09-10', quien: hojas[5].nombre, monto: 900000 } ] };
const panel = m.factCalcular_(L, [2026, 10, 30], null, app);
panel.act = '30/11 20:15';
const copia = o => JSON.parse(JSON.stringify(o));
let out = { panel: panel, porQuien: {}, guia: {} };
['Karim', 'Julián', 'Yohana', 'Mica', 'Cele', 'Juan'].forEach(n => { out.porQuien[n] = m.factParaQuien_(copia(panel), n); });
['Sol', 'Caro'].forEach(n => { out.guia[n] = m.factGuia_(copia(panel), m.factGuiaRamas_(n)); });

// Nombres: quien no es del equipo de la app pasa a llamarse con un nombre inventado, las pestañas pasan a «HOJA n» y los nombres completos se sacan
const equipo = m.CONFIG.EQUIPO.map(e => e.nombre), inventados = ['Alma', 'Bruno', 'Rita', 'Cora', 'Dora', 'Elio', 'Fina', 'Gil'];
const cambia = {}, hojaN = {};
hojas.forEach((h, n) => { if (equipo.indexOf(h.nombre) === -1 && !cambia[h.nombre]) cambia[h.nombre] = inventados[Object.keys(cambia).length]; hojaN[h.hoja] = 'HOJA ' + (n + 1); });
const completos = hojas.map(h => h.persona).concat(Object.keys(porPersona));
const texto = s => { Object.keys(cambia).forEach(k => { s = s.split(k).join(cambia[k]); }); return s; };
const limpiar = o => {
  if (Array.isArray(o)) return o.map(limpiar);
  if (o && typeof o === 'object') { const r = {}; Object.keys(o).forEach(k => { if (k === 'completo') return; r[k] = k === 'hoja' && hojaN[o[k]] ? hojaN[o[k]] : limpiar(o[k]); }); return r; }
  return typeof o === 'string' ? texto(o) : o;
};
out = limpiar(out);
const final = JSON.stringify(out);
completos.concat(Object.keys(cambia)).forEach(n => { if (final.toUpperCase().indexOf(String(n).toUpperCase()) !== -1) throw new Error('Quedó un nombre que no tenía que quedar en la salida.'); });
require('fs').writeFileSync(process.argv[3], final);
if (process.argv[5] !== 'callado') {
  console.log('tope', out.panel.tope, 'hasta', out.panel.hasta, 'personas', out.panel.personas.map(p => p.nombre + ' ' + Math.round(p.resto / 1e5) / 10 + 'M ' + p.estado + ' [' + p.ramas.join(',') + ']').join(' | '));
  console.log('GUIA Sol :', JSON.stringify(out.guia.Sol));
  console.log('GUIA Caro:', JSON.stringify(out.guia.Caro));
}
