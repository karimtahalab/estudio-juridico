# -*- coding: utf-8 -*-
"""Base de probar_colgados2.py (pedidos que Google deja sin contestar, 09/12). TODO CON DATOS FALSOS: nada sale a Google ni a ningún otro lado.
Usa el motor falso del banco (pruebas/datos_falsos.py de la rama pruebas-nocturnas) con tres agregados para parecerse más
al motor real en lo que estas pruebas miran: getLead, agendar (una segunda vez pasa a Reagenda, como el real) y
agregarNota (renglón "dd/MM Nombre: texto").

Cada pedido a "Google" se contesta según un plan por función:
  'ok'            se ejecuta en el motor falso y contesta
  'B'             no llega al motor y no contesta nunca (el pedido se pierde antes de ejecutarse)
  'A'             se ejecuta en el motor falso pero la respuesta no llega nunca
  ('err', texto)  contesta {ok:false, error:texto}
  'red'           falla de red al instante (sin internet)
  ('http', 503)   contesta con ese código
  'ret'           queda retenido: el script lo suelta después con soltar()
"""
import sys, os, json, re, copy, threading, functools, http.server, socketserver
BANCO = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BANCO)
import datos_falsos as DF
from datos_falsos import FakeApi, PERMISOS
from playwright.sync_api import sync_playwright

FUENTE = open(os.path.join(BANCO, 'fuentes', 'archivo-latin-wdth-normal.woff2'), 'rb').read()
GOOGLE = re.compile(r'script\.google\.com|googleusercontent\.com|docs\.google\.com|graph\.facebook\.com|uchat')
VISIBLES = ['Consulta agendada', 'Reagenda', 'No show', 'Seguimiento', 'Caso en proceso', 'C']
import datetime as _dt
T0MS = int(_dt.datetime(2026, 11, 5, 14, 20, 3, tzinfo=_dt.timezone.utc).timestamp() * 1000)   # 11:20:03 de Mendoza: donde queda en pausa el reloj de la página
EN_PLANILLA = {'Pri': 'Pri Planilla', 'Fran': 'Fran Planilla'}   # nombres inventados: en la planilla una persona puede figurar con otro nombre que en la app


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


def servir(carpeta):
    s = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Q, directory=carpeta))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


