# -*- coding: utf-8 -*-
"""Guardados con número propio (rid): el motor no ejecuta dos veces el mismo guardado y la pantalla lo repite sola. TODO CON DATOS FALSOS.
Uso: python3 probar_rid.py <carpeta con index.html> <carpeta de salida> [casos]
El motor falso (base_rid.py) hace lo mismo que la propuesta para el motor real: recuerda 10 minutos la respuesta de cada número,
hace esperar a una copia mientras otra está en curso y no ejecuta una copia que llega más de 2 minutos tarde."""
import sys, os
from rid_base import *

SRC = os.path.abspath(sys.argv[1]); OUT = os.path.abspath(sys.argv[2]); os.makedirs(OUT, exist_ok=True)
SOLO = sys.argv[3].split(',') if len(sys.argv) > 3 else None
DUDA = 'No llegó la confirmación'
srv = servir(SRC); BASE = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
CASOS = []
def caso(f): CASOS.append(f); return f
def sin_errores(S, nombre): ok(not S.errs, '%s: sin errores de JavaScript' % nombre, S.errs)
def un_numero(S, fn): r = S.rids(fn); return len(r) > 0 and len(set(r)) == 1 and bool(r[0]) and re.match(r'^[A-Za-z0-9_-]{8,80}$', r[0]) is not None


class Ses(SesionRid):
    def duerme(self, ms):
        self.visible(False); self.p.wait_for_timeout(50)
        self.p.clock.fast_forward(ms); self.reloj += ms; self._tick(); self.p.wait_for_timeout(50)
        self.visible(True); self.p.wait_for_timeout(150)


# ---- cómo llegar a cada guardado (igual que en probar_colgados2.py)
def ff_boton(S, fase='A'):
    p = S.p; p.click('#nav button[data-view="tareas"]'); S.pasa(1200)
    p.evaluate("document.querySelector('#ffSec') && document.querySelector('#ffSec').scrollIntoView()"); p.wait_for_timeout(200)
    bt = p.locator('ul.ff [data-scfase="%s"]' % fase).first
    return bt, bt.get_attribute('data-scid')

def abrir_agendar(S, nombre='Oscar Lead Test'):
    p = S.p; p.click('#nav button[data-view="agendar"]'); S.pasa(1200)
    fila = p.locator('li.pa', has_text=nombre).first; fila.scroll_into_view_if_needed()
    lid = fila.get_attribute('data-ficha')
    fila.locator('[data-agendar]').first.click(); S.pasa(800)
    prox = p.locator('#sheet.on [data-agprox]')
    if prox.count(): prox.first.click()
    else: p.locator('#sheet.on [data-slot]').first.click()
    S.pasa(500)
    return lid

def abrir_nota(S, texto):
    p = S.p; p.click('#nav button[data-view="agendar"]'); S.pasa(1200)
    e = p.locator('li.pa', has_text='Oscar Lead Test').first; e.scroll_into_view_if_needed(); lid = e.get_attribute('data-ficha'); e.locator('.pa-who').click(); S.pasa(800)
    p.click('#sheet [data-fimodo="nota"]'); S.pasa(300); p.fill('#notaTxt', texto); S.pasa(200)
    return lid

def veces_nota(S, lid, texto): return sum(c['text'].count(': ' + texto) for c in (S.api._find(lid).get('comentarios') or []))

def abrir_reporte(S):
    p = S.p; p.click('#nav button[data-view="reporte"]'); S.pasa(2500)
    return p.locator('[data-turconf]').count()

def abrir_nuevo(S, nombre='Persona Nueva Prueba', tel='2615559911'):
    p = S.p; p.click('#nav button[data-view="agendar"]'); S.pasa(1200)
    p.click('[data-agnuevo]'); S.pasa(600)
    p.fill('#mnNombre', nombre); p.fill('#mnTel', tel); S.pasa(300)
    p.click('#sheet [data-mnrama="ART"]'); S.pasa(200)
    p.locator('#sheet [data-mnorigen]').first.click(); S.pasa(300)
    p.click('#sheet [data-mnsig]'); S.pasa(800)
    prox = p.locator('#sheet.on [data-agprox]')
    if prox.count(): prox.first.click()
    else: p.locator('#sheet.on [data-slot]').first.click()
    S.pasa(500)
    return tel

def con_tel(S, tel): return [l for l in S.api.leads + S.api.pa if str(l.get('tel')) == tel]
def historia(S, lid): return [h for h in S.api.hist if h[0] == lid]


