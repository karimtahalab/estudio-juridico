// Planillas de Google «de mentira» para probar en Node las lecturas del motor por los dos caminos:
// el de siempre (SpreadsheetApp) y el de la API de Sheets (UrlFetchApp.fetchAll). Las dos caras salen de las mismas celdas.
// Nada de esto toca Google. Los datos que se cargan acá son inventados.
//
// Celda: undefined (vacía) o { v: valor sin formato (número, texto, true/false; las fechas, su número de serie), d: lo que se ve,
//        fecha: true si es fecha u hora, val: desplegable { lista: [...] } o { rango: 'Hoja!B2:B9' }, formula: true (fórmula que da vacío) }
const pad = n => ('0' + n).slice(-2);
const MS_DIA = 86400000;

// ---- husos de verdad (con Intl) ----
function offMin(tz, ms) { // minutos respecto de UTC en ese instante
  const p = new Intl.DateTimeFormat('en-US', { timeZone: tz, hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric', second: 'numeric' })
    .formatToParts(new Date(ms)).reduce((o, x) => { o[x.type] = x.value; return o; }, {});
  const comoUtc = Date.UTC(+p.year, +p.month - 1, +p.day, +p.hour, +p.minute, +p.second);
  return Math.round((comoUtc - Math.floor(ms / 1000) * 1000) / 60000);
}
function formatDate(d, tz, f) {
  const ms = d.getTime();
  if (isNaN(ms)) throw new Error('Fecha inválida');
  const o = offMin(tz, ms), x = new Date(ms + o * 60000);
  const Y = x.getUTCFullYear(), M = x.getUTCMonth() + 1, D = x.getUTCDate(), h = x.getUTCHours(), m = x.getUTCMinutes(), s = x.getUTCSeconds();
  const z = (o < 0 ? '-' : '+') + pad(Math.floor(Math.abs(o) / 60)) + pad(Math.abs(o) % 60);
  return f.replace(/'([^']*)'|yyyy|MM|dd|HH|mm|ss|Z|\bM\b|\bd\b|\bH\b/g, (t, lit) => lit !== undefined ? lit :
    ({ yyyy: Y, MM: pad(M), dd: pad(D), HH: pad(h), mm: pad(m), ss: pad(s), Z: z, M: M, d: D, H: h })[t]);
}
// Hora de pared (número de serie) en un huso → instante: lo que devuelve getValues() de verdad
function serialAInstante(serial, tz) {
  const pared = Math.round((serial - 25569) * MS_DIA);
  let t = pared - offMin(tz, pared) * 60000;
  t = pared - offMin(tz, t) * 60000; // segunda pasada: con el desfase del instante de verdad
  return t;
}

// ---- celdas ----
const N = (v, d) => ({ v: v, d: d === undefined ? String(v) : d });
const T = v => ({ v: String(v), d: String(v) });
const B = v => ({ v: !!v, d: v ? 'TRUE' : 'FALSE' });
const P = (v, d) => ({ v: v, d: d || ('$ ' + Math.round(v).toLocaleString('es-AR')) });
const FECHA = (ymd, hms) => { // 'yyyy-MM-dd' y, si se quiere, 'HH:mm:ss'
  const a = ymd.split('-').map(Number), h = (hms || '00:00:00').split(':').map(Number);
  const serial = (Date.UTC(a[0], a[1] - 1, a[2], h[0], h[1], h[2] || 0)) / MS_DIA + 25569;
  return { v: serial, d: pad(a[2]) + '/' + pad(a[1]) + '/' + a[0] + (hms ? ' ' + hms : ''), fecha: true };
};
const FORM = () => ({ v: '', d: '', formula: true }); // fórmula que da vacío: cuenta para getLastRow pero la API no la trae

