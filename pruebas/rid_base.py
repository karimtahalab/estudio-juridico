# -*- coding: utf-8 -*-
"""Motor falso que recuerda los guardados por su número (rid), igual que la propuesta para el motor real (ridCorrer_).
TODO CON DATOS FALSOS. Modos por función, además de los de base.py:
  'curso'   llega, queda marcado "se está haciendo" y tarda: termina cuando el script llama a termina()
  'ret'     demorado en el camino: llega al motor recién cuando el script llama a soltar()
Con rid, 'A' = el motor lo ejecutó y recuerda la respuesta, pero la respuesta no llegó a la pantalla.
('err', texto) = el motor lo ejecutó y falló con ese error: el error también queda recordado para ese número."""
from colgados2_base import *
RID_NO = {'login', 'crearPin', 'logout', 'resetPin', 'desbloquearPin', 'altaClave', 'finPinEntrar', 'finPinSalir', 'resetFinPin'}


class ApiRid(Api):
    def __init__(self):
        super().__init__(); self.rid_on = True; self.desfase = 0

    def get_data(self, who):
        d = super().get_data(who)
        d['serverTime'] = self.ahora()
        if self.rid_on: d['rid'] = 1
        return d


class SesionRid(Sesion):
    def __init__(self, browser, base, quien, ancho=390, entrar=True, rid=True, desfase=0):
        self.mem = {}; self.esperan = []; self.curso = []; self.cuerpos = []; self.fallados = []; self._rid = rid; self._desfase = desfase
        super().__init__(browser, base, quien, ancho=ancho, entrar=False)
        viejo = self.api; self.api = ApiRid(); self.api.rid_on = rid; self.api.desfase = desfase
        self.api.ahora = lambda: T0MS + self.reloj + self.api.desfase
        if entrar: self.entrar()

    # ---- memoria del motor (CacheService de mentira, con vencimiento)
    def _m(self, k):
        e = self.mem.get(k)
        if not e: return None
        if e[1] <= self.api.ahora(): del self.mem[k]; return None
        return e[0]

    def _manda(self, r, cuerpo):
        try: r.fulfill(status=200, content_type='application/json', body=json.dumps(cuerpo))
        except Exception: pass

    def _ejecuta(self, r, fn, arg, k, responde, falla=None):
        if falla: ok_, data = False, falla; self.fallados.append(fn)
        else: ok_, data = self.api.handle(fn, arg)
        out = {'ok': True, 'data': data} if ok_ else {'ok': False, 'error': data}
        if k: self.mem[k] = (json.loads(json.dumps(out)), self.api.ahora() + 600000)    # el resultado, bueno o malo, queda 10 minutos
        if responde: self._manda(r, out)

    def _llega(self, r, fn, arg, rid, t, responde=True, demora=False, falla=None):
        api = self.api
        if not (api.rid_on and rid and re.match(r'^[A-Za-z0-9_-]{8,80}$', str(rid))) or fn in RID_NO:
            return self._ejecuta(r, fn, arg, None, responde, falla)
        k = (rid, fn, json.dumps(arg, sort_keys=True))
        ahora = api.ahora(); viejo = bool(t) and ahora - t > 120000
        v = self._m(k)
        if v is not None and v != 'P':
            if responde: self._manda(r, dict(v, rep=1))
            return
        if v is None:
            if viejo:
                if responde: self._manda(r, {'ok': False, 'error': 'VIEJO|Ese guardado llegó demasiado tarde y no se aplicó.'})
                return
            if demora:
                self.mem[k] = ('P', ahora + 600000); self.curso.append((r, fn, arg, k, responde)); return
            return self._ejecuta(r, fn, arg, k, responde, falla)
        self.esperan.append({'r': r, 'fn': fn, 'arg': arg, 'k': k, 'hasta': ahora + 25000, 'viejo': viejo, 'responde': responde})

    def _tick(self):
        """Las copias que esperan a otra que está en curso (en el motor real: vueltas de 400 ms hasta 25 s)."""
        sigue = []
        for e in self.esperan:
            v = self._m(e['k'])
            if v is not None and v != 'P':
                if e['responde']: self._manda(e['r'], dict(v, rep=1))
            elif v is None:
                if e['viejo']:
                    if e['responde']: self._manda(e['r'], {'ok': False, 'error': 'VIEJO|Ese guardado llegó demasiado tarde y no se aplicó.'})
                else: self._ejecuta(e['r'], e['fn'], e['arg'], e['k'], e['responde'])
            elif self.api.ahora() >= e['hasta']:
                if e['responde']: self._manda(e['r'], {'ok': False, 'error': 'ENCURSO|El guardado anterior todavía se está haciendo.'})
            else: sigue.append(e)
        self.esperan = sigue

    def termina(self, falla=None):
        """La copia que estaba "en curso" termina de ejecutarse (o falla con ese texto)."""
        if not self.curso: return
        r, fn, arg, k, responde = self.curso.pop(0)
        self._ejecuta(r, fn, arg, k, responde, falla)
        self._tick(); self.p.wait_for_timeout(250)

    def soltar(self, n=1):
        for _ in range(n):
            if self.ret:
                r, fn, arg, rid, t = self.ret.pop(0); self._llega(r, fn, arg, rid, t)
        self._tick(); self.p.wait_for_timeout(250)

    def pasa(self, ms, paso=500):
        hecho = 0
        while hecho < ms:
            d = min(paso, ms - hecho)
            self.p.clock.run_for(d); self.reloj += d; self._tick(); self.p.wait_for_timeout(35); hecho += d
        self.p.wait_for_timeout(120)

    def _route(self, r):
        u = r.request.url
        if not GOOGLE.search(u): return super()._route(r)
        try: body = json.loads(r.request.post_data or '{}')
        except Exception: body = {}
        fn = body.get('fn'); arg = body.get('arg'); rid = body.get('rid'); t = body.get('t')
        cola = self.plan.get(fn); modo = cola.pop(0) if cola else 'ok'
        m = modo if isinstance(modo, str) else modo[0]
        self.ped.append((fn, m)); self.linea.append((round(self.reloj / 1000.0, 1), fn, m))
        self.cuerpos.append({'fn': fn, 'rid': rid, 't': t, 's': round(self.reloj / 1000.0, 1), 'modo': m, 'motor': self.api.ahora(), 'claves': sorted(body.keys())})
        if modo == 'B': return
        if modo == 'red': return r.abort('internetdisconnected')
        if modo == 'ret': self.ret.append((r, fn, arg, rid, t)); return
        if isinstance(modo, tuple) and modo[0] == 'err': return self._llega(r, fn, arg, rid, t, falla=modo[1])
        if isinstance(modo, tuple) and modo[0] == 'http': return r.fulfill(status=modo[1], content_type='text/html', body='<html>error</html>')
        if modo == 'curso': return self._llega(r, fn, arg, rid, t, demora=True)
        if modo == 'A': return self._llega(r, fn, arg, rid, t, responde=False)
        return self._llega(r, fn, arg, rid, t)

    # ---- para mirar
    def rids(self, fn): return [c['rid'] for c in self.cuerpos if c['fn'] == fn]
    def hechos(self, fn): return self.api.ejec.count(fn)