# =============================================================== agendar (el que no se puede hacer dos veces)
@caso
def K1(b):
    """Agendar, el motor guardó y la respuesta no llegó: a los 12 s sale otra copia con el mismo número y el motor contesta lo que ya había hecho."""
    S = Ses(b, BASE, 'Fran'); lid = abrir_agendar(S)
    S.plan['agendar'] = ['A']
    S.p.click('#sheet.on [data-saveag]'); S.pasa(11000)
    ok(S.n('agendar') == 1 and S.hechos('agendar') == 1, 'K1: a los 11 s un pedido (el motor ya agendó) y la app espera', (S.n('agendar'), S.hechos('agendar')))
    S.pasa(2000)
    ok(S.n('agendar') == 2 and un_numero(S, 'agendar'), 'K1: a los 12 s salió otra copia con el mismo número', S.rids('agendar'))
    ok(S.hechos('agendar') == 1 and historia(S, lid) == [(lid, 'Consulta agendada', 'A')], 'K1: el motor no la ejecutó de nuevo: quedó "Consulta agendada" una sola vez (no Reagenda)', (S.hechos('agendar'), S.api.hist))
    ok(S.p.locator('#sheet.on [data-saveag]').count() == 0 and DUDA not in S.toast(), 'K1: la app la dio por agendada a los 12-13 s (antes: 30-40 s), sin aviso de error', S.toast())
    ok(S.n('getLead') == 0, 'K1: ya no hace falta mirar la ficha', S.n('getLead'))
    ok(S.cancelados('agendar') == 1, 'K1: el pedido colgado se canceló', S.abort)
    S.pasa(60000)
    ok(S.n('agendar') == 2 and S.hechos('agendar') == 1, 'K1: después no sale nada más', (S.n('agendar'), S.hechos('agendar')))
    S.p.evaluate("()=>{const x=document.querySelector('#sheet.on [data-close]'); if (x) x.click();}"); S.pasa(12000)
    ok(S.p.evaluate("()=>!window.__appOcupado()"), 'K1: sin guardados pendientes')
    sin_errores(S, 'K1'); S.cerrar()

@caso
def K2(b):
    """Agendar y los dos primeros pedidos se pierden antes de llegar: el tercero (24 s) lo agenda. Una sola vez."""
    S = Ses(b, BASE, 'Fran'); lid = abrir_agendar(S)
    S.plan['agendar'] = ['B', 'B']
    S.p.click('#sheet.on [data-saveag]'); S.pasa(23000)
    ok(S.n('agendar') == 2 and S.hechos('agendar') == 0, 'K2: a los 23 s van dos copias y ninguna llegó', (S.n('agendar'), S.hechos('agendar')))
    S.pasa(2000)
    ok(S.n('agendar') == 3 and un_numero(S, 'agendar') and S.hechos('agendar') == 1, 'K2: la tercera copia (24 s) llegó y se ejecutó', (S.rids('agendar'), S.hechos('agendar')))
    ok(historia(S, lid) == [(lid, 'Consulta agendada', 'A')] and DUDA not in S.toast(), 'K2: agendada una sola vez, sin aviso de error', (S.api.hist, S.toast()))
    sin_errores(S, 'K2'); S.cerrar()

@caso
def K3(b):
    """No contesta ninguna de las tres primeras copias: a los 35 s se corta y la app lo manda de nuevo sola con el mismo número."""
    S = Ses(b, BASE, 'Fran'); lid = abrir_agendar(S)
    S.plan['agendar'] = ['B', 'A', 'B']
    S.p.click('#sheet.on [data-saveag]'); S.pasa(36000)
    ok(S.n('agendar') == 3 and S.hechos('agendar') == 1 and S.p.locator('#sheet.on').count() == 1 and DUDA not in S.toast(), 'K3: a los 36 s van tres copias (la segunda entró, sin respuesta) y sigue esperando', (S.n('agendar'), S.hechos('agendar'), S.toast()))
    S.pasa(1500)
    ok(S.n('agendar') == 4 and un_numero(S, 'agendar'), 'K3: a los 36,5 s salió la cuarta, con el mismo número', S.rids('agendar'))
    ok(S.hechos('agendar') == 1 and historia(S, lid) == [(lid, 'Consulta agendada', 'A')], 'K3: el motor contestó lo que ya había hecho: agendada una sola vez', (S.hechos('agendar'), S.api.hist))
    ok(DUDA not in S.toast() and S.p.locator('#sheet.on [data-saveag]').count() == 0, 'K3: la app la dio por agendada, sin aviso de error', S.toast())
    sin_errores(S, 'K3'); S.cerrar()

@caso
def K4(b):
    """No vuelve ninguna respuesta en 70 s (seis copias): aviso de que no llegó la confirmación y la app se actualiza sola. El motor la hizo una sola vez."""
    S = Ses(b, BASE, 'Fran'); lid = abrir_agendar(S)
    S.plan['agendar'] = ['A', 'B', 'B', 'A', 'B', 'A']; g0 = S.n('getData')
    S.p.click('#sheet.on [data-saveag]'); S.pasa(70000)
    ok(S.n('agendar') == 6 and DUDA not in S.toast(), 'K4: a los 70 s van seis copias y sigue esperando', (S.n('agendar'), S.toast()))
    S.pasa(3000)
    t = S.toast(); S.foto(OUT, 'K4_sin_confirmacion')
    ok(DUDA in t, 'K4: a los 71,5 s avisa que no llegó la confirmación', t)
    ok(un_numero(S, 'agendar') and S.hechos('agendar') == 1 and historia(S, lid) == [(lid, 'Consulta agendada', 'A')], 'K4: las seis con el mismo número; el motor la agendó una sola vez (no Reagenda)', (S.hechos('agendar'), S.api.hist))
    S.pasa(3000)
    ok(S.n('getData') > g0, 'K4: la app se actualizó sola para mostrar cómo quedó', S.n('getData') - g0)
    ok(S.cancelados('agendar') == 6, 'K4: las seis copias se cancelaron', len(S.abort))
    S.pasa(60000)
    ok(S.n('agendar') == 6, 'K4: después no sale ninguna más', S.n('agendar'))
    sin_errores(S, 'K4'); S.cerrar()

