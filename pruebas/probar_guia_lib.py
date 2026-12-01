# -*- coding: utf-8 -*-
"""Guía «¿A nombre de quién facturo?» (Sol en ART, Caro en Tránsito). DATOS FALSOS.
Los números salen de una planilla de facturación inventada, pasada por el código del motor (factCalcular_ y factGuia_) corrido
en Node: fact_guia_falso.json = { panel, porQuien: {Karim, Yohana, Mica…}, guia: {Sol, Caro} } (fact_guia_lleno.json: todos al límite).
Para rehacerlos con otro motor: node pruebas/motor_node/datos_fact.js <carpeta con Código.gs y Facturacion.gs> <salida.json> [normal|todos_llenos|sin_app]
"""
import sys, os, json, copy, time
SRC = sys.argv[1] if len(sys.argv) > 1 else '.'
OUT = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else 'pruebas/capturas_guia')
sys.argv = [sys.argv[0], SRC, OUT]
import datos_falsos as DF
import explora_base as B
os.makedirs(OUT, exist_ok=True)
AQUI = os.path.dirname(os.path.abspath(__file__))
DATOS = json.load(open(os.path.join(AQUI, 'fact_guia_falso.json'), encoding='utf-8'))

# El equipo y los permisos como los manda el motor v102
DF.EQUIPO[:] = [e for e in DF.EQUIPO if e['nombre'] not in ('Yohana', 'Caro')] + [
    {'nombre': 'Yohana', 'rol': 'contable', 'tiene': True, 'alta': True},
    {'nombre': 'Caro', 'rol': 'abogada', 'tiene': True, 'alta': True}]
# Caro atiende consultas de Tránsito (motor v103): va con los abogados, ve solo su propia agenda y conserva la guía
DF.EQUIPO[:] = [e for e in DF.EQUIPO if e['nombre'] != 'Caro'][:5] + [e for e in DF.EQUIPO if e['nombre'] == 'Caro'] + [e for e in DF.EQUIPO if e['nombre'] != 'Caro'][5:]
if 'Caro' not in DF.ABOGADAS: DF.ABOGADAS.append('Caro')
DF.RAMAS_POR_PERSONA['Caro'] = ['TRANSITO']
for n, fr in (('Karim', None), ('Julián', None), ('Mica', ['ART', 'LABORAL']), ('Cele', ['ART']), ('Juan', ['TRANSITO'])):
    DF.PERMISOS[n].update({'facturacion': True, 'factRamas': fr, 'factGuia': []})
for n in ('Karim', 'Julián'): DF.PERMISOS[n]['creativos'] = ['ART', 'LABORAL', 'TRANSITO']  # como el motor: administración ve los guiones (seis pestañas abajo)
DF.PERMISOS['Yohana'] = {'agenda': [], 'agendar': False, 'leads': [], 'fin': [], 'facturacion': True, 'factRamas': None, 'factGuia': []}
DF.PERMISOS['Sol'].update({'facturacion': False, 'factRamas': [], 'factGuia': ['ART']})
DF.PERMISOS['Caro'] = {'agenda': ['TRANSITO'], 'agendaPropia': True, 'agendar': False, 'leads': [], 'fin': [], 'facturacion': False, 'factRamas': [], 'factGuia': ['TRANSITO']}
PROPIA = ('Juan', 'Estefanía', 'Caro')  # agendaPropia: ven solo sus consultas
FIN = ('Karim', 'Julián', 'Mica', 'Cele', 'Juan', 'Sol')  # tienen Finanzas (o Reporte): el panel completo les pide la llave

LLAMADAS = []
ESC = {'falla_guia': 0, 'guia': None, 'caro_sin_pin': False, 'demora': 0}  # demora: segundos que tarda getData (para ver qué se muestra mientras llega)

def rol(n): return next((e['rol'] for e in DF.EQUIPO if e['nombre'] == n), '')

