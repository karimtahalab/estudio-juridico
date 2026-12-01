// Carga el motor (Código.gs + Facturacion.gs) en Node con Google "de mentira", para probar las cuentas sin tocar nada real.
const fs = require('fs'), vm = require('vm'), path = require('path');
// opts (opcional): { planillas: { id: planilla de mentira (ver planilla_falsa.js) }, cache: true (una caché que guarda de verdad), exporta: 'más nombres del motor' }
//   sandbox: { … } cosas de Google de mentira que reemplazan a las de acá · despues: código que corre al final, dentro del motor
module.exports = function cargar(dir, opts) {
  opts = opts || {};
  const mem = {};
  const cacheViva = { get: k => (k in mem ? mem[k] : null), getAll: ks => { const o = {}; ks.forEach(k => { if (k in mem) o[k] = mem[k]; }); return o; },
    put: (k, v) => { mem[k] = String(v); }, putAll: o => { Object.keys(o).forEach(k => { mem[k] = String(o[k]); }); }, remove: k => { delete mem[k]; }, removeAll: ks => { ks.forEach(k => { delete mem[k]; }); },
    _mem: mem };
  const pad = n => ('0' + n).slice(-2);
  const sandbox = {
    console, JSON, Math, Date, Object, Array, String, Number, isFinite, isNaN, parseInt, parseFloat, RegExp, Error,
    Utilities: {
      formatDate: (d, tz, f) => { // alcanza para los formatos que usa Facturación
        const x = new Date(d.getTime() - 3 * 3600000); // Mendoza (UTC-3)
        const Y = x.getUTCFullYear(), M = x.getUTCMonth() + 1, D = x.getUTCDate(), h = x.getUTCHours(), m = x.getUTCMinutes();
        return f.replace('yyyy', Y).replace('MM', pad(M)).replace('dd', pad(D)).replace('HH', pad(h)).replace('mm', pad(m)).replace(/\bM\b/, M).replace(/\bd\b/, D);
      },
      getUuid: () => 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee'
    },
    CacheService: { getScriptCache: () => (opts.cache ? cacheViva : { get: () => null, getAll: () => ({}), put: () => {}, putAll: () => {}, remove: () => {} }) },
    PropertiesService: { getScriptProperties: () => ({ getProperty: () => null, getProperties: () => ({}), getKeys: () => [], setProperty: () => {}, deleteProperty: () => {} }) },
    LockService: { getScriptLock: () => ({ tryLock: () => true, releaseLock: () => {} }) },
    Session: { getActiveUser: () => ({ getEmail: () => '' }), getEffectiveUser: () => ({ getEmail: () => '' }) },
    SpreadsheetApp: opts.planillas ? { openById: id => { if (!opts.planillas[id]) throw new Error('Planilla de mentira sin armar: ' + id); return opts.planillas[id]; }, flush: () => {},
      DataValidationCriteria: { VALUE_IN_LIST: 'LISTA', VALUE_IN_RANGE: 'RANGO' } } : {},
    DriveApp: {}, UrlFetchApp: {}, ContentService: {}, HtmlService: {}, ScriptApp: {}, MailApp: {}, Sheets: {}
  };
  Object.assign(sandbox, opts.sandbox || {}); // para una prueba que trae su propio Google de mentira (ver modelo_google.js)
  vm.createContext(sandbox);
  const src = ['Código.gs', 'Facturacion.gs'].map(f => fs.readFileSync(path.join(dir, f), 'utf8')).join('\n;\n') +
    // Lo que no exista en ese motor (una versión más vieja, el del entorno de prueba) simplemente no se exporta
    '\n;this.__m = {}; ' + JSON.stringify(('CONFIG, FACT_CFG_, FACT_ARCA_, perm_, factCalcular_, factGuia_, factGuiaRamas_, factFiltrar_, factParaQuien_, factRamasDe_, factPuede_, norm_, VER_COMO_FNS_, equipoPorNombre_, fin2Ramas_, fin2Modo_, segPuede_, RAMAS_TODAS_' +
      (opts.exporta ? ', ' + opts.exporta : '')).split(',').map(x => x.trim()).filter(Boolean)) + '.forEach(function (n) { try { this.__m[n] = eval(n); } catch (e) { /* no está en este motor */ } }, this);' + (opts.despues || '');
  vm.runInContext(src, sandbox, { filename: 'motor.js' });
  return sandbox.__m;
};