@caso
def K5(b):
    """El motor tarda 20 s en agendar (planilla lenta): la copia de los 12 s lo espera y no lo ejecuta de nuevo."""
    S = Ses(b, BASE, 'Fran'); lid = abrir_agendar(S)
    S.plan['agendar'] = ['curso']
    S.p.click('#sheet.on [data-saveag]'); S.pasa(13000)
    ok(S.n('agendar') == 2 and S.hechos('agendar') == 0 and len(S.esperan) == 1, 'K5: a los 13 s hay dos copias: una ejecutándose y la otra esperándola', (S.n('agendar'), S.hechos('agendar'), len(S.esperan)))
    S.pasa(7000); S.termina(); S.pasa(1000)
    ok(S.hechos('agendar') == 1 and historia(S, lid) == [(lid, 'Consulta agendada', 'A')], 'K5: se ejecutó una sola vez', (S.hechos('agendar'), S.api.hist))
    ok(DUDA not in S.toast() and S.p.locator('#sheet.on [data-saveag]').count() == 0, 'K5: la app la dio por agendada cuando terminó (20 s)', S.toast())
    sin_errores(S, 'K5'); S.cerrar()

@caso
def K6(b):
    """El motor tarda 40 s: la app corta a los 35 s, lo manda de nuevo y esa copia recibe la respuesta cuando termina. Una sola vez."""
    S = Ses(b, BASE, 'Fran'); lid = abrir_agendar(S)
    S.plan['agendar'] = ['curso']
    S.p.click('#sheet.on [data-saveag]'); S.pasa(38000)
    ok(S.n('agendar') == 4 and S.hechos('agendar') == 0, 'K6: a los 38 s van cuatro copias y el motor todavía no terminó', (S.n('agendar'), S.hechos('agendar')))
    S.pasa(2000); S.termina(); S.pasa(1000)
    ok(S.hechos('agendar') == 1 and historia(S, lid) == [(lid, 'Consulta agendada', 'A')], 'K6: se ejecutó una sola vez', (S.hechos('agendar'), S.api.hist))
    ok(DUDA not in S.toast() and S.p.locator('#sheet.on [data-saveag]').count() == 0, 'K6: la app la dio por agendada a los 40 s, sin aviso de error', S.toast())
    S.pasa(30000)
    ok(S.n('agendar') == 4, 'K6: no sale ninguna copia más', S.n('agendar'))
    sin_errores(S, 'K6'); S.cerrar()

@caso
def K6b(b):
    """El motor empieza a agendar y falla a los 15 s ("la planilla está ocupada"): la app muestra ese error y la copia que esperaba NO lo agenda por su cuenta."""
    S = Ses(b, BASE, 'Fran'); lid = abrir_agendar(S)
    S.plan['agendar'] = ['curso']
    S.p.click('#sheet.on [data-saveag]'); S.pasa(15000)
    ok(S.n('agendar') == 2 and len(S.esperan) == 1, 'K6b: a los 15 s hay una copia ejecutándose y otra esperándola', (S.n('agendar'), len(S.esperan)))
    S.termina(falla='La planilla está ocupada, probá de nuevo en unos segundos.'); S.pasa(1500)
    t = S.toast(); l = S.api._find(lid)
    ok('planilla está ocupada' in t, 'K6b: la app muestra el error del motor', t)
    ok(S.hechos('agendar') == 0 and l['fase'] == 'A' and not historia(S, lid), 'K6b: la copia que esperaba recibió el mismo error y no agendó nada a espaldas de la persona', (S.hechos('agendar'), l['fase'], S.api.hist))
    S.pasa(20000)
    ok(S.n('agendar') == 2 and S.hechos('agendar') == 0, 'K6b: no sale ninguna copia más', (S.n('agendar'), S.hechos('agendar')))
    S.p.click('#sheet.on [data-saveag]'); S.pasa(2500)
    ok(S.hechos('agendar') == 1 and historia(S, lid) == [(lid, 'Consulta agendada', 'A')] and len(set(S.rids('agendar'))) == 2, 'K6b: al tocar de nuevo sale con un número nuevo y agenda (una sola vez)', (S.hechos('agendar'), S.api.hist, S.rids('agendar')))
    sin_errores(S, 'K6b'); S.cerrar()

@caso
def K6c(b):
    """El motor falló ("la planilla está ocupada") pero ese error no llegó, y otra copia del mismo guardado llega después: recibe el mismo error, no se ejecuta."""
    S = Ses(b, BASE, 'Fran'); lid = abrir_agendar(S)
    S.plan['agendar'] = ['ret', ('err', 'La planilla está ocupada, probá de nuevo en unos segundos.')]
    S.p.click('#sheet.on [data-saveag]'); S.pasa(13500)
    t = S.toast()
    ok(S.n('agendar') == 2 and 'planilla está ocupada' in t and S.hechos('agendar') == 0, 'K6c: la copia de los 12 s falló en el motor y la app muestra ese error', (S.n('agendar'), t))
    S.pasa(5000); S.soltar(); S.pasa(2000)
    l = S.api._find(lid)
    ok(S.hechos('agendar') == 0 and l['fase'] == 'A' and not historia(S, lid), 'K6c: la primera copia, que llegó después, no se ejecutó (el motor ya tenía el resultado de ese número)', (S.hechos('agendar'), l['fase'], S.api.hist))
    sin_errores(S, 'K6c'); S.cerrar()