class Api(B.FakeApi):
    def __init__(self):
        super().__init__()
        # Una consulta de Tránsito agendada con Caro para hoy (inventada)
        self.leads.append(DF._lead(801, 'Tomás Prueba Tránsito', '2615550801', 'TRANSITO', DF.D(0), '17:00', 'Caro', fase='Agendado', resumen='[PRUEBA] Choque en moto con lesiones leves; la otra parte tiene seguro.'))
    def _ve(self, who, l):
        if who in PROPIA: return l.get('abogada') == who and l.get('rama') in DF.PERMISOS.get(who, {}).get('agenda', [])
        return super()._ve(who, l)
    def _abogadas(self, who):
        if who in PROPIA: return [who]
        return super()._abogadas(who)
    def get_data(self, who):
        d = super().get_data(who)
        d['modoPrueba'] = True  # como el motor real (CONFIG.MODO_PRUEBA: true: cada uno entra con su nombre y su PIN)
        return d
    def handle(self, fn, arg):
        arg = arg or {}
        who = self._quien(arg)
        vc = arg.get('verComo')
        LLAMADAS.append((fn, who, vc))
        if fn == 'equipoLogin':
            eq = copy.deepcopy(DF.EQUIPO)
            if ESC['caro_sin_pin']:
                for e in eq:
                    if e['nombre'] == 'Caro': e['tiene'] = False
            return True, eq
        if vc:  # como el motor: solo administración, solo lecturas, y contesta como esa persona
            if rol(who) != 'admin': return False, 'Solo administración puede usar "Ver como".'
            if fn not in ('getData', 'getFactGuia', 'getReporte', 'getRitmo', 'leadsDeFase', 'getLead', 'getCreativos', 'getEstudios', 'verEstudio', 'verRecibo', 'reporteTurno'):
                return False, 'Estás en "Ver como": es solo para mirar y no se guarda nada.'
            arg = dict(arg, tok='fake-' + vc); who = vc
        if fn == 'getFactGuia':
            if not who: return False, 'AUTH|Tu sesión venció. Poné tu PIN de nuevo.'
            g = (ESC['guia'] or DATOS['guia']).get(who)
            if not g: return False, 'Esta guía es para quien hace las facturas de una rama.'
            if ESC['falla_guia'] > 0:
                ESC['falla_guia'] -= 1; return False, 'No pude leer la planilla de facturación (prueba).'
            return True, copy.deepcopy(g)
        if fn == 'getFacturacion':
            if not who: return False, 'AUTH|Tu sesión venció. Poné tu PIN de nuevo.'
            d = DATOS['porQuien'].get(who)
            if not d: return False, 'La facturación la ven los socios de cada rama, administración y la contadora.'
            if who in FIN and arg.get('ftok') != 'fake-fin': return False, 'FIN|Poné tu PIN de finanzas.'
            return True, copy.deepcopy(d)
        return super().handle(fn, arg)
B.FakeApi = Api

FALLAS = []
def ok(c, t):
    print(('OK    ' if c else 'FALLA ') + t)
    if not c: FALLAS.append(t)

TAM = {'cel390': {'vp': {'width': 390, 'height': 844}, 'dsf': 2}, 'cel360': {'vp': {'width': 360, 'height': 640}, 'dsf': 2}, 'compu': {'vp': {'width': 1280, 'height': 800}, 'dsf': 1}}

def demora(page, ms):
    """Hace que getData tarde ms en llegar a la pantalla (para ver qué se muestra mientras tanto). 0 = normal."""
    page.evaluate("""(ms) => { if (!window.__fetch0){ window.__fetch0=window.fetch; window.fetch=function(u,o){ const p=window.__fetch0.apply(this,arguments); try{ const b=JSON.parse((o&&o.body)||'{}'); if (window.__demora && b.fn==='getData') return new Promise(res=>setTimeout(()=>res(p), window.__demora)); }catch(e){} return p; }; } window.__demora=ms; }""", ms)
def nav(page): return page.eval_on_selector_all('#nav button[data-view]', 'bs => bs.filter(b=>!b.hidden).sort((a,b)=>(+a.style.order)-(+b.style.order)).map(b=>b.getAttribute("data-view")+":"+b.textContent.trim())')
def texto(page): return page.evaluate("() => (document.querySelector('.ttl')?.innerText||'')+' | '+document.getElementById('main').innerText").replace(' ', ' ')
def nombres(page): return page.eval_on_selector_all('.fg-list .fg-who b', 'bs => bs.map(b => b.childNodes[0].textContent.trim())')
def desborde(page): return page.evaluate("() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")
def ir(page, v):
    page.click('#nav button[data-view="%s"]' % v); page.wait_for_timeout(900)
def escribir(page, txt):
    page.click('#fgIn'); page.fill('#fgIn', ''); page.type('#fgIn', txt, delay=15); page.wait_for_timeout(250)
def foto(page, nombre, esquema=None):
    """Captura de la página entera (agranda la ventana para que la barra fija de abajo no tape nada)."""
    if esquema: page.emulate_media(color_scheme=esquema); page.wait_for_timeout(250)
    vp = page.viewport_size
    alto = page.evaluate("() => document.documentElement.scrollHeight")
    page.set_viewport_size({'width': vp['width'], 'height': max(int(alto) + 4, vp['height'])}); page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(OUT, nombre + '.png'))
    page.set_viewport_size(vp); page.wait_for_timeout(150)