function a1Col(s) { let n = 0; s.toUpperCase().split('').forEach(ch => { n = n * 26 + ch.charCodeAt(0) - 64; }); return n; }
// 'A2:M' · '1:80' · 'C13' · 'A1:BH100' · '' (toda la hoja) → { r1, c1, r2, c2 } (base 1; Infinity = hasta el final)
function a1Rango(s) {
  if (!s) return { r1: 1, c1: 1, r2: Infinity, c2: Infinity };
  const p = s.replace(/\$/g, '').split(':'), de = x => { const m = /^([A-Za-z]*)(\d*)$/.exec(x); if (!m) throw new Error('rango raro: ' + s); return { c: m[1] ? a1Col(m[1]) : 0, r: m[2] ? +m[2] : 0 }; };
  const a = de(p[0]), b = p[1] ? de(p[1]) : a;
  return { r1: a.r || 1, c1: a.c || 1, r2: b.r || Infinity, c2: b.c || Infinity };
}
// "'Hoja con ''comilla'''!A1:B2" → { hoja, rango }
function partirRango(txt) {
  let hoja, resto;
  if (txt.charAt(0) === "'") { let i = 1; hoja = ''; while (i < txt.length) { if (txt.charAt(i) === "'") { if (txt.charAt(i + 1) === "'") { hoja += "'"; i += 2; continue; } break; } hoja += txt.charAt(i); i++; } resto = txt.slice(i + 1); }
  else { const k = txt.indexOf('!'); hoja = k === -1 ? txt : txt.slice(0, k); resto = k === -1 ? '' : txt.slice(k); }
  return { hoja: hoja, rango: resto.charAt(0) === '!' ? resto.slice(1) : resto };
}

let ID_HOJA = 1000;
function crearHoja(nombre, o) {
  o = o || {};
  const C = []; // C[fila][col] (base 0)
  const H = { nombre: nombre, id: o.id || ID_HOJA++, oculta: !!o.oculta, maxFilas: o.maxFilas || 1000, maxCols: o.maxCols || 26, escrituras: 0, lecturas: 0, C: C };
  H.pon = (r, c, cel) => { while (C.length < r) C.push([]); C[r - 1][c - 1] = cel; return H; };
  H.fila = (r, c0, cels) => { cels.forEach((cel, i) => { if (cel !== null && cel !== undefined) H.pon(r, c0 + i, cel); }); return H; };
  H.cel = (r, c) => (C[r - 1] || [])[c - 1];
  const tiene = cel => !!cel && (cel.formula || cel.v !== '');
  H.ultFila = () => { for (let r = C.length; r >= 1; r--) if ((C[r - 1] || []).some(tiene)) return r; return 0; };
  H.ultCol = () => { let m = 0; C.forEach(row => { for (let c = (row || []).length; c >= 1; c--) if (tiene(row[c - 1])) { if (c > m) m = c; break; } }); return m; };
  return H;
}
function crearPlanilla(id, tz, hojas) {
  const S = { id: id, tz: tz || 'America/Argentina/Mendoza', hojas: hojas || [], abierta: 0 };
  S.hoja = n => S.hojas.filter(h => h.nombre === n)[0] || null;
  return S;
}