@caso
def K7(b):
    """Un pedido demorado en el camino llega 3 minutos después: el motor NO lo ejecuta (antes entraba solo, hasta media hora más tarde)."""
    S = Ses(b, BASE, 'Fran'); lid = abrir_agendar(S)
    S.plan['agendar'] = ['ret', 'B', 'B', 'B', 'B', 'B']
    S.p.click('#sheet.on [data-saveag]'); S.pasa(73000)
    ok(DUDA in S.toast() and S.hechos('agendar') == 0, 'K7: a los 72 s aviso de que no llegó la confirmación; el motor no ejecutó nada', (S.toast(), S.hechos('agendar')))
    S.pasa(107000)   # 180 s
    S.soltar(); S.pasa(2000)
    l = S.api._find(lid)
    ok(S.hechos('agendar') == 0 and l['fase'] == 'A' and not historia(S, lid), 'K7: el pedido que llegó a los 3 minutos no se ejecutó: el lead sigue sin agendar', (S.hechos('agendar'), l['fase'], S.api.hist))
    sin_errores(S, 'K7'); S.cerrar()

@caso
def K8(b):
    """Lo que sigue pudiendo pasar: un pedido demorado que llega dentro de los 2 minutos todavía entra (una sola vez). El aviso ya decía "fijate cómo quedó"."""
    S = Ses(b, BASE, 'Fran'); lid = abrir_agendar(S)
    S.plan['agendar'] = ['B', 'B', 'B', 'B', 'B', 'ret']
    S.p.click('#sheet.on [data-saveag]'); S.pasa(73000)
    ok(DUDA in S.toast() and S.hechos('agendar') == 0, 'K8: a los 72 s aviso de que no llegó la confirmación', S.toast())
    S.pasa(47000)    # 120 s: la última copia salió a los 60,5 s
    S.soltar(); S.pasa(2000)
    ok(S.hechos('agendar') == 1 and historia(S, lid) == [(lid, 'Consulta agendada', 'A')], 'K8: la copia que llegó 1 minuto tarde entró, una sola vez', (S.hechos('agendar'), S.api.hist))
    S.pasa(70000)    # 190 s: pasados 2 minutos de la última copia ya no puede entrar nada de ese guardado
    sin_errores(S, 'K8'); S.cerrar()

@caso
def K8b(b):
    """Lo mismo, pero la persona toca de nuevo "Agendar" antes de que llegue el pedido demorado: sale con el mismo número y queda agendada UNA vez."""
    S = Ses(b, BASE, 'Fran'); lid = abrir_agendar(S)
    S.plan['agendar'] = ['B', 'B', 'B', 'B', 'B', 'ret']
    S.p.click('#sheet.on [data-saveag]'); S.pasa(73000)
    ok(DUDA in S.toast() and S.hechos('agendar') == 0, 'K8b: a los 72 s aviso de que no llegó la confirmación', S.toast())
    S.pasa(12000)    # 85 s: la app ya se actualizó sola y muestra que no quedó
    bt = S.p.locator('#sheet.on [data-saveag]')
    ok(bt.count() == 1 and S.api._find(lid)['fase'] == 'A', 'K8b: el formulario sigue abierto y el lead sigue sin agendar')
    bt.click(); S.pasa(2500)
    ok(S.n('agendar') == 7 and un_numero(S, 'agendar') and S.hechos('agendar') == 1, 'K8b: el toque nuevo salió con el mismo número y agendó', (S.n('agendar'), S.rids('agendar'), S.hechos('agendar'), S.toast()))
    S.pasa(30000); S.soltar(); S.pasa(2000)   # a los 120 s llega el pedido demorado
    ok(S.hechos('agendar') == 1 and historia(S, lid) == [(lid, 'Consulta agendada', 'A')], 'K8b: el pedido demorado no se ejecutó de nuevo: una sola agendada, no pasó a Reagenda', (S.hechos('agendar'), S.api.hist))
    sin_errores(S, 'K8b'); S.cerrar()

@caso
def K8c(b):
    """El motor había agendado pero ninguna respuesta volvió en 70 s. La persona toca de nuevo lo mismo: el motor contesta lo que ya hizo (no agenda dos veces)."""
    S = Ses(b, BASE, 'Fran'); lid = abrir_agendar(S)
    S.plan['agendar'] = ['B', 'B', 'B', 'B', 'B', 'A']; S.plan['getData'] = ['B'] * 30   # y la app no logra actualizarse, así que no ve que quedó agendada
    S.p.click('#sheet.on [data-saveag]'); S.pasa(73000)
    ok(DUDA in S.toast() and S.hechos('agendar') == 1, 'K8c: aviso de que no llegó la confirmación (el motor sí había agendado, con la sexta copia)', (S.toast(), S.hechos('agendar')))
    S.plan['getData'] = []; S.pasa(45000)   # vuelve el servidor y la app se actualiza
    bt = S.p.locator('#sheet.on [data-saveag]')
    if bt.count():
        bt.click(); S.pasa(2500)
    ok(S.hechos('agendar') == 1 and historia(S, lid) == [(lid, 'Consulta agendada', 'A')], 'K8c: tocar de nuevo no la agenda por segunda vez (sigue "Consulta agendada", no Reagenda)', (S.hechos('agendar'), S.api.hist, S.n('agendar'), S.toast()))
    sin_errores(S, 'K8c'); S.cerrar()

