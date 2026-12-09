// Prueba de la lógica de rid.gs fuera de Apps Script, con CacheService, LockService y Utilities de mentira (reloj propio).
const fs = require('fs'), vm = require('vm'), crypto = require('crypto');
let ahora = 1e12, bien = 0, mal = 0;
const ok = (c, t, x) => { c ? bien++ : mal++; console.log((c ? 'OK    ' : 'FALLA ') + t + (c ? '' : ' → ' + JSON.stringify(x))); };
function entorno() {
  const mem = {}; const hooks = { alDormir: null, candadoFalla: false, getFalla: false, putFalla: null, puts: 0, candados: 0 };
  const vivo = k => { const e = mem[k]; if (!e) return null; if (e.vence <= ahora) { delete mem[k]; return null; } return e.v; };
  const cache = {
    get: k => { if (hooks.getFalla) throw new Error('Service error: Cache'); return vivo(k); },
    getAll: ks => { const o = {}; ks.forEach(k => { const v = vivo(k); if (v !== null) o[k] = v; }); return o; },
    put: (k, v, seg) => { hooks.puts++; if (hooks.putFalla && hooks.putFalla(k, v)) throw new Error('Service error: Cache'); if (Buffer.byteLength(String(v), 'utf8') > 100000) throw new Error('Argumento demasiado grande: value'); if (k.length > 250) throw new Error('clave larga'); mem[k] = { v: String(v), vence: ahora + (seg || 600) * 1000 }; },
    putAll: (m, seg) => { Object.keys(m).forEach(k => cache.put(k, m[k], seg)); },
    remove: k => { delete mem[k]; } };
  const ctx = { CacheService: { getScriptCache: () => cache },
    LockService: { getUserLock: () => ({ tryLock: () => { hooks.candados++; if (hooks.candadoFalla) throw new Error('sin candado'); return true; }, releaseLock: () => {} }) },
    Utilities: { sleep: ms => { ahora += ms; if (hooks.alDormir) hooks.alDormir(cache); },
      DigestAlgorithm: { MD5: 'md5' }, Charset: { UTF_8: 'utf8' },
      computeDigest: (alg, s) => Array.from(crypto.createHash('md5').update(s, 'utf8').digest()),
      base64EncodeWebSafe: b => Buffer.from(b).toString('base64').replace(/\+/g, '-').replace(/\//g, '_') },
    Date: class extends Date { static now() { return ahora; } }, JSON, String, Number, isFinite, Math, console };
  vm.createContext(ctx); vm.runInContext(fs.readFileSync(__dirname + '/rid.gs', 'utf8') + '\nthis.ridCorrer_ = ridCorrer_;', ctx);
  const claves = () => Object.keys(mem).filter(k => vivo(k) !== null);
  // run(rid, t, f, fn, arg): como lo llama doPost
  const run = (rid, t, f, fn, arg) => ctx.ridCorrer_({ rid: rid, t: t, fn: fn || 'agendar', arg: arg === undefined ? { id: 'L1', tok: 'abc', who: 'Pri' } : arg }, f);
  return { run, cache, mem, hooks, claves, clave: () => claves().filter(k => !/:\d+$/.test(k))[0] };
}
// 1. primera copia ejecuta y guarda; la segunda recibe lo mismo sin ejecutar
{ const E = entorno(); let n = 0; const f = () => ({ id: 'L1', fase: 'A', n: ++n });
  const a = E.run('abcdefgh1234', ahora, f), b = E.run('abcdefgh1234', ahora, f);
  ok(a.ok && a.data.n === 1 && !a.rep, '1: la primera copia se ejecuta', a);
  ok(b.ok && b.data.n === 1 && b.rep === 1 && n === 1, '1: la segunda recibe la misma respuesta y no se ejecuta de nuevo', [b, n]);
  ok(E.hooks.candados === 1, '1: el candado corto se toma una sola vez (la copia no lo necesita)', E.hooks.candados); }
// 2. otro número: se ejecuta aparte
{ const E = entorno(); let n = 0; const f = () => ++n; E.run('numero-uno-0001', ahora, f); const b = E.run('numero-dos-0002', ahora, f);
  ok(b.data === 2 && n === 2, '2: con otro número se ejecuta', [b, n]); }
// 3. sin número o con número raro: como siempre (se ejecuta cada vez)
{ const E = entorno(); let n = 0; const f = () => ++n; E.run('', 0, f); E.run(undefined, 0, f); E.run('corto', 0, f); E.run('con espacios y ñ', 0, f);
  ok(n === 4 && E.claves().length === 0, '3: sin número válido se ejecuta siempre y no se guarda nada', [n, E.claves()]); }
// 4. si falla, el error también queda guardado: las demás copias reciben ese mismo error y no lo ejecutan
{ const E = entorno(); let n = 0; const f = () => { n++; if (n === 1) throw new Error('La planilla está ocupada, probá de nuevo en unos segundos.'); return 'bien'; };
  let err = ''; try { E.run('falla-primero-01', ahora, f); } catch (e) { err = e.message; }
  const b = E.run('falla-primero-01', ahora, f), c = E.run('falla-primero-01', ahora + 60000, f);
  ok(/ocupada/.test(err) && !b.ok && /ocupada/.test(b.error) && b.rep === 1 && !c.ok && n === 1, '4: el error sale como siempre (se lanza) y las demás copias reciben ese mismo error sin ejecutar', [err, b, n]);
  const d = E.run('otro-numero-00001', ahora, f);
  ok(d.ok && d.data === 'bien' && n === 2, '4: con un número nuevo (la persona lo intenta de nuevo) se ejecuta', [d, n]); }
// 5. copia vieja (más de 2 minutos): no se ejecuta
{ const E = entorno(); let n = 0; const f = () => ++n; const a = E.run('copia-vieja-0001', ahora - 121000, f);
  ok(!a.ok && /^VIEJO\|/.test(a.error) && n === 0 && E.claves().length === 0, '5: una copia de hace más de 2 minutos no se ejecuta', [a, n]);
  const b = E.run('copia-vieja-0001', ahora - 119000, f); ok(b.ok && n === 1, '5: una de 119 s sí', b); }
// 6. copia vieja de algo que ya se hizo: recibe la respuesta guardada
{ const E = entorno(); let n = 0; const f = () => ++n; E.run('ya-hecho-000001', ahora, f); const b = E.run('ya-hecho-000001', ahora - 500000, f);
  ok(b.ok && b.rep === 1 && n === 1, '6: si ya estaba hecho, una copia vieja recibe la respuesta guardada', b); }
// 7. sin hora (t): no se controla la antigüedad
{ const E = entorno(); let n = 0; const a = E.run('sin-hora-000001', undefined, () => ++n); ok(a.ok && n === 1, '7: sin hora se ejecuta', a); }
// 8. otra copia lo está haciendo y termina a los 3 s: esta espera y recibe esa respuesta
{ const E = entorno(); let n = 0, d = 0; E.run('en-curso-000001', ahora, () => 0); const k = E.clave(); E.cache.put(k, 'P', 600);
  E.hooks.alDormir = c => { if (++d === 8) c.put(k, JSON.stringify({ ok: true, data: 'la de la primera' }), 600); };
  const t0 = ahora, b = E.run('en-curso-000001', ahora, () => ++n);
  ok(b.ok && b.data === 'la de la primera' && b.rep === 1 && n === 0 && ahora - t0 < 4000, '8: espera a la primera copia y devuelve su respuesta sin ejecutar', [b, n, ahora - t0]); }
// 8b. una copia vieja que encuentra a otra en curso también la espera (no hay nada que ejecutar)
{ const E = entorno(); let n = 0, d = 0; E.run('vieja-en-curso-1', ahora, () => 0); const k = E.clave(); E.cache.put(k, 'P', 600);
  E.hooks.alDormir = c => { if (++d === 3) c.put(k, JSON.stringify({ ok: true, data: 'hecha' }), 600); };
  const b = E.run('vieja-en-curso-1', ahora - 300000, () => ++n);
  ok(b.ok && b.data === 'hecha' && b.rep === 1 && n === 0, '8b: una copia vieja espera a la que está en curso y recibe su respuesta', [b, n]); }
// 9. la primera sigue más de 25 s: avisa "todavía se está haciendo" y no ejecuta
{ const E = entorno(); let n = 0; E.run('muy-lento-000001', ahora, () => 0); const k = E.clave(); E.cache.put(k, 'P', 600); const t0 = ahora, b = E.run('muy-lento-000001', ahora, () => ++n);
  ok(!b.ok && /^ENCURSO\|/.test(b.error) && n === 0 && ahora - t0 >= 25000 && ahora - t0 < 26000, '9: a los 25 s avisa que sigue en curso, sin ejecutar', [b, ahora - t0]); }
// 10. la primera falló mientras esta esperaba: esta recibe ese mismo error y no lo ejecuta
{ const E = entorno(); let n = 0, d = 0; E.run('fallo-la-otra-01', ahora, () => 0); const k = E.clave(); E.cache.put(k, 'P', 600);
  E.hooks.alDormir = c => { if (++d === 3) c.put(k, JSON.stringify({ ok: false, error: 'La planilla está ocupada, probá de nuevo en unos segundos.' }), 600); };
  const b = E.run('fallo-la-otra-01', ahora, () => ++n); ok(!b.ok && /ocupada/.test(b.error) && b.rep === 1 && n === 0, '10: si la primera falló, la que esperaba recibe el mismo error y no lo ejecuta', [b, n]); }
// 10b. una ejecución real que falla mientras otra copia llega después: tampoco se ejecuta de nuevo, ni siquiera 9 minutos más tarde
{ const E = entorno(); let n = 0; try { E.run('fallo-y-tarde-001', ahora, () => { n++; throw new Error('No se pudo (prueba).'); }); } catch (e) {}
  ahora += 540000; const b = E.run('fallo-y-tarde-001', ahora, () => ++n); ok(!b.ok && /No se pudo/.test(b.error) && b.rep === 1 && n === 1, '10b: un número que falló no se ejecuta de nuevo mientras el motor lo recuerda', [b, n]); }
// 11. la marca "en curso" dura 10 minutos: si la ejecución se cortó sin avisar, ese número no se ejecuta de nuevo (la pantalla avisa que mire cómo quedó)
{ const E = entorno(); let n = 0; E.run('marca-colgada-001', ahora, () => 0); const k = E.clave(); E.cache.put(k, 'P', 600); ahora += 400000; const b = E.run('marca-colgada-001', ahora, () => ++n);
  ok(!b.ok && /^ENCURSO\|/.test(b.error) && n === 0, '11: con la marca colgada (ejecución cortada) las copias no lo ejecutan', [b, n]);
  // una ejecución real deja la marca con ese vencimiento
  const E2 = entorno(); let visto = null; E2.run('marca-real-000001', ahora, () => { visto = E2.mem[E2.claves()[0]]; return 1; });
  ok(visto && visto.v === 'P' && visto.vence - ahora === 600000, '11: mientras se ejecuta, la marca "en curso" queda por 10 minutos', visto); }
// 12. a los 10 minutos se olvida: se ejecutaría de nuevo (por eso la pantalla no repite nada pasados 5 minutos y el motor rechaza lo que tiene más de 2)
{ const E = entorno(); let n = 0; const f = () => ++n; E.run('se-olvida-000001', ahora, f); ahora += 601000; const b = E.run('se-olvida-000001', ahora, f);
  ok(b.ok && n === 2 && !b.rep, '12: pasados 10 minutos ya no la recuerda', [b, n]); }
// 13. respuesta grande (250 KB, con acentos y emojis): va en trozos y la copia la recibe entera
{ const E = entorno(); let n = 0; const grande = { ok: 1, texto: 'Señora Núñez — «consulta» ✓ 😀 '.repeat(9000) }; const f = () => { n++; return grande; };
  const a = E.run('respuesta-grande-1', ahora, f), b = E.run('respuesta-grande-1', ahora, f);
  ok(a.ok && b.ok && b.rep === 1 && n === 1 && b.data.texto === grande.texto, '13: una respuesta de 250 KB con acentos y emojis vuelve entera desde lo guardado', [b.ok, b.error, n, E.claves().length]);
  ok(E.claves().length >= 4 && E.claves().every(k => Buffer.byteLength(E.mem[k].v) <= 100000), '13: guardada en trozos de menos de 100 KB', E.claves().map(k => E.mem[k].v.length)); }
// 13b. si se perdió un trozo: "ya estaba hecho" (no se ejecuta de nuevo)
{ const E = entorno(); let n = 0; const f = () => { n++; return 'x'.repeat(250000); }; E.run('trozo-perdido-001', ahora, f); const t = E.claves().filter(k => /:1$/.test(k))[0]; delete E.mem[t];
  const b = E.run('trozo-perdido-001', ahora, f); ok(!b.ok && /^HECHO\|/.test(b.error) && n === 1, '13b: si falta un trozo contesta "ya estaba hecho", sin ejecutar', [b.error, n]); }
// 13c. respuesta enorme (más de 900 KB): no se guarda el detalle; la copia recibe "ya estaba hecho"
{ const E = entorno(); let n = 0; const f = () => { n++; return 'x'.repeat(1000000); }; const a = E.run('respuesta-enorme-1', ahora, f), b = E.run('respuesta-enorme-1', ahora, f);
  ok(a.ok && a.data.length === 1000000 && !b.ok && /^HECHO\|/.test(b.error) && n === 1, '13c: con una respuesta de 1 MB la copia recibe "ya estaba hecho", sin ejecutar', [b.error, n]); }
// 14. si el candado corto no anda, igual funciona (marca sin candado)
{ const E = entorno(); E.hooks.candadoFalla = true; let n = 0; const f = () => ++n; const a = E.run('sin-candado-00001', ahora, f), b = E.run('sin-candado-00001', ahora, f);
  ok(a.ok && b.rep === 1 && n === 1, '14: sin el candado corto también se ejecuta una sola vez', [a, b, n]); }
// 15. una respuesta guardada de un guardado que devolvió null, true o nada
{ const E = entorno(); let n = 0; const a = E.run('devuelve-null-001', ahora, () => { n++; return null; }), b = E.run('devuelve-null-001', ahora, () => { n++; return null; });
  const c = E.run('devuelve-true-001', ahora, () => true), d = E.run('devuelve-true-001', ahora, () => false), e1 = E.run('devuelve-nada-001', ahora, () => undefined), e2 = E.run('devuelve-nada-001', ahora, () => 5);
  ok(a.ok && a.data === null && b.ok && b.data === null && b.rep === 1 && n === 1 && d.data === true && d.rep === 1 && e2.ok && e2.data === undefined && e2.rep === 1, '15: respuestas sin datos también se recuerdan', [a, b, d, e2, n]); }
// 16. el número vale para el pedido exacto: con otra función, otros datos u otra sesión no devuelve lo guardado (se ejecuta y valida como siempre)
{ const E = entorno(); let n = 0; const f = () => ++n; E.run('mismo-numero-001', ahora, f, 'agendar', { id: 'L1', tok: 'abc' });
  const b = E.run('mismo-numero-001', ahora, f, 'cambiarFase', { id: 'L1', tok: 'abc' }), c = E.run('mismo-numero-001', ahora, f, 'agendar', { id: 'L2', tok: 'abc' }), d = E.run('mismo-numero-001', ahora, f, 'agendar', { id: 'L1', tok: 'otra-sesion' });
  const e = E.run('mismo-numero-001', ahora, f, 'agendar', { id: 'L1', tok: 'abc' });
  ok(!b.rep && !c.rep && !d.rep && n === 4 && e.rep === 1 && e.data === 1, '16: la respuesta guardada solo vuelve para el mismo pedido (función, datos y sesión)', [b, c, d, e, n]); }
// 17. entrar, salir y lo de claves y PIN nunca se recuerdan
{ const E = entorno(); let n = 0; const f = () => ({ clave: 'secreta-' + (++n) });
  ['login', 'crearPin', 'logout', 'resetPin', 'desbloquearPin', 'altaClave', 'finPinEntrar', 'finPinSalir', 'resetFinPin'].forEach(fn => { E.run('numero-de-clave-1', ahora, f, fn); E.run('numero-de-clave-1', ahora, f, fn); });
  ok(n === 18 && E.claves().length === 0, '17: entrar, salir, claves y PIN se ejecutan siempre y no queda nada guardado', [n, E.claves()]); }
// 18. si la memoria falla al consultar: no se ejecuta (la pantalla prueba de nuevo)
{ const E = entorno(); let n = 0; E.hooks.getFalla = true; const a = E.run('memoria-caida-001', ahora, () => ++n);
  ok(!a.ok && /^NOPUDE\|/.test(a.error) && n === 0, '18: si falla la memoria al consultar, no se ejecuta y avisa', [a, n]); }
// 19. si la memoria falla al marcar "en curso": no se ejecuta
{ const E = entorno(); let n = 0; E.hooks.putFalla = (k, v) => v === 'P'; const a = E.run('no-puede-marcar-1', ahora, () => ++n);
  ok(!a.ok && /^NOPUDE\|/.test(a.error) && n === 0, '19: si no puede marcar "en curso", no se ejecuta y avisa', [a, n]); }
// 20. si la memoria falla al guardar la respuesta: el guardado igual contesta bien y queda la marca "en curso" (otra copia no lo ejecuta)
{ const E = entorno(); let n = 0; E.hooks.putFalla = (k, v) => v !== 'P'; const a = E.run('no-puede-guardar1', ahora, () => ++n); E.hooks.putFalla = null;
  const t0 = ahora, b = E.run('no-puede-guardar1', ahora, () => ++n);
  ok(a.ok && a.data === 1 && !b.ok && /^ENCURSO\|/.test(b.error) && n === 1, '20: si no puede guardar la respuesta, contesta bien y la copia no lo ejecuta de nuevo', [a, b, n]); }
// 21. la clave no pasa de 250 caracteres ni con el número más largo
{ const E = entorno(); E.run('x'.repeat(80), ahora, () => 'y'.repeat(200000)); ok(E.claves().every(k => k.length <= 250) && E.claves().length >= 3, '21: claves cortas aun con el número más largo', E.claves().map(k => k.length)); }
// 22. si la marca "en curso" desaparece (la memoria la soltó antes de tiempo) y la copia no es vieja, la toma y lo ejecuta; si es vieja, no
{ const E = entorno(); let n = 0, d = 0; E.run('marca-perdida-001', ahora, () => 0); const k = E.clave(); E.cache.put(k, 'P', 600); E.hooks.alDormir = c => { if (++d === 3) c.remove(k); };
  const b = E.run('marca-perdida-001', ahora, () => ++n); ok(b.ok && b.data === 1 && n === 1 && !b.rep, '22: sin marca ni resultado, una copia a tiempo lo ejecuta', [b, n]);
  const E2 = entorno(); let m = 0, d2 = 0; E2.run('marca-perdida-002', ahora, () => 0); const k2 = E2.clave(); E2.cache.put(k2, 'P', 600); E2.hooks.alDormir = c => { if (++d2 === 3) c.remove(k2); };
  const b2 = E2.run('marca-perdida-002', ahora - 200000, () => ++m); ok(!b2.ok && /^VIEJO\|/.test(b2.error) && m === 0, '22: y una copia vieja no', [b2, m]); }
// 23. si no se puede guardar un error (falla la memoria), queda la marca "en curso": las copias no lo ejecutan
{ const E = entorno(); let n = 0; E.hooks.putFalla = (k, v) => v !== 'P'; let err = ''; try { E.run('error-sin-guardar1', ahora, () => { n++; throw new Error('Falló (prueba).'); }); } catch (e) { err = e.message; } E.hooks.putFalla = null;
  const b = E.run('error-sin-guardar1', ahora, () => ++n); ok(/Falló/.test(err) && !b.ok && /^ENCURSO\|/.test(b.error) && n === 1, '23: un error que no se pudo guardar tampoco se ejecuta de nuevo', [err, b, n]); }
console.log('\n==== ' + (bien + mal) + ' comprobaciones: ' + bien + ' bien, ' + mal + ' con falla');
process.exit(mal ? 1 : 0);
