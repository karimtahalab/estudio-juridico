/* PRUEBA del cambio "guardados con número propio (rid)" en el ENTORNO DE PRUEBA. No toca ninguna planilla: solo usa la memoria
 * (CacheService), el candado corto (LockService.getUserLock) y Utilities, que es lo que no se puede probar fuera de Google.
 * Todo el código de la propuesta va ADENTRO de esta función para que no choque con nada del motor. Se puede borrar cuando quiera. */
function PRUEBA_rid() {
  /* =====================================================================
   * GUARDADOS CON NÚMERO PROPIO (rid): un mismo guardado no se ejecuta dos veces
   * 09/12: Google dejó sin respuesta uno de cada tres pedidos durante horas. La pantalla no sabía si un guardado había entrado
   * y no podía mandarlo de nuevo sin riesgo de hacerlo dos veces (agendar dos veces lo mismo deja la consulta como Reagenda).
   * Ahora cada guardado llega con un número propio (req.rid). La primera copia que llega se ejecuta y su resultado (la respuesta
   * o el error) queda guardado 10 minutos; cualquier otra copia del mismo pedido recibe ese mismo resultado sin ejecutar nada:
   * un número se ejecuta una sola vez. Si la primera todavía se está haciendo, la otra la espera. Con req.t (la hora del motor
   * que calcula la pantalla al mandar cada copia), una copia que llega más de 2 minutos tarde no se ejecuta.
   * La pantalla que no manda rid (versiones anteriores) sigue andando igual que siempre: nada de esto se ejecuta.
   * Lo que la pantalla puede recibir además de la respuesta normal (siempre con ok:false y sin haber ejecutado nada):
   *   ENCURSO|  otra copia lo está haciendo y no terminó en 25 s      VIEJO|  esta copia llegó tarde y no se aplicó
   *   NOPUDE|   no se pudo controlar el número (falló la memoria)     HECHO|  ya estaba hecho, pero no quedó guardado el detalle
   * ===================================================================== */
  const RID_SEG_ = 600;          // cuánto se recuerda el resultado de cada guardado
  const RID_CURSO_SEG_ = 600;    // la marca de "se está haciendo" dura lo mismo: si la ejecución se corta sin avisar, ese número no se ejecuta de nuevo
  const RID_ESPERA_MS_ = 25000;  // cuánto espera una copia a que termine la primera
  const RID_VIEJO_MS_ = 120000;  // una copia más vieja que esto no se ejecuta
  const RID_TROZO_ = 90000;      // la memoria guarda hasta 100 KB por clave: las respuestas más grandes van en trozos (hasta 10)
  // Lo que nunca se recuerda aunque llegue con número: entrar, salir y todo lo de claves y PIN (la respuesta de altaClave trae una clave)
  const RID_NO_ = { login: 1, crearPin: 1, logout: 1, resetPin: 1, desbloquearPin: 1, altaClave: 1, finPinEntrar: 1, finPinSalir: 1, resetFinPin: 1 };

  /** Ejecuta `correr` una sola vez por guardado. Devuelve la respuesta completa: { ok:true, data } o { ok:false, error }. */
  function ridCorrer_(req, correr) {
    const rid = String(req.rid || ''), fn = String(req.fn || '');
    if (!/^[A-Za-z0-9_-]{8,80}$/.test(rid) || RID_NO_[fn]) return { ok: true, data: correr() }; // sin número válido: como siempre
    const viejo = !!req.t && isFinite(Number(req.t)) && Date.now() - Number(req.t) > RID_VIEJO_MS_;
    const hasta = Date.now() + RID_ESPERA_MS_;
    let cache, k;
    try {
      cache = CacheService.getScriptCache();
      // La clave ata el número al pedido exacto (función y datos, con la sesión incluida): la respuesta guardada solo vuelve a quien manda eso mismo
      k = 'rid:' + rid + ':' + Utilities.base64EncodeWebSafe(Utilities.computeDigest(Utilities.DigestAlgorithm.MD5,
        fn + '\n' + JSON.stringify(req.arg === undefined ? null : req.arg), Utilities.Charset.UTF_8));
      for (;;) {
        let v = cache.get(k);
        if (v && v !== 'P') return ridGuardada_(cache, k, v);   // ya se hizo (o ya falló): el mismo resultado, sin ejecutar nada
        if (!v) {
          if (viejo) return { ok: false, error: 'VIEJO|Ese guardado llegó demasiado tarde y no se aplicó.' };
          // Nadie lo tomó todavía. Se marca "se está haciendo" con un candado corto (otro que el de las planillas),
          // así dos copias que llegan juntas no lo ejecutan las dos.
          const lk = LockService.getUserLock();
          let con = false, mio = false;
          try { con = lk.tryLock(5000); } catch (e) {}
          try {
            v = cache.get(k);
            if (!v) { cache.put(k, 'P', RID_CURSO_SEG_); mio = true; }
          } finally { if (con) { try { lk.releaseLock(); } catch (e) {} } }
          if (mio) break;
          if (v !== 'P') return ridGuardada_(cache, k, v);
        }
        // Otra copia lo está ejecutando: se la espera
        if (Date.now() >= hasta) return { ok: false, error: 'ENCURSO|El guardado anterior todavía se está haciendo.' };
        Utilities.sleep(400);
      }
    } catch (e) {
      return { ok: false, error: 'NOPUDE|No se pudo controlar el número del guardado y no se aplicó.' };
    }
    let out;
    try { out = { ok: true, data: correr() }; }
    catch (err) {
      // Falló: el error también queda guardado. Las demás copias de este número reciben ese mismo error y ninguna lo ejecuta de nuevo
      // (la pantalla ya le mostró el error a la persona; si lo intenta otra vez, sale con un número nuevo).
      ridGuardar_(cache, k, { ok: false, error: String((err && err.message) || err) });
      throw err;
    }
    ridGuardar_(cache, k, out);
    return out;
  }

  /** Guarda el resultado de un guardado recién ejecutado. Si la respuesta no entra o no se puede guardar, queda la marca "ya está hecho";
   *  si lo que no se pudo guardar es un error, queda la marca "se está haciendo" (las copias no lo ejecutan y la pantalla avisa que mire cómo quedó). */
  function ridGuardar_(cache, k, out) {
    try {
      // Todo en ASCII: así cada letra ocupa un byte y el tamaño que se cuenta es el que se guarda
      const j = JSON.stringify(out).replace(/[^\x00-\x7f]/g, function (c) { return '\\u' + ('0000' + c.charCodeAt(0).toString(16)).slice(-4); });
      if (j.length <= RID_TROZO_) { cache.put(k, j, RID_SEG_); return; }
      const n = Math.ceil(j.length / RID_TROZO_);
      if (n <= 10) {
        const m = {};
        for (let i = 0; i < n; i++) m[k + ':' + i] = j.substr(i * RID_TROZO_, RID_TROZO_);
        cache.putAll(m, RID_SEG_ + 30);
        cache.put(k, 'T' + n, RID_SEG_);
        return;
      }
    } catch (e) {}
    if (out && out.ok) { try { cache.put(k, 'H', RID_SEG_); } catch (e) {} }
  }

  /** Resultado de un guardado que ya se había ejecutado, haya salido bien o mal (rep: 1 = salió de lo guardado, no se ejecutó de nuevo). */
  function ridGuardada_(cache, k, v) {
    try {
      if (/^T\d+$/.test(v)) {
        const n = Number(v.slice(1)), ks = [];
        for (let i = 0; i < n; i++) ks.push(k + ':' + i);
        const got = cache.getAll(ks) || {};
        v = '';
        for (let i = 0; i < n; i++) { if (typeof got[ks[i]] !== 'string') { v = 'H'; break; } v += got[ks[i]]; }
      }
      if (v !== 'H') { const o = JSON.parse(v); if (o && typeof o.ok === 'boolean') { o.rep = 1; return o; } }
    } catch (e) {}
    return { ok: false, error: 'HECHO|Ese guardado ya estaba hecho.' };
  }

  // ------------------------------------------------------------------ la prueba
  const res = []; let bien = 0, mal = 0;
  const ok = function (c, t, x) { if (c) bien++; else mal++; res.push((c ? 'OK    ' : 'FALLA ') + t + (c ? '' : ' -> ' + JSON.stringify(x))); };
  const cache = CacheService.getScriptCache();
  const sello = 'prueba' + Date.now().toString(36);
  const clave = function (req) { return 'rid:' + req.rid + ':' + Utilities.base64EncodeWebSafe(Utilities.computeDigest(Utilities.DigestAlgorithm.MD5, req.fn + '\n' + JSON.stringify(req.arg === undefined ? null : req.arg), Utilities.Charset.UTF_8)); };
  const arg = { id: 'L1', fecha: '10/12/2026', hora: '10:00', abogada: 'Mica', tok: 'sesion-de-prueba', who: 'Señora Núñez' };
  let n = 0, t0, ms1, ms2;

  // 1. primera copia y segunda copia
  const r1 = { rid: sello + '-0001', t: Date.now(), fn: 'pruebaRid', arg: arg };
  t0 = Date.now(); const a = ridCorrer_(r1, function () { n++; return { id: 'L1', fase: 'Consulta agendada', vez: n, nota: 'Señora Núñez — «ok» ✓' }; }); ms1 = Date.now() - t0;
  t0 = Date.now(); const b = ridCorrer_(r1, function () { n++; return { vez: n }; }); ms2 = Date.now() - t0;
  ok(a.ok && !a.rep && b.ok && b.rep === 1 && b.data.vez === 1 && b.data.nota === 'Señora Núñez — «ok» ✓' && n === 1, '1: la segunda copia recibe la misma respuesta (con acentos) y no se ejecuta', [a, b, n]);
  res.push('      lo que agrega el control del número: primera copia ' + ms1 + ' ms, copia repetida ' + ms2 + ' ms');
  ok(clave(r1).length < 250 && typeof cache.get(clave(r1)) === 'string', '1: la respuesta quedó en la memoria con la clave esperada', clave(r1));

  // 2. un error también queda guardado: las demás copias de ese número reciben el mismo error y no lo ejecutan
  const r2 = { rid: sello + '-0002', t: Date.now(), fn: 'pruebaRid', arg: arg }; let err = '';
  try { ridCorrer_(r2, function () { throw new Error('La planilla está ocupada (prueba).'); }); } catch (e) { err = e.message; }
  const c = ridCorrer_(r2, function () { n += 100; return 'no tendría que ejecutarse'; });
  ok(/ocupada/.test(err) && !c.ok && /ocupada/.test(c.error) && c.rep === 1 && n < 100, '2: el error sale como siempre y la copia siguiente recibe ese mismo error sin ejecutar', [err, c]);
  const c2 = ridCorrer_({ rid: sello + '-0002b', t: Date.now(), fn: 'pruebaRid', arg: arg }, function () { return 'ahora sí'; });
  ok(c2.ok && c2.data === 'ahora sí' && !c2.rep, '2: con un número nuevo se ejecuta', c2);

  // 3. copia vieja
  const d = ridCorrer_({ rid: sello + '-0003', t: Date.now() - 130000, fn: 'pruebaRid', arg: arg }, function () { n += 100; return 1; });
  ok(!d.ok && /^VIEJO\|/.test(d.error) && n < 100, '3: una copia de hace más de 2 minutos no se ejecuta', d);

  // 4. respuesta grande (unos 250 KB con acentos y emojis): va en trozos
  const grande = { texto: new Array(9001).join('Señora Núñez — «consulta» ✓ 😀 ') };
  const r4 = { rid: sello + '-0004', t: Date.now(), fn: 'pruebaRid', arg: arg };
  t0 = Date.now(); const e1 = ridCorrer_(r4, function () { return grande; }); const msG1 = Date.now() - t0;
  t0 = Date.now(); const e2 = ridCorrer_(r4, function () { n += 100; return 0; }); const msG2 = Date.now() - t0;
  ok(e1.ok && e2.ok && e2.rep === 1 && e2.data.texto === grande.texto && n < 100, '4: una respuesta de ' + Math.round(JSON.stringify(grande).length / 1000) + ' mil letras vuelve entera desde la memoria (' + cache.get(clave(r4)) + ')', [e2.ok, e2.error]);
  res.push('      respuesta grande: guardarla ' + msG1 + ' ms, devolverla ' + msG2 + ' ms');

  // 5. el pedido exacto: con otros datos o con otra sesión no devuelve lo guardado
  const f1 = ridCorrer_({ rid: sello + '-0001', t: Date.now(), fn: 'pruebaRid', arg: Object.assign({}, arg, { tok: 'otra-sesion' }) }, function () { return 'ejecutado'; });
  ok(f1.ok && f1.data === 'ejecutado' && !f1.rep, '5: con otra sesión el mismo número no devuelve la respuesta guardada', f1);

  // 6. entrar/claves: nunca se recuerdan
  const g1 = ridCorrer_({ rid: sello + '-0006', t: Date.now(), fn: 'altaClave', arg: arg }, function () { return { clave: 'x1' }; });
  const g2 = ridCorrer_({ rid: sello + '-0006', t: Date.now(), fn: 'altaClave', arg: arg }, function () { return { clave: 'x2' }; });
  ok(g1.data.clave === 'x1' && g2.data.clave === 'x2' && cache.get(clave({ rid: sello + '-0006', fn: 'altaClave', arg: arg })) === null, '6: altaClave se ejecuta siempre y no queda en la memoria', [g1, g2]);

  // 7. otra copia "en curso": espera 25 s y avisa, sin ejecutar (acá tarda 25 s)
  const r7 = { rid: sello + '-0007', t: Date.now(), fn: 'pruebaRid', arg: arg };
  cache.put(clave(r7), 'P', 600);
  t0 = Date.now(); const h = ridCorrer_(r7, function () { n += 100; return 0; }); const ms7 = Date.now() - t0;
  ok(!h.ok && /^ENCURSO\|/.test(h.error) && n < 100 && ms7 >= 24000 && ms7 < 32000, '7: con otra copia en curso espera 25 s y avisa, sin ejecutar (' + ms7 + ' ms)', [h, ms7]);
  // 7b. y si la que estaba en curso termina, devuelve su respuesta enseguida
  cache.put(clave(r7), JSON.stringify({ ok: true, data: 'la de la primera' }), 600);
  const h2 = ridCorrer_(r7, function () { n += 100; return 0; });
  ok(h2.ok && h2.rep === 1 && h2.data === 'la de la primera' && n < 100, '7b: cuando la primera termina, la copia recibe su respuesta', h2);

  // tiempos: cuánto le agrega a un guardado el control del número (5 números distintos, con los servicios ya despiertos)
  const tA = [], tB = [], tLock = [], tGet = [], tPut = [], deTiempos = [];
  for (let i = 0; i < 5; i++) {
    const rq = { rid: sello + '-tiempo' + i, t: Date.now(), fn: 'pruebaRid', arg: arg };
    t0 = Date.now(); ridCorrer_(rq, function () { return { id: 'L1', fase: 'Consulta agendada', comentarios: 'una ficha de ejemplo' }; }); tA.push(Date.now() - t0);
    t0 = Date.now(); ridCorrer_(rq, function () { return 0; }); tB.push(Date.now() - t0);
    t0 = Date.now(); const lk2 = LockService.getUserLock(); const con2 = lk2.tryLock(5000); if (con2) lk2.releaseLock(); tLock.push(Date.now() - t0);
    t0 = Date.now(); cache.get(clave(rq)); tGet.push(Date.now() - t0);
    t0 = Date.now(); cache.put(clave(rq) + ':x', 'P', 5); tPut.push(Date.now() - t0);
    deTiempos.push(clave(rq), clave(rq) + ':x');
  }
  res.push('      tiempos en ms. Primera copia (todo el control): ' + tA.join(', ') + ' | copia repetida: ' + tB.join(', ') + ' | solo el candado: ' + tLock.join(', ') + ' | leer la memoria: ' + tGet.join(', ') + ' | escribir la memoria: ' + tPut.join(', '));

  // limpieza: no queda nada de la prueba en la memoria
  const borrar = deTiempos.concat([clave(r1), clave(r2), clave({ rid: sello + '-0002b', fn: 'pruebaRid', arg: arg }), clave(r4), clave(r7), clave({ rid: sello + '-0001', fn: 'pruebaRid', arg: Object.assign({}, arg, { tok: 'otra-sesion' }) })]);
  for (let i = 0; i < 10; i++) borrar.push(clave(r4) + ':' + i);
  cache.removeAll(borrar);
  ok(cache.get(clave(r1)) === null && cache.get(clave(r4)) === null, 'limpieza: no queda nada de la prueba en la memoria', '');

  const resumen = 'PRUEBA_rid: ' + (bien + mal) + ' comprobaciones, ' + bien + ' bien, ' + mal + ' con falla';
  res.push(resumen);
  Logger.log('\n' + res.join('\n'));
  return resumen;
}