@caso
def K9(b):
    """El motor contesta que no ("la planilla está ocupada"): es una respuesta. Se muestra y no se repite sola."""
    S = Ses(b, BASE, 'Fran'); lid = abrir_agendar(S)
    S.plan['agendar'] = [('err', 'La planilla está ocupada, probá de nuevo en unos segundos.')]
    S.p.click('#sheet.on [data-saveag]'); S.pasa(2000)
    ok('planilla está ocupada' in S.toast(), 'K9: muestra lo que contestó el motor', S.toast())
    S.pasa(40000)
    ok(S.n('agendar') == 1 and S.hechos('agendar') == 0, 'K9: un solo pedido; no se repite solo', (S.n('agendar'), S.hechos('agendar')))
    sin_errores(S, 'K9'); S.cerrar()

@caso
def K10(b):
    """Un error del motor que tiene la palabra "timeout" no se toma por un corte: agendar no se repite solo (cambiar fase, que se puede repetir, sí, como antes)."""
    S = Ses(b, BASE, 'Fran'); lid = abrir_agendar(S)
    S.plan['agendar'] = [('err', 'Exception: Timeout: https://ejemplo.invalid/x')] * 3
    S.p.click('#sheet.on [data-saveag]'); S.pasa(1500)
    t = S.toast(); S.pasa(10500)
    ok(S.n('agendar') == 1 and 'Timeout' in t, 'K10: agendar: un solo pedido y el error a la vista', (S.n('agendar'), t))
    S.p.evaluate("()=>{const x=document.querySelector('#sheet.on [data-close]'); if (x) x.click();}"); S.pasa(500)
    bt, l2 = ff_boton(S)
    S.plan['cambiarFase'] = [('err', 'Exception: Timeout: https://ejemplo.invalid/x')] * 2
    bt.click(); S.pasa(9000)
    ok(S.n('cambiarFase') == 3 and S.api._find(l2)['fase'] == 'A' and len(set(S.rids('cambiarFase'))) == 3, 'K10: cambiar fase se reintentó solo (3 pedidos, cada reintento con número nuevo porque el motor había contestado) y quedó en A', (S.n('cambiarFase'), S.api._find(l2)['fase'], S.rids('cambiarFase')))
    sin_errores(S, 'K10'); S.cerrar()

@caso
def K11(b):
    """Sin internet de verdad: tres intentos rápidos y "Sin conexión". Nada llega al motor."""
    S = Ses(b, BASE, 'Fran'); lid = abrir_agendar(S)
    S.plan['agendar'] = ['red', 'red', 'red']
    S.p.click('#sheet.on [data-saveag]'); S.pasa(7000)
    ok(S.n('agendar') == 3 and 'Sin conexión' in S.toast() and S.hechos('agendar') == 0, 'K11: tres intentos en 6 s y aviso "Sin conexión"', (S.n('agendar'), S.toast()))
    S.p.click('#sheet.on [data-saveag]'); S.pasa(2000)
    ok(S.hechos('agendar') == 1 and historia(S, lid) == [(lid, 'Consulta agendada', 'A')] and S.n('agendar') == 4 and un_numero(S, 'agendar'), 'K11: al tocar de nuevo (con internet) agenda, con el mismo número (por si alguno de los anteriores había llegado)', (S.hechos('agendar'), S.rids('agendar')))
    sin_errores(S, 'K11'); S.cerrar()

@caso
def K12(b):
    """Celular con la hora mal (10 minutos adelantado o atrasado): la hora que viaja con cada copia es la del motor, así que nada se rechaza por viejo."""
    for desfase, cual in [(600000, 'atrasado'), (-600000, 'adelantado')]:
        S = Ses(b, BASE, 'Fran', desfase=desfase); lid = abrir_agendar(S)
        S.plan['agendar'] = ['A']
        S.p.click('#sheet.on [data-saveag]'); S.pasa(13500)
        cs = [c for c in S.cuerpos if c['fn'] == 'agendar']
        ok(len(cs) == 2 and all(c['t'] and abs(c['t'] - c['motor']) < 3000 for c in cs), 'K12 (celular %s): la hora que manda cada copia coincide con la del motor' % cual, [(c['t'], c['motor']) for c in cs])
        ok(S.hechos('agendar') == 1 and historia(S, lid) == [(lid, 'Consulta agendada', 'A')] and DUDA not in S.toast(), 'K12 (celular %s): agendada una sola vez, sin avisos' % cual, (S.hechos('agendar'), S.toast()))
        sin_errores(S, 'K12 ' + cual); S.cerrar()