// ---- cara SpreadsheetApp ----
function caraHoja(S, H) {
  const valor = cel => { if (!cel || cel.v === '' || cel.v === undefined) return ''; return cel.fecha ? new Date(serialAInstante(cel.v, S.tz)) : cel.v; };
  const visto = cel => (cel ? String(cel.d === undefined ? '' : cel.d) : '');
  const celdaDe = v => v instanceof Date ? { v: (v.getTime() + offMin(S.tz, v.getTime()) * 60000) / MS_DIA + 25569, d: formatDate(v, S.tz, 'dd/MM/yyyy HH:mm'), fecha: true } : { v: v, d: String(v) };
  const rango = (r, c, nr, nc) => {
    if (!(r >= 1 && c >= 1 && nr >= 1 && nc >= 1)) throw new Error('El rango no es válido');
    const cada = f => { H.lecturas++; const o = []; for (let i = 0; i < nr; i++) { const x = []; for (let j = 0; j < nc; j++) x.push(f(H.cel(r + i, c + j))); o.push(x); } return o; };
    return {
      getValues: () => cada(valor), getDisplayValues: () => cada(visto),
      getValue: () => cada(valor)[0][0], getDisplayValue: () => cada(visto)[0][0],
      getRow: () => r, getColumn: () => c, getNumRows: () => nr, getNumColumns: () => nc,
      // Una fecha se guarda como en Google: el número de serie de la hora de pared en el huso de la planilla
      setValue: v => { H.escrituras++; const prev = H.cel(r, c), nu = celdaDe(v); if (prev && prev.val) nu.val = prev.val; H.pon(r, c, nu); },
      setValues: vs => { H.escrituras++; vs.forEach((row, i) => row.forEach((v, j) => H.pon(r + i, c + j, celdaDe(v)))); return rango(r, c, nr, nc); },
      setFontWeight: () => rango(r, c, nr, nc), setNumberFormat: () => rango(r, c, nr, nc), setBackground: () => rango(r, c, nr, nc), setNote: () => rango(r, c, nr, nc),
      getFormulasR1C1: () => cada(cel => (cel && cel.formula ? '=FORMULA' : '')), setFormulaR1C1: () => { H.escrituras++; if (!H.cel(r, c) || H.cel(r, c).v === '') H.pon(r, c, { v: '', d: '', formula: true }); },
      getDataValidation: () => {
        H.lecturas++;
        const cel = H.cel(r, c), val = cel && cel.val;
        if (!val) return null;
        if (val.lista) return { getCriteriaType: () => 'LISTA', getCriteriaValues: () => [val.lista.slice()] };
        if (val.rango) { const p = partirRango(val.rango), h2 = S.hoja(p.hoja) || H, q = a1Rango(p.rango); return { getCriteriaType: () => 'RANGO', getCriteriaValues: () => [caraHoja(S, h2).getRange(q.r1, q.c1, q.r2 - q.r1 + 1, q.c2 - q.c1 + 1)] }; }
        return { getCriteriaType: () => 'OTRA', getCriteriaValues: () => [] };
      }
    };
  };
  return {
    getName: () => H.nombre, getSheetName: () => H.nombre, getSheetId: () => H.id, isSheetHidden: () => H.oculta,
    getLastRow: () => { H.lecturas++; return H.ultFila(); }, getLastColumn: () => { H.lecturas++; return H.ultCol(); },
    getMaxRows: () => H.maxFilas, getMaxColumns: () => H.maxCols,
    // getRange('B2:B') (para poner formatos): se traduce a números; hasta el final = hasta la última fila de la hoja
    getRange: (r, c, nr, nc) => { if (typeof r === 'string') { const g = a1Rango(r); return rango(g.r1, g.c1, (g.r2 === Infinity ? H.maxFilas : g.r2) - g.r1 + 1, (g.c2 === Infinity ? H.maxCols : g.c2) - g.c1 + 1); } return rango(r, c, nr === undefined ? 1 : nr, nc === undefined ? 1 : nc); },
    deleteRow: r => { H.escrituras++; H.C.splice(r - 1, 1); }, setColumnWidth: () => {},
    getDataRange: () => rango(1, 1, Math.max(H.ultFila(), 1), Math.max(H.ultCol(), 1)),
    appendRow: vs => { H.escrituras++; const r = H.ultFila() + 1; vs.forEach((v, j) => H.pon(r, j + 1, celdaDe(v))); },
    setFrozenRows: () => {}, insertRowsAfter: (r, n) => { H.maxFilas += n; }
  };
}
function caraPlanilla(S) {
  return {
    getId: () => S.id, getSpreadsheetTimeZone: () => S.tz,
    getSheetByName: n => { const h = S.hoja(n); return h ? caraHoja(S, h) : null; },
    getSheets: () => S.hojas.map(h => caraHoja(S, h)),
    insertSheet: n => { const h = crearHoja(n); S.hojas.push(h); return caraHoja(S, h); }
  };
}

