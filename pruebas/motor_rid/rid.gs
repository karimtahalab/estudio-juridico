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