@caso
def K13(b):
    """Con un motor que todavía no recuerda los números (el de hoy), la pantalla nueva hace exactamente lo de ahora: un pedido, mira la ficha a los 12 s."""
    S = Ses(b, BASE, 'Fran', rid=False); lid = abrir_agendar(S)
    S.plan['agendar'] = ['A']
    S.p.click('#sheet.on [data-saveag]'); S.pasa(13500)
    cs = [c for c in S.cuerpos if c['fn'] == 'agendar']
    ok(len(cs) == 1 and cs[0]['claves'] == ['arg', 'fn'], 'K13: un solo pedido y sin número (el mismo formato de siempre)', cs)
    ok(S.n('getLead') == 1, 'K13: a los 12 s miró la ficha, como hoy', S.n('getLead'))
    S.pasa(50000)
    ok(S.n('agendar') == 1 and historia(S, lid) == [(lid, 'Consulta agendada', 'A')], 'K13: agendada una sola vez, sin repetir', (S.n('agendar'), S.api.hist))
    ok(all(c['rid'] is None for c in S.cuerpos), 'K13: ningún pedido de la sesión lleva número', [c['fn'] for c in S.cuerpos if c['rid']])
    sin_errores(S, 'K13'); S.cerrar()

@caso
def K14(b):
    """Dos toques seguidos sobre el mismo lead: el primero se cuelga y el segundo entra. Del primero no salen más copias (pisaría al nuevo)."""
    S = Ses(b, BASE, 'Fran'); p = S.p; lid, campo = 'P008', 'confPrev'
    p.click('#nav button[data-view="agenda"]'); S.pasa(1000)
    p.locator('[data-open="%s"]' % lid).first.click(); S.pasa(800)
    S.plan['saveAction'] = ['B']
    bt = p.locator('#sheet button.cbtn[data-conf="%s|%s|Confirmó"]' % (lid, campo)).first; bt.scroll_into_view_if_needed(); bt.click(); S.pasa(3000)
    p.locator('#sheet button.cbtn[data-conf="%s|%s|No respondió"]' % (lid, campo)).first.click(); S.pasa(2000)
    ok(S.n('saveAction') == 2 and S.api._find(lid)[campo] == 'No respondió' and len(set(S.rids('saveAction'))) == 2, 'K14: el segundo toque entró (con otro número): quedó "No respondió"', (S.n('saveAction'), S.api._find(lid)[campo]))
    S.pasa(45000)
    ok(S.n('saveAction') == 2 and S.api._find(lid)[campo] == 'No respondió', 'K14: del primero no salió ninguna copia más; sigue "No respondió"', (S.n('saveAction'), S.api._find(lid)[campo]))
    sin_errores(S, 'K14'); S.cerrar()

@caso
def K15(b):
    """Si la hora que calcula la app quedó muy atrasada, el motor rechaza las copias por viejas (no ejecuta nada), la app avisa, se actualiza
    (con eso corrige la hora) y el toque siguiente entra."""
    S = Ses(b, BASE, 'Fran'); lid = abrir_agendar(S)
    S.api.desfase = 300000      # el motor "adelanta" 5 minutos respecto de lo que la app calculó al cargar
    S.p.click('#sheet.on [data-saveag]'); S.pasa(8000)
    t = S.toast()
    ok(S.n('agendar') == 3 and S.hechos('agendar') == 0 and DUDA in t, 'K15: tres copias rechazadas por viejas, nada ejecutado, aviso a la vista', (S.n('agendar'), S.hechos('agendar'), t))
    S.pasa(6000)
    bt = S.p.locator('#sheet.on [data-saveag]')
    ok(bt.count() == 1, 'K15: el formulario sigue abierto para tocar de nuevo')
    bt.click(); S.pasa(2500)
    ok(S.hechos('agendar') == 1 and historia(S, lid) == [(lid, 'Consulta agendada', 'A')], 'K15: después de actualizarse sola, el toque siguiente agenda (una vez)', (S.hechos('agendar'), S.toast(), S.linea[-6:]))
    sin_errores(S, 'K15'); S.cerrar()

# =============================================================== los demás guardados
@caso
def K16(b):
    """Cerrar turno, el motor lo anotó y la respuesta no llegó: la copia de los 12 s recibe la misma respuesta. Un solo cierre."""
    S = Ses(b, BASE, 'Fran'); n = abrir_reporte(S)
    ok(n == 1, 'K16: el reporte se armó')
    S.p.click('[data-turconf]'); S.pasa(400)
    S.plan['cerrarTurno'] = ['A']
    S.p.click('[data-turcerrar]'); S.pasa(13500)
    ok('Turno cerrado' in S.toast() and 'Cerraste tu turno' in S.p.inner_text('#main'), 'K16: "✓ Turno cerrado y reporte copiado" a los 12-13 s', S.toast())
    S.pasa(45000)
    mios = [c for c in S.api.cierres if c['quien'] == 'Fran']
    ok(S.n('cerrarTurno') == 2 and un_numero(S, 'cerrarTurno') and len(mios) == 1, 'K16: dos copias con el mismo número, un solo cierre anotado', (S.n('cerrarTurno'), len(mios)))
    sin_errores(S, 'K16'); S.cerrar()