class Api(FakeApi):
    """Motor falso del banco + lo que hace falta para estas pruebas."""
    def __init__(self):
        super().__init__()
        for xs in [self.leads, self.pa, self.sc]:
            for l in xs:
                if l['fase'] == 'Agendado': l['fase'] = 'Consulta agendada'
        self.hist = []        # como el HISTORIAL: (id, fase nueva, fase anterior)
        self.ejec = []        # todo lo que de verdad se ejecutó, en orden
        self.ahora = lambda: T0MS   # hora del motor falso (la sesión la ata a su reloj)
        self.cierres = [{'quien': 'Pri', 'desde': T0MS - 27 * 3600000, 'cuando': T0MS - 3 * 3600000, 'hasta': T0MS - 3 * 3600000}]   # como la pestaña TURNOS

    def get_data(self, who):
        d = super().get_data(who)
        for e in d.get('equipo', []):
            if e['nombre'] in EN_PLANILLA: e['enPlanilla'] = {'art': EN_PLANILLA[e['nombre']], 'lab': EN_PLANILLA[e['nombre']], 'tra': EN_PLANILLA[e['nombre']]}
        return d

    def handle(self, fn, arg):
        arg = arg or {}
        who = self._quien(arg) or arg.get('who')
        self.ejec.append(fn)
        if who and fn == 'getLead':
            self.calls.append(fn)
            l = self._find(arg.get('id'))
            if not l: return False, 'No encontré ese lead. Actualizá la app.'
            if who not in ('Karim', 'Julián') and l.get('rama') not in PERMISOS.get(who, {}).get('leads', []):
                return False, 'No tenés acceso a ese lead.'
            return True, copy.deepcopy(l)
        if who and fn == 'agendar':
            self.calls.append(fn)
            l = self._find(arg.get('id'))
            if not l: return False, 'No encontré esa consulta (prueba).'
            ant = l['fase']
            sin_dia = (not l.get('fecha')) and ant in ('Consulta agendada', 'Reagenda')
            corrige = bool(arg.get('corregir')) and bool(l.get('fecha')) and ant in ('Consulta agendada', 'Reagenda')
            firmar = bool(arg.get('firmar')) and not sin_dia and not corrige and ant == 'Seguimiento'
            reagenda = (not sin_dia) and (not corrige) and (not firmar) and ant in VISIBLES
            deriva = (not corrige) and l.get('fecha') == arg.get('fecha') and bool(l.get('abogada')) and l.get('abogada') != arg.get('abogada') and ant in ('Consulta agendada', 'Reagenda')
            nueva = ant if (deriva or sin_dia or corrige) else ('Reagenda' if reagenda else 'Consulta agendada')
            l.update({'fecha': arg.get('fecha'), 'hora': arg.get('hora'), 'abogada': arg.get('abogada')})
            if l.get('sinDia'): l['sinDia'] = False
            if nueva != ant: l['fase'] = nueva; self.hist.append((l['id'], nueva, ant))
            if l in self.pa: self.pa.remove(l); self.leads.append(l)
            return True, copy.deepcopy(l)
        if who and fn == 'agregarNota':
            self.calls.append(fn)
            l = self._find(arg.get('id'))
            if not l: return False, 'No encontré esa consulta (prueba).'
            texto = re.sub(r'\s+', ' ', str(arg.get('texto') or '')).strip()[:1000]
            linea = '05/11 %s: %s' % (who, texto)
            cs = l.get('comentarios') or []
            if cs: cs[0] = dict(cs[0], text=(cs[0]['text'] + '\n' + linea))
            else: cs = [{'label': 'Comentarios', 'text': linea}]
            l['comentarios'] = cs
            return True, copy.deepcopy(l)
        if who and fn == 'levantarLead':
            self.calls.append(fn)
            l = self._find(arg.get('id'))
            if not l: return False, 'No encontré esa consulta (prueba).'
            if l.get('intaker'): return True, {'lead': copy.deepcopy(l), 'ya': l['intaker']}
            l['intaker'] = EN_PLANILLA.get(who, who)
            if l in self.sc:
                self.sc.remove(l)
                if l['fase'] in ('', 'A', 'B', 'Llamada pendiente'): self.pa.insert(0, l)
            return True, {'lead': copy.deepcopy(l), 'ya': ''}
        if who and fn == 'reporteTurno':
            self.calls.append(fn)
            ahora = self.ahora(); cs = sorted(self.cierres, key=lambda c: -c['cuando'])
            base = next((c for c in cs if c['cuando'] < ahora), None)
            return True, {'yo': who, 'desde': base['cuando'] if base else ahora - 6 * 3600000, 'hasta': ahora, 'ahora': ahora, 'base': base, 'cierres': cs[:12],
                          'ramas': [{'rama': 'ART', 'items': [{'n': 'Lucía Ferreyra (prueba)', 'camino': ['SIN CONTACTAR', 'A'], 'cat': 'A', 'nuevo': True, 'fase': 'A', 't': ahora - 3600000}]},
                                    {'rama': 'LABORAL', 'items': []}, {'rama': 'TRANSITO', 'items': []}]}
        if who and fn == 'cerrarTurno':
            self.calls.append(fn)
            ahora = self.ahora()
            self.cierres.append({'quien': who, 'desde': arg.get('desde'), 'cuando': ahora, 'hasta': ahora})
            return True, {'cuando': ahora, 'cierres': sorted(self.cierres, key=lambda c: -c['cuando'])[:12]}
        if who and fn == 'leadsDeFase' and arg.get('q'):
            self.calls.append(fn)
            dig = re.sub(r'\D', '', str(arg.get('q')))
            xs = [copy.deepcopy(l) for l in self.leads + self.pa + self.sc if len(dig) >= 6 and dig[-8:] in re.sub(r'\D', '', str(l.get('tel') or ''))]
            return True, {'fase': '', 'q': arg.get('q'), 'total': len(xs), 'leads': xs}
        if who and fn == 'agendarNuevo':
            self.calls.append(fn)
            dig = re.sub(r'\D', '', str(arg.get('tel') or ''))
            if not arg.get('forzar'):
                d = next((l for l in self.leads + self.pa + self.sc if re.sub(r'\D', '', str(l.get('tel') or ''))[-8:] == dig[-8:]), None)
                if d: return True, {'duplicado': copy.deepcopy(d)}
            self.seq += 1
            l = DF._lead(self.seq, arg.get('nombre', ''), arg.get('tel', ''), arg.get('rama', 'ART'), arg.get('fecha', ''), arg.get('hora', ''), arg.get('abogada', ''),
                         fase=(arg.get('fase') if arg.get('sinAgendar') else 'Consulta agendada'), ingreso=DF.D(0))
            (self.pa if arg.get('sinAgendar') else self.leads).append(l); self.hist.append((l['id'], l['fase'], ''))
            return True, {'lead': copy.deepcopy(l)}
        if who and fn == 'cambiarFase':
            l = self._find(arg.get('id')); ant = l['fase'] if l else None
            r = super().handle(fn, arg)
            if l and r[0] and l['fase'] != ant: self.hist.append((l['id'], l['fase'], ant))
            return r
        return super().handle(fn, arg)


