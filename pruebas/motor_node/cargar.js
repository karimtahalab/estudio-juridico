// Carga el motor (Código.gs + Facturacion.gs) en Node con Google "de mentira", para probar las cuentas sin tocar nada real.
const fs = require('fs'), vm = require('vm'), path = require('path');
module.exports = function cargar(dir) {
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
    CacheService: { getScriptCache: () => ({ get: () => null, getAll: () => ({}), put: () => {}, putAll: () => {}, remove: () => {} }) },
    PropertiesService: { getScriptProperties: () => ({ getProperty: () => null, getProperties: () => ({}), getKeys: () => [], setProperty: () => {}, deleteProperty: () => {} }) },
    LockService: { getScriptLock: () => ({ tryLock: () => true, releaseLock: () => {} }) },
    Session: { getActiveUser: () => ({ getEmail: () => '' }), getEffectiveUser: () => ({ getEmail: () => '' }) },
    SpreadsheetApp: {}, DriveApp: {}, UrlFetchApp: {}, ContentService: {}, HtmlService: {}, ScriptApp: {}, MailApp: {}, Sheets: {}
  };
  vm.createContext(sandbox);
  const src = ['Código.gs', 'Facturacion.gs'].map(f => fs.readFileSync(path.join(dir, f), 'utf8')).join('\n;\n') +
    '\n;this.__m = { CONFIG, FACT_CFG_, FACT_ARCA_, perm_, factCalcular_, factGuia_, factGuiaRamas_, factFiltrar_, factParaQuien_, factRamasDe_, factPuede_, norm_, VER_COMO_FNS_, equipoPorNombre_, fin2Ramas_, fin2Modo_, segPuede_, RAMAS_TODAS_ };';
  vm.runInContext(src, sandbox, { filename: 'motor.js' });
  return sandbox.__m;
};