@caso
def K17(b):
    """Cargar y agendar a alguien nuevo, el motor lo cargó y la respuesta no llegó: una sola fila y "Agendada" a los 12-13 s."""
    S = Ses(b, BASE, 'Fran'); tel = abrir_nuevo(S)
    S.plan['agendarNuevo'] = ['A']; q0 = S.n('leadsDeFase')
    S.p.click('#sheet.on [data-saveag]'); S.pasa(13500)
    ok('Agendada: Persona Nueva Prueba' in S.toast(), 'K17: "📅 Agendada: …" a los 12-13 s', S.toast())
    S.pasa(45000)
    ok(S.n('agendarNuevo') == 2 and un_numero(S, 'agendarNuevo') and len(con_tel(S, tel)) == 1 and S.hechos('agendarNuevo') == 1, 'K17: dos copias con el mismo número, una sola fila cargada', (S.n('agendarNuevo'), len(con_tel(S, tel))))
    ok(S.n('leadsDeFase') == q0, 'K17: ya no hace falta buscarlo por teléfono', S.n('leadsDeFase') - q0)
    sin_errores(S, 'K17'); S.cerrar()

@caso
def K18(b):
    """Nota, el motor guardó y la respuesta no llegó: "Nota guardada" a los 12-13 s y la nota queda una sola vez."""
    S = Ses(b, BASE, 'Fran'); tx = 'No atiende, le escribí (prueba)'; lid = abrir_nota(S, tx)
    S.plan['agregarNota'] = ['A']
    S.p.click('#sheet [data-notasave]'); S.pasa(13500)
    ok('Nota guardada' in S.toast(), 'K18: "✔ Nota guardada." a los 12-13 s', S.toast())
    S.pasa(40000)
    ok(S.n('agregarNota') == 2 and un_numero(S, 'agregarNota') and veces_nota(S, lid, tx) == 1, 'K18: dos copias con el mismo número; la nota quedó una sola vez', (S.n('agregarNota'), veces_nota(S, lid, tx)))
    sin_errores(S, 'K18'); S.cerrar()

@caso
def K19(b):
    """WhatsApp oficial, el motor lo mandó y la respuesta no llegó: a los 12-13 s la app sabe que salió (antes: "No sé si le llegó" a los 40 s). Sale una sola vez."""
    S = Ses(b, BASE, 'Fran'); p = S.p
    p.click('#nav button[data-view="tareas"]'); S.pasa(1200)
    bt = p.locator('li.tk [data-wsp]').first; bt.scroll_into_view_if_needed(); bt.click(); S.pasa(900)
    S.plan['enviarWsp'] = ['A']
    p.locator('#wspDlg [data-wspok]').click(); S.pasa(13500)
    t = S.toast(); S.foto(OUT, 'K19_wsp')
    ok('No sé si le llegó' not in t and DUDA not in t, 'K19: a los 13 s ya no hay duda de si salió', t)
    S.pasa(40000)
    ok(S.n('enviarWsp') == 2 and un_numero(S, 'enviarWsp') and len(S.api.wsp_enviados) == 1, 'K19: dos copias con el mismo número; el mensaje salió una sola vez', (S.n('enviarWsp'), len(S.api.wsp_enviados)))
    ok('No sé si le llegó' not in S.toast(), 'K19: sin el aviso de "No sé si le llegó"', S.toast())
    sin_errores(S, 'K19'); S.cerrar()

@caso
def K20(b):
    """Cambiar fase y el pedido se pierde antes de llegar: la copia de los 12 s lo guarda (antes: a los 30 s)."""
    S = Ses(b, BASE, 'Fran'); bt, lid = ff_boton(S)
    S.plan['cambiarFase'] = ['B']
    bt.click(); S.pasa(13500)
    ok(S.n('cambiarFase') == 2 and un_numero(S, 'cambiarFase') and S.api._find(lid)['fase'] == 'A' and len(historia(S, lid)) == 1, 'K20: a los 12-13 s quedó en A, una sola vez en el historial', (S.n('cambiarFase'), S.api.hist))
    S.pasa(40000)
    ok(S.n('cambiarFase') == 2 and DUDA not in S.toast(), 'K20: no sale nada más, sin avisos', (S.n('cambiarFase'), S.toast()))
    sin_errores(S, 'K20'); S.cerrar()

@caso
def K21(b):
    """Qué pedidos llevan número: los guardados sí; las lecturas, entrar con el PIN y lo que la app manda sola por detrás, no."""
    S = Ses(b, BASE, 'Fran'); p = S.p
    bt, lid = ff_boton(S); bt.click(); S.pasa(3000)
    lid2 = abrir_agendar(S); p.click('#sheet.on [data-saveag]'); S.pasa(3000)
    p.evaluate("()=>{const x=document.querySelector('#sheet.on [data-close]'); if (x) x.click();}"); S.pasa(800)
    p.click('#nav button[data-view="reporte"]'); S.pasa(2500)
    p.click('#nav button[data-view="agenda"]'); S.pasa(1500)
    S.pasa(70000)     # tiempo para que salga sola alguna tanda del registro de uso
    con = sorted(set(c['fn'] for c in S.cuerpos if c['rid'])); sin = sorted(set(c['fn'] for c in S.cuerpos if not c['rid']))
    ok(set(con) >= {'cambiarFase', 'agendar'} and not (set(con) & {'getData', 'login', 'equipoLogin', 'tienePin', 'reporteTurno', 'logUso', 'saveVisto', 'leadsDeFase', 'getLead', 'fin2Calentar'}), 'K21: con número solo los guardados', con)
    ok({'getData', 'login'} <= set(sin), 'K21: sin número las lecturas y el PIN', sin)
    ok(all(c['t'] and abs(c['t'] - c['motor']) < 3000 for c in S.cuerpos if c['rid']), 'K21: cada guardado lleva la hora del motor')
    ok(all(c['claves'] == ['arg', 'fn'] for c in S.cuerpos if not c['rid']), 'K21: lo que no lleva número sale con el formato de siempre')
    print('      con número: %s | sin número: %s' % (', '.join(con), ', '.join(sin)), flush=True)
    sin_errores(S, 'K21'); S.cerrar()