class Sesion:
    def __init__(self, browser, base, quien, ancho=390, entrar=True):
        self.api = Api(); self.api.ahora = lambda: T0MS + self.reloj; self.plan = {}; self.ped = []; self.abort = []; self.ret = []; self.errs = []; self.quien = quien; self.reloj = 0; self.linea = []
        self.ctx = browser.new_context(viewport={'width': ancho, 'height': 844 if ancho == 390 else 640}, device_scale_factor=2, is_mobile=True, has_touch=True,
                                       locale='es-AR', timezone_id='America/Argentina/Buenos_Aires', service_workers='block')
        self.p = None
        self.ctx.on('page', lambda q: self.p is not None and q is not self.p and q.close())   # wa.me se abre en otra pestaña: se cierra (y está bloqueado)
        self.p = p = self.ctx.new_page(); p.clock.install(time='2026-11-05T11:20:00-03:00')
        self.base = base
        p.route('**/*', self._route)
        p.on('pageerror', lambda e: self.errs.append(str(e)[:300]))
        p.on('console', lambda m: m.type == 'error' and 'ERR_' not in m.text and 'Failed to load resource' not in m.text and self.errs.append('console: ' + m.text[:200]))
        p.on('requestfailed', self._fallo)
        if entrar: self.entrar()

    def abrir(self):
        """Carga la página y deja el reloj de la página en pausa: desde acá el tiempo solo avanza con pasa() o duerme() (así los segundos son exactos)."""
        p = self.p
        p.goto(self.base); p.wait_for_timeout(700)
        p.clock.pause_at('2026-11-05T11:20:03-03:00'); self.reloj = 0
        self.pasa(1000, paso=250)

    def entrar(self):
        p = self.p
        self.abrir()
        p.click('button[data-yo="%s"]' % self.quien); self.pasa(500, paso=250)
        p.fill('#pin', '1234'); self.pasa(1000, paso=250)
        if p.query_selector('#sheet.on #pin'): p.fill('#pin', '1234'); self.pasa(1000, paso=250)
        self.pasa(4000)

    # ---- red falsa
    def _fallo(self, q):
        if GOOGLE.search(q.url):
            try: fn = json.loads(q.post_data or '{}').get('fn')
            except Exception: fn = '?'
            self.abort.append((fn, q.failure or ''))

    def _resp(self, r, fn, arg):
        ok, data = self.api.handle(fn, arg)
        try: r.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'data': data} if ok else {'ok': False, 'error': data}))
        except Exception: pass

    def _route(self, r):
        u = r.request.url
        if GOOGLE.search(u):
            try: body = json.loads(r.request.post_data or '{}')
            except Exception: body = {}
            fn = body.get('fn'); arg = body.get('arg')
            cola = self.plan.get(fn)
            modo = cola.pop(0) if cola else 'ok'
            self.ped.append((fn, modo if isinstance(modo, str) else modo[0])); self.linea.append((round(self.reloj / 1000.0, 1), fn, modo if isinstance(modo, str) else modo[0]))
            if modo == 'ok': return self._resp(r, fn, arg)
            if modo == 'B': return
            if modo == 'A': self.api.handle(fn, arg); return
            if modo == 'ret': self.ret.append((r, fn, arg)); return
            if modo == 'red': return r.abort('internetdisconnected')
            if isinstance(modo, tuple) and modo[0] == 'err': return r.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': False, 'error': modo[1]}))
            if isinstance(modo, tuple) and modo[0] == 'http': return r.fulfill(status=modo[1], content_type='text/html', body='<html>error</html>')
            return self._resp(r, fn, arg)
        elif u.startswith(self.base.rsplit('/', 1)[0]): r.continue_()
        elif 'fonts.googleapis.com/css' in u: r.fulfill(status=200, content_type='text/css', body='')
        elif 'fonts.gstatic.com' in u: r.fulfill(status=200, content_type='font/woff2', body=FUENTE)
        else: r.abort()

    def soltar(self, n=1):
        for _ in range(n):
            if self.ret: self._resp(*self.ret.pop(0))
        self.p.wait_for_timeout(250)

    # ---- tiempo (reloj falso de la página): avanza de a pasos para que las respuestas y los relojes se encadenen
    def pasa(self, ms, paso=500):
        hecho = 0
        while hecho < ms:
            d = min(paso, ms - hecho)
            self.p.clock.run_for(d); self.reloj += d; self.p.wait_for_timeout(35); hecho += d
        self.p.wait_for_timeout(120)

    def duerme(self, ms):
        """La app queda en segundo plano con el celular dormido: el reloj salta y los relojes vencidos se disparan una sola vez al volver."""
        self.visible(False); self.p.wait_for_timeout(50)
        self.p.clock.fast_forward(ms); self.p.wait_for_timeout(50)
        self.visible(True); self.p.wait_for_timeout(150)

    def visible(self, si):
        self.p.evaluate("""h=>{Object.defineProperty(document,'visibilityState',{configurable:true,get:()=>h?'hidden':'visible'});Object.defineProperty(document,'hidden',{configurable:true,get:()=>h});document.dispatchEvent(new Event('visibilitychange'));}""", not si)

    # ---- lo que se ve
    def n(self, fn, modo=None): return sum(1 for f, m in self.ped if f == fn and (modo is None or m == modo))
    def cancelados(self, fn): return sum(1 for f, t in self.abort if f == fn and 'ABORTED' in t)
    def toast(self):
        e = self.p.query_selector('#toast.on'); return e.inner_text().replace('\n', ' | ') if e else ''
    def cartel(self):
        e = self.p.query_selector('#offline.on'); return e.inner_text() if e else ''
    def gira(self): return self.p.evaluate("document.getElementById('btnRefresh').classList.contains('spin')")
    def hoja(self):
        e = self.p.query_selector('#sheet.on'); return (e.inner_text()[:200].replace('\n', ' | ')) if e else ''
    def foto(self, out, nombre): self.p.screenshot(path=os.path.join(out, nombre + '.png'))
    def cerrar(self):
        try: self.ctx.close()
        except Exception: pass


RES = []
def ok(cond, texto, extra=''):
    RES.append((bool(cond), texto))
    print(('OK    ' if cond else 'FALLA ') + texto + ((' → ' + str(extra)) if (extra != '' and not cond) else ''), flush=True)
    return bool(cond)
