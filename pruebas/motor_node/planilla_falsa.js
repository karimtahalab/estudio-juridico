// Una planilla de Google «de mentira», en memoria, con lo justo para que el motor lea y escriba una tabla (fin2Tabla_, fin2Escribir_, fin2Borrar_…).
// Sirve para probar en Node lo que escribe la app sin tocar ninguna planilla. Las fechas se guardan como Date, igual que en Google.
// hoja({ nombre, encabezados: fila (1..n), titulos: [...], desdeCol: columna (1..n) del primer título, formulas: { título: 'R1C1' }, listas: { título: [opciones] }, filasConFormula: cuántas filas traen las fórmulas ya puestas })
const pad = n => ('0' + n).slice(-2);
function hoja(def) {
  const max = { filas: def.maxFilas || 200 }, c0 = def.desdeCol || 2, ancho = c0 - 1 + def.titulos.length;
  const V = [], F = [];   // valores y fórmulas, por fila (base 0)
  const fila = r => { while (V.length < r) { V.push(new Array(ancho).fill('')); F.push(new Array(ancho).fill('')); } };
  fila(def.encabezados);
  def.titulos.forEach((t, i) => { V[def.encabezados - 1][c0 - 1 + i] = t; });
  const colDe = t => c0 - 1 + def.titulos.indexOf(t);
  const nForm = def.filasConFormula === undefined ? 40 : def.filasConFormula;
  for (let r = def.encabezados + 1; r <= def.encabezados + nForm; r++) { fila(r); Object.keys(def.formulas || {}).forEach(t => { F[r - 1][colDe(t)] = def.formulas[t]; }); }
  const txt = v => v instanceof Date ? pad(v.getDate()) + '/' + pad(v.getMonth() + 1) + '/' + v.getFullYear() : (v === null || v === undefined ? '' : String(v));
  // Una fórmula se «calcula» así: vale algo solo si la fila tiene datos cargados (como el N° y el Mes de las planillas reales)
  const calc = (r, c) => F[r][c] ? (V[r].some((v, j) => v !== '' && !F[r][j]) ? '#' : '') : V[r][c];
  const sh = {
    getName: () => def.nombre,
    getMaxRows: () => max.filas,
    getLastColumn: () => ancho,
    getLastRow: () => { for (let r = V.length; r >= 1; r--) if (V[r - 1].some(v => v !== '') || F[r - 1].some(Boolean)) return r; return 0; },
    insertRowsAfter: (r, n) => { max.filas += n; },
    getRange: (r, c, nr, nc) => {
      nr = nr || 1; nc = nc || 1; fila(r + nr - 1);
      const cada = f => { const o = []; for (let i = 0; i < nr; i++) { const x = []; for (let j = 0; j < nc; j++) x.push(f(r - 1 + i, c - 1 + j)); o.push(x); } return o; };
      return {
        getValues: () => cada((i, j) => j < ancho ? calc(i, j) : ''),
        getDisplayValues: () => cada((i, j) => j < ancho ? txt(calc(i, j)) : ''),
        getValue: () => calc(r - 1, c - 1),
        getDisplayValue: () => txt(calc(r - 1, c - 1)),
        getFormulasR1C1: () => cada((i, j) => j < ancho ? F[i][j] : ''),
        setValue: v => { if (r > max.filas) throw new Error('fila fuera de la hoja'); V[r - 1][c - 1] = v; F[r - 1][c - 1] = ''; sh.escrituras++; },
        setFormulaR1C1: f => { F[r - 1][c - 1] = f; sh.escrituras++; },
        getDataValidation: () => {
          const t = def.titulos[c - c0], ops = (def.listas || {})[t];
          return ops ? { getCriteriaType: () => 'LISTA', getCriteriaValues: () => [ops.slice()] } : null;
        }
      };
    },
    escrituras: 0,
    // para mirar desde la prueba
    _filas: () => V.slice(def.encabezados).map((v, i) => ({ fila: def.encabezados + 1 + i, v: v.slice(), f: F[def.encabezados + i].slice() })).filter(x => x.v.some(y => y !== '')),
    _col: colDe
  };
  return sh;
}
function planilla(id, hojas) {
  const porNombre = {}; hojas.forEach(h => { porNombre[h.getName()] = h; });
  return { getId: () => id, getSheetByName: n => porNombre[n] || null, getSpreadsheetTimeZone: () => 'America/Argentina/Mendoza', getSheets: () => hojas };
}
module.exports = { hoja, planilla };