@caso
def K22(b):
    """Celular dormido 1 minuto con un guardado que no había llegado al motor: al despertar sale otra copia y se guarda. Una sola vez."""
    S = Ses(b, BASE, 'Fran'); lid = abrir_agendar(S)
    S.plan['agendar'] = ['B']
    S.p.click('#sheet.on [data-saveag]'); S.p.wait_for_timeout(200)
    S.duerme(60000); S.pasa(3000)
    ok(S.n('agendar') == 2 and un_numero(S, 'agendar') and S.hechos('agendar') == 1 and historia(S, lid) == [(lid, 'Consulta agendada', 'A')], 'K22: al despertar salió una copia y agendó (una vez)', (S.n('agendar'), S.hechos('agendar'), S.api.hist))
    ok(DUDA not in S.toast(), 'K22: sin aviso de error', S.toast())
    S.pasa(40000)
    ok(S.n('agendar') == 2, 'K22: no sale nada más', S.n('agendar'))
    sin_errores(S, 'K22'); S.cerrar()

@caso
def K23(b):
    """Celular dormido 1 minuto con un guardado que SÍ había entrado: al despertar la copia recibe lo que el motor ya había hecho."""
    S = Ses(b, BASE, 'Fran'); lid = abrir_agendar(S)
    S.plan['agendar'] = ['A']
    S.p.click('#sheet.on [data-saveag]'); S.p.wait_for_timeout(200)
    S.duerme(60000); S.pasa(3000)
    ok(S.n('agendar') == 2 and S.hechos('agendar') == 1 and historia(S, lid) == [(lid, 'Consulta agendada', 'A')] and DUDA not in S.toast(), 'K23: una sola vez agendada, sin avisos', (S.n('agendar'), S.hechos('agendar'), S.toast()))
    sin_errores(S, 'K23'); S.cerrar()

@caso
def K24(b):
    """Celular dormido 6 minutos con un guardado sin respuesta: al despertar ya no manda copias (pasaron los 5 minutos). Avisa y se actualiza sola."""
    S = Ses(b, BASE, 'Fran'); lid = abrir_agendar(S)
    S.plan['agendar'] = ['A']; g0 = S.n('getData')
    S.p.click('#sheet.on [data-saveag]'); S.p.wait_for_timeout(200)
    S.duerme(360000); S.pasa(12000)
    ok(S.n('agendar') == 1 and S.hechos('agendar') == 1, 'K24: no salió ninguna copia nueva', (S.n('agendar'), S.hechos('agendar')))
    ok(DUDA in S.toast() or S.n('getData') > g0, 'K24: avisó que no llegó la confirmación y se actualizó sola', (S.toast(), S.n('getData') - g0))
    S.pasa(30000)
    ok(S.n('agendar') == 1 and historia(S, lid) == [(lid, 'Consulta agendada', 'A')], 'K24: sigue habiendo un solo pedido y una sola agendada', (S.n('agendar'), S.api.hist))
    sin_errores(S, 'K24'); S.cerrar()

@caso
def K25(b):
    """Celular dormido 11 minutos (el motor ya olvidó el número) con un guardado que había entrado: al despertar NO se manda de nuevo."""
    S = Ses(b, BASE, 'Fran'); lid = abrir_agendar(S)
    S.plan['agendar'] = ['A']
    S.p.click('#sheet.on [data-saveag]'); S.p.wait_for_timeout(200)
    S.duerme(660000); S.pasa(50000)
    ok(S.n('agendar') == 1 and S.hechos('agendar') == 1 and historia(S, lid) == [(lid, 'Consulta agendada', 'A')], 'K25: un solo pedido; no pasó a Reagenda', (S.n('agendar'), S.hechos('agendar'), S.api.hist))
    sin_errores(S, 'K25'); S.cerrar()


with sync_playwright() as pw:
    br = pw.chromium.launch()
    for f in CASOS:
        if SOLO and f.__name__ not in SOLO: continue
        print('\n— %s: %s' % (f.__name__, (f.__doc__ or '').strip().split('\n')[0]), flush=True)
        try: f(br)
        except Exception as e:
            ok(False, '%s: la prueba se cortó' % f.__name__, repr(e)[:300])
    br.close()
srv.shutdown()
bien = sum(1 for c, _ in RES if c); mal = [t for c, t in RES if not c]
print('\n==== %d comprobaciones: %d bien, %d con falla' % (len(RES), bien, len(mal)))
for t in mal: print('   FALLA ' + t)