// ---- cara API ----
// Devuelve { code, body } como la API de Sheets. planillas: { id: planilla }
function api(planillas, url, estado) {
  estado = estado || {};
  estado.pedidos = (estado.pedidos || 0) + 1;
  (estado.urls = estado.urls || []).push(url);
  if (estado.caida) return { code: 500, body: '{"error":{"code":500}}' };
  if (estado.tope > 0) { estado.tope--; return { code: 429, body: '{"error":{"code":429,"status":"RESOURCE_EXHAUSTED"}}' }; } // Google cortando por cupo
  const m = /\/v4\/spreadsheets\/([^/?]+)(\/values:batchGet|\/values\/([^?]+))?\?(.*)$/.exec(url);
  if (!m) return { code: 404, body: '{}' };
  const S = planillas[m[1]];
  if (!S) return { code: 404, body: '{"error":{"code":404}}' };
  if (estado.caidaDe && estado.caidaDe[S.id]) return { code: 500, body: '{"error":{"code":500}}' };
  const q = {}; m[4].split('&').forEach(kv => { const i = kv.indexOf('='), k = decodeURIComponent(kv.slice(0, i)), v = decodeURIComponent(kv.slice(i + 1)); (q[k] = q[k] || []).push(v); });
  const uno = k => (q[k] || [])[0];
  const mal = { code: 400, body: '{"error":{"code":400,"message":"Unable to parse range"}}' };
  const valores = (txt, render, fechas) => {
    const p = partirRango(txt), H = S.hoja(p.hoja);
    if (!H) return null;
    const g = a1Rango(p.rango), r2 = Math.min(g.r2, H.C.length), filas = [];
    for (let r = g.r1; r <= r2; r++) {
      const row = [], c2 = Math.min(g.c2, (H.C[r - 1] || []).length);
      for (let c = g.c1; c <= c2; c++) {
        const cel = H.cel(r, c);
        let x = '';
        if (cel && cel.v !== '' && cel.v !== undefined) x = render === 'FORMATTED_VALUE' ? String(cel.d) : (cel.fecha && fechas === 'FORMATTED_STRING' ? String(cel.d) : cel.v);
        else if (cel && render === 'FORMATTED_VALUE' && cel.d) x = String(cel.d);
        row.push(x);
      }
      while (row.length && row[row.length - 1] === '') row.pop();
      filas.push(row);
    }
    while (filas.length && !filas[filas.length - 1].length) filas.pop();
    const o = { range: txt, majorDimension: 'ROWS' };
    if (filas.length) o.values = filas;
    return o;
  };
  if (m[2] === '/values:batchGet') {
    const vr = (q.ranges || []).map(t => valores(t, uno('valueRenderOption') || 'FORMATTED_VALUE', uno('dateTimeRenderOption') || 'SERIAL_NUMBER'));
    if (vr.some(x => !x)) return mal;
    return { code: 200, body: JSON.stringify({ spreadsheetId: S.id, valueRanges: vr }) };
  }
  if (m[2]) { // /values/{rango}
    const v = valores(decodeURIComponent(m[3]), uno('valueRenderOption') || 'FORMATTED_VALUE', uno('dateTimeRenderOption') || 'SERIAL_NUMBER');
    return v ? { code: 200, body: JSON.stringify(v) } : mal;
  }
  const fields = uno('fields') || '', out = {};
  if (/properties\.timeZone/.test(fields)) out.properties = { timeZone: S.tz };
  if (/dataValidation/.test(fields)) {
    out.sheets = [];
    for (const t of (q.ranges || [])) {
      const p = partirRango(t), H = S.hoja(p.hoja);
      if (!H) return mal;
      const g = a1Rango(p.rango), rowData = [], r2 = Math.min(g.r2, H.C.length);
      for (let r = g.r1; r <= r2; r++) {
        const vals = [], c2 = Math.min(g.c2, (H.C[r - 1] || []).length);
        for (let c = g.c1; c <= c2; c++) {
          const cel = H.cel(r, c), val = cel && cel.val;
          vals.push(!val ? {} : { dataValidation: { condition: val.lista ? { type: 'ONE_OF_LIST', values: val.lista.map(x => ({ userEnteredValue: x })) } : (val.rango ? { type: 'ONE_OF_RANGE', values: [{ userEnteredValue: '=' + val.rango }] } : { type: 'BOOLEAN' }), showCustomUi: true } });
        }
        while (vals.length && !vals[vals.length - 1].dataValidation) vals.pop();
        rowData.push(vals.length ? { values: vals } : {});
      }
      while (rowData.length && !rowData[rowData.length - 1].values) rowData.pop();
      const d = {}; if (g.r1 > 1) d.startRow = g.r1 - 1; if (g.c1 > 1) d.startColumn = g.c1 - 1; if (rowData.length) d.rowData = rowData;
      out.sheets.push({ properties: { title: H.nombre }, data: [d] });
    }
  } else if (/sheets\.properties/.test(fields)) {
    out.sheets = S.hojas.map(h => ({ properties: { sheetId: h.id, title: h.nombre, hidden: h.oculta || undefined } }));
  }
  return { code: 200, body: JSON.stringify(out) };
}

module.exports = { offMin, formatDate, serialAInstante, N, T, B, P, FECHA, FORM, crearHoja, crearPlanilla, caraPlanilla, caraHoja, api, a1Rango, partirRango };
