# -*- coding: utf-8 -*-
"""Pedidos que Google deja sin contestar (incidente del 09/12). TODO CON DATOS FALSOS.
Uso: python3 pruebas/probar_colgados2.py <carpeta con index.html> <carpeta de salida> [grupos o casos separados por coma: R,W,V,G,T,N o R1,W4…]
R = lecturas · W = guardados que se pueden repetir · V = guardados que se verifican mirando la ficha · G = el resto
T = reporte y cierre del turno · N = cargar y agendar a alguien nuevo
El reloj de la página queda EN PAUSA y avanza de a pasos (pasa() en colgados2_base.py): así los segundos son exactos y las respuestas
entran entre paso y paso. Con un solo run_for largo no entra ninguna respuesta y la app repite pedidos que en la realidad no repetiría.
Tarda unos 10 minutos entera; de a un grupo, 2 a 4.
Modo A = el motor guardó pero la respuesta no llegó · Modo B = el pedido no llegó a ejecutarse (ver base.py)."""
import sys, os
from colgados2_base import *

SRC = os.path.abspath(sys.argv[1]); OUT = os.path.abspath(sys.argv[2]); os.makedirs(OUT, exist_ok=True)
GRUPOS = (sys.argv[3] if len(sys.argv) > 3 else 'R,W,V,G,T,N').split(',')
DUDA = 'No llegó la confirmación'
NOQUEDO = 'No se guardó: el servidor no respondió'
srv = servir(SRC); BASE = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
CASOS = []
def caso(grupo):
    def deco(f): CASOS.append((grupo, f)); return f
    return deco
def sin_errores(S, nombre): ok(not S.errs, '%s: sin errores de JavaScript' % nombre, S.errs)

# =============================================================== R: lecturas
@caso('R')
def R1(b):
    """Actualizar y el pedido se cuelga: a los 12 s sale otro igual y la pantalla se actualiza con ese."""
    S = Sesion(b, BASE, 'Fran'); n0 = S.n('getData'); S.plan['getData'] = ['B']
    S.p.click('#btnRefresh'); S.pasa(11000)
    ok(S.n('getData') - n0 == 1 and S.gira(), 'R1: a los 11 s hay un solo pedido y la app sigue esperando', (S.n('getData') - n0, S.gira()))
    S.pasa(1500)
    ok(S.n('getData') - n0 == 2, 'R1: a los 12 s salió el segundo pedido', S.n('getData') - n0)
    ok(not S.gira(), 'R1: con la respuesta del segundo la pantalla quedó actualizada (12,5 s en vez de 36,5 s)')
    ok(S.cancelados('getData') == 1, 'R1: el pedido colgado se canceló', S.abort)
    ok(S.cartel() == '', 'R1: no aparece ningún cartel', S.cartel())
    S.pasa(30000)
    ok(S.n('getData') - n0 == 2, 'R1: después no sale ningún pedido de más', S.n('getData') - n0)
    sin_errores(S, 'R1'); S.cerrar()

@caso('R')
def R2(b):
    """Se cuelgan los dos primeros: el tercero (a los 24 s) contesta."""
    S = Sesion(b, BASE, 'Fran'); n0 = S.n('getData'); S.plan['getData'] = ['B', 'B']
    S.p.click('#btnRefresh'); S.pasa(23000)
    ok(S.n('getData') - n0 == 2 and S.gira(), 'R2: a los 23 s van dos pedidos y sigue esperando', S.n('getData') - n0)
    S.pasa(1500)
    ok(S.n('getData') - n0 == 3 and not S.gira(), 'R2: a los 24 s salió el tercero y con ese se actualizó', (S.n('getData') - n0, S.gira()))
    ok(S.cancelados('getData') == 2, 'R2: los dos colgados se cancelaron', S.abort)
    sin_errores(S, 'R2'); S.cerrar()

@caso('R')
def R3(b):
    """No contesta ninguno: cartel de "el servidor no está respondiendo" (no "Sin conexión") y la app sigue probando sola hasta que vuelve."""
    S = Sesion(b, BASE, 'Fran'); n0 = S.n('getData'); S.plan['getData'] = ['B'] * 6
    S.p.click('#btnRefresh'); S.pasa(35500)
    ok(S.n('getData') - n0 == 3 and S.cartel() == '', 'R3: primera vuelta de 35 s con 3 pedidos, todavía sin cartel', (S.n('getData') - n0, S.cartel()))
    S.pasa(37000)   # 72,5 s
    ok(S.n('getData') - n0 == 6, 'R3: segunda vuelta con otros 3 pedidos (6 en total)', S.n('getData') - n0)
    c = S.cartel(); S.foto(OUT, 'R3_cartel_servidor')
    ok('servidor no está respondiendo' in c and 'Sin conexión' not in c, 'R3: el cartel dice que el servidor no responde y que la app sigue probando', c)
    ok(not S.gira(), 'R3: la app no queda girando')
    S.pasa(4500)    # 77 s: reintento solo a los 4 s
    ok(S.n('getData') - n0 == 7, 'R3: a los 4 s la app volvió a pedir sola', S.n('getData') - n0)
    ok(S.cartel() == '', 'R3: cuando el servidor contestó, el cartel se fue solo (sin tocar nada)', S.cartel())
    ok(S.cancelados('getData') == 6, 'R3: los 6 colgados se cancelaron', len(S.abort))
    sin_errores(S, 'R3'); S.cerrar()

@caso('R')
def R4(b):
    """Sin internet de verdad: el cartel sigue siendo "Sin conexión" y también se recupera solo."""
    S = Sesion(b, BASE, 'Fran'); n0 = S.n('getData'); S.plan['getData'] = ['red'] * 3
    S.p.click('#btnRefresh'); S.pasa(6500)
    c = S.cartel(); S.foto(OUT, 'R4_cartel_sin_conexion')
    ok(S.n('getData') - n0 == 3, 'R4: tres intentos seguidos (como antes)', S.n('getData') - n0)
    ok(c.startswith('Sin conexión'), 'R4: el cartel dice "Sin conexión"', c)
    S.pasa(4500)
    ok(S.n('getData') - n0 == 4 and S.cartel() == '', 'R4: a los 4 s probó sola y el cartel se fue', (S.n('getData') - n0, S.cartel()))
    sin_errores(S, 'R4'); S.cerrar()

@caso('R')
def R5(b):
    """Abrir la app por primera vez y el primer pedido de datos se cuelga: carga a los 12 s (antes: "Cargando…" 35 s o más)."""
    S = Sesion(b, BASE, 'Fran', entrar=False); S.plan['getData'] = ['B']
    p = S.p; S.abrir()
    p.click('button[data-yo="Fran"]'); S.pasa(500, paso=250); p.fill('#pin', '1234'); S.pasa(1000, paso=250)
    S.pasa(10000)
    t = p.inner_text('#ttl').replace('\n', ' ')
    ok('Cargando' in t and S.n('getData') == 1, 'R5: a los 11 s sigue en "Cargando…" con un pedido', (t, S.n('getData')))
    S.pasa(2000)
    t = p.inner_text('#ttl').replace('\n', ' ')
    ok('Cargando' not in t and S.n('getData') == 2, 'R5: a los 12 s salió el segundo pedido y la app abrió', (t, S.n('getData')))
    sin_errores(S, 'R5'); S.cerrar()

@caso('R')
def R6(b):
    """La lista de nombres para entrar (equipoLogin) se cuelga en un celular que nunca abrió la app: aparece a los 12 s."""
    S = Sesion(b, BASE, 'Fran', entrar=False); S.plan['equipoLogin'] = ['B']
    p = S.p; p.goto(BASE); p.wait_for_timeout(700); p.clock.pause_at('2026-11-05T11:20:03-03:00'); S.reloj = 0   # 3 s después de abrir
    S.pasa(8000)
    ok(p.locator('button[data-yo]').count() == 0 and S.n('equipoLogin') == 1, 'R6: a los 11 s todavía no están los nombres (un pedido)', S.n('equipoLogin'))
    S.pasa(2000)
    ok(p.locator('button[data-yo="Fran"]').count() == 1 and S.n('equipoLogin') == 2, 'R6: a los 12 s salió el segundo pedido y aparecieron los nombres', S.n('equipoLogin'))
    sin_errores(S, 'R6'); S.cerrar()

@caso('R')
def R7(b):
    """Un error que SÍ contesta el servidor no se repite en paralelo ni se reintenta como corte; la carga igual se vuelve a pedir sola."""
    S = Sesion(b, BASE, 'Fran'); n0 = S.n('getData'); S.plan['getData'] = [('err', 'Error de prueba del motor')]
    S.p.click('#btnRefresh'); S.pasa(3000)
    ok(S.n('getData') - n0 == 1, 'R7: un solo pedido (no se repite algo que el servidor contestó con error)', S.n('getData') - n0)
    ok('servidor no está respondiendo' in S.cartel(), 'R7: cartel del servidor', S.cartel())
    S.pasa(2000)
    ok(S.n('getData') - n0 == 2 and S.cartel() == '', 'R7: a los 4 s se pidió sola y el cartel se fue', (S.n('getData') - n0, S.cartel()))
    sin_errores(S, 'R7'); S.cerrar()

@caso('R')
def R8(b):
    """Compu: ir a otra ventana y volver justo cuando el pedido repetido está por contestar. Ya no se corta ni se empieza de nuevo."""
    S = Sesion(b, BASE, 'Fran'); n0 = S.n('getData'); S.plan['getData'] = ['B', 'ret']
    S.p.click('#btnRefresh'); S.pasa(12500)
    ok(S.n('getData') - n0 == 2, 'R8: a los 12 s salió el pedido repetido', S.n('getData') - n0)
    S.visible(False); S.pasa(500); S.visible(True); S.pasa(1000)     # vuelve a los 13,5-14 s
    ok(S.n('getData') - n0 == 2 and not S.abort, 'R8: al volver no se cortó nada ni salió un tercer pedido', (S.n('getData') - n0, S.abort))
    S.soltar(); S.pasa(1000)
    ok(not S.gira() and S.cartel() == '', 'R8: cuando contesta el repetido la pantalla queda actualizada (15 s; antes, unos 30)', (S.gira(), S.cartel()))
    S.pasa(8000)
    ok(S.n('getData') - n0 == 2, 'R8: en total dos pedidos', S.n('getData') - n0)
    sin_errores(S, 'R8'); S.cerrar()

@caso('R')
def R8b(b):
    """Volver a la app a los 20 s con dos pedidos sin respuesta: sale otro en el momento (sin esperar a los 24 s)."""
    S = Sesion(b, BASE, 'Fran'); n0 = S.n('getData'); S.plan['getData'] = ['B', 'B']
    S.p.click('#btnRefresh'); S.pasa(12500)
    S.visible(False); S.pasa(7500); S.visible(True); S.pasa(1000)    # vuelve a los 20 s
    ok(S.n('getData') - n0 == 3 and not S.gira(), 'R8b: al volver salió el tercer pedido y con ese se actualizó', (S.n('getData') - n0, S.gira()))
    S.pasa(10000)
    ok(S.n('getData') - n0 == 3, 'R8b: después no sale ninguno de más', S.n('getData') - n0)
    sin_errores(S, 'R8b'); S.cerrar()

@caso('R')
def R8c(b):
    """Celular dormido 2 minutos con una lectura en camino: al despertar sale UN pedido nuevo (no dos juntos) y la pantalla se actualiza."""
    S = Sesion(b, BASE, 'Fran'); n0 = S.n('getData'); S.plan['getData'] = ['B', 'ret']
    S.p.click('#btnRefresh'); S.p.wait_for_timeout(200)
    S.visible(False); S.p.wait_for_timeout(50); S.p.clock.fast_forward(120000); S.reloj += 120000; S.p.wait_for_timeout(150)
    ok(S.n('getData') - n0 == 2, 'R8c: con los relojes atrasados sale un solo pedido nuevo (no dos)', S.n('getData') - n0)
    S.visible(True); S.pasa(1000)
    ok(S.n('getData') - n0 == 2, 'R8c: al volver a la vista no se suma otro (recién salió uno)', S.n('getData') - n0)
    S.soltar(); S.pasa(1500)
    ok(not S.gira() and S.cartel() == '', 'R8c: con esa respuesta la pantalla queda actualizada, sin cartel', (S.gira(), S.cartel()))
    sin_errores(S, 'R8c'); S.cerrar()

@caso('R')
def R8d(b):
    """Salir 9 s y volver con una lectura colgada: todavía no pasaron los 12 s, no se hace nada de más; a los 12 s sale el repetido."""
    S = Sesion(b, BASE, 'Fran'); n0 = S.n('getData'); S.plan['getData'] = ['B']
    S.p.click('#btnRefresh'); S.p.wait_for_timeout(200)
    S.visible(False); S.pasa(9000); S.visible(True); S.pasa(1500)
    ok(S.n('getData') - n0 == 1 and S.gira(), 'R8d: a los 10,5 s sigue con un solo pedido', (S.n('getData') - n0, S.gira()))
    S.pasa(2500)
    ok(S.n('getData') - n0 == 2 and not S.gira(), 'R8d: a los 12 s salió el repetido y se actualizó', (S.n('getData') - n0, S.gira()))
    sin_errores(S, 'R8d'); S.cerrar()

@caso('R')
def R9(b):
    """WhatsApp: wspDatos colgado ya no deja "Armando los mensajes…" para siempre (se corta, se repite y la próxima vez se vuelve a pedir)."""
    S = Sesion(b, BASE, 'Fran', entrar=False); S.plan['wspDatos'] = ['B']
    S.entrar()
    ok(S.n('wspDatos') == 1, 'R9: el primer wspDatos quedó colgado', S.n('wspDatos'))
    S.pasa(11000)
    ok(S.n('wspDatos') == 2, 'R9: a los 12 s salió el segundo', S.n('wspDatos'))
    S.p.click('#nav button[data-view="tareas"]'); S.pasa(1000)
    bt = S.p.locator('li.tk [data-wsp]').first; bt.scroll_into_view_if_needed(); bt.click(); S.pasa(1200)
    ok(S.p.locator('#wspDlg [data-wspok]').count() == 1, 'R9: la ventana del mensaje abre con el texto listo')
    sin_errores(S, 'R9'); S.cerrar()

# =============================================================== W: guardados que se pueden repetir
def ff_boton(S, fase='A'):
    p = S.p; p.click('#nav button[data-view="tareas"]'); S.pasa(1200)
    p.evaluate("document.querySelector('#ffSec') && document.querySelector('#ffSec').scrollIntoView()"); p.wait_for_timeout(200)
    bt = p.locator('ul.ff [data-scfase="%s"]' % fase).first
    return bt, bt.get_attribute('data-scid')

@caso('W')
def W1(b):
    """Cambiar fase, el motor guardó y la respuesta no llegó (modo A): a los 12 s la app mira la ficha, ve que quedó y sigue. No se manda dos veces."""
    S = Sesion(b, BASE, 'Fran'); bt, lid = ff_boton(S)
    S.plan['cambiarFase'] = ['A']; g0 = S.n('getData')
    bt.click(); S.pasa(11000)
    ok(S.n('cambiarFase') == 1 and S.n('getLead') == 0, 'W1: a los 11 s un solo pedido, todavía sin mirar la ficha', (S.n('cambiarFase'), S.n('getLead')))
    S.pasa(2500)
    ok(S.n('getLead') == 1, 'W1: a los 12 s miró la ficha', S.n('getLead'))
    ok(S.cancelados('cambiarFase') == 1, 'W1: el pedido colgado se canceló', S.abort)
    S.pasa(50000)
    ok(S.n('cambiarFase') == 1, 'W1: no se mandó de nuevo', S.n('cambiarFase'))
    ok(S.api._find(lid)['fase'] == 'A' and len([h for h in S.api.hist if h[0] == lid]) == 1, 'W1: en la planilla quedó en A, una sola vez en el historial', S.api.hist)
    ok(DUDA not in S.toast() and 'No se pudo' not in S.toast(), 'W1: sin aviso de error', S.toast())
    ok(S.p.evaluate("()=>!!window.__appOcupado && !window.__appOcupado()"), 'W1: la app no queda con un guardado pendiente')
    sin_errores(S, 'W1'); S.cerrar()

@caso('W')
def W2(b):
    """Cambiar fase y el pedido no llegó a ejecutarse (modo B): a los 30 s se corta, se manda de nuevo y queda guardado."""
    S = Sesion(b, BASE, 'Fran'); bt, lid = ff_boton(S)
    S.plan['cambiarFase'] = ['B']
    bt.click(); S.pasa(29000)
    ok(S.n('cambiarFase') == 1 and S.n('getLead') == 2, 'W2: a los 29 s un pedido y dos miradas a la ficha (12 s y 24 s)', (S.n('cambiarFase'), S.n('getLead')))
    ok(S.api._find(lid)['fase'] == '', 'W2: todavía no está guardado')
    S.pasa(3500)
    ok(S.n('cambiarFase') == 2, 'W2: a los 31,5 s se mandó de nuevo', S.n('cambiarFase'))
    ok(S.api._find(lid)['fase'] == 'A' and len([h for h in S.api.hist if h[0] == lid]) == 1, 'W2: quedó en A, una sola vez', S.api.hist)
    ok(DUDA not in S.toast(), 'W2: sin aviso de error', S.toast())
    ok(S.cancelados('cambiarFase') == 1, 'W2: el primero se canceló (no puede entrar más tarde)', S.abort)
    sin_errores(S, 'W2'); S.cerrar()

@caso('W')
def W3(b):
    """Ni el primero ni el repetido contestan: a los 61,5 s avisa (9 s a la vista), vuelve atrás y la app se actualiza sola."""
    S = Sesion(b, BASE, 'Fran'); bt, lid = ff_boton(S)
    S.plan['cambiarFase'] = ['B', 'B']; g0 = S.n('getData')
    bt.click(); S.pasa(61000)
    ok(S.n('cambiarFase') == 2 and DUDA not in S.toast(), 'W3: a los 61 s van dos pedidos y todavía no avisó', (S.n('cambiarFase'), S.toast()))
    S.pasa(1500)
    t = S.toast(); S.foto(OUT, 'W3_aviso_duda')
    ok(DUDA in t, 'W3: aviso "No llegó la confirmación…"', t)
    S.pasa(5000)
    ok(DUDA in S.toast(), 'W3: el aviso sigue a la vista 5 s después (antes los avisos duraban 2,8 s)', S.toast())
    ok(S.n('getData') - g0 >= 1, 'W3: la app pidió los datos de nuevo sola', S.n('getData') - g0)
    ok(S.n('cambiarFase') == 2, 'W3: no hubo un tercer pedido', S.n('cambiarFase'))
    ok(S.p.locator('ul.ff [data-scid="%s"][data-scfase="A"]' % lid).count() == 1, 'W3: el lead vuelve a "Falta la fase" con sus botones (no se guardó)')
    ok(S.p.evaluate("()=>!window.__appOcupado()"), 'W3: la app no queda con un guardado pendiente')
    sin_errores(S, 'W3'); S.cerrar()

def conf_boton(S, valor='Confirmó'):
    p = S.p; p.click('#nav button[data-view="tareas"]'); S.pasa(1200)
    bt = p.locator('li.tk button.cbtn[data-conf$="|%s"]:not(.on)' % valor).first
    bt.scroll_into_view_if_needed()
    return bt, bt.get_attribute('data-conf')

@caso('W')
def W4(b):
    """Dos toques seguidos sobre el mismo lead: el primero se cuelga, el segundo entra. El viejo NO se manda de nuevo (pisaría al nuevo)."""
    S = Sesion(b, BASE, 'Fran'); p = S.p; lid, campo = 'P008', 'confPrev'
    p.click('#nav button[data-view="agenda"]'); S.pasa(1000)
    p.locator('[data-open="%s"]' % lid).first.click(); S.pasa(800)
    S.plan['saveAction'] = ['B']
    bt = p.locator('#sheet button.cbtn[data-conf="%s|%s|Confirmó"]' % (lid, campo)).first; bt.scroll_into_view_if_needed(); bt.click(); S.pasa(3000)
    p.locator('#sheet button.cbtn[data-conf="%s|%s|No respondió"]' % (lid, campo)).first.click(); S.pasa(2000)
    ok(S.n('saveAction') == 2 and S.api._find(lid)[campo] == 'No respondió', 'W4: el segundo toque entró: quedó "No respondió"', (S.n('saveAction'), S.api._find(lid)[campo]))
    S.pasa(26500)   # 31,5 s del primero
    ok(S.n('saveAction') == 2, 'W4: el primero se cortó a los 30 s y no se volvió a mandar', S.n('saveAction'))
    S.pasa(10000)
    ok(S.n('saveAction') == 2 and S.api._find(lid)[campo] == 'No respondió', 'W4: en la planilla sigue "No respondió"', (S.n('saveAction'), S.api._find(lid)[campo]))
    on = p.locator('#sheet button.cbtn.on[data-conf="%s|%s|No respondió"]' % (lid, campo)).count()
    ok(on == 1, 'W4: la pantalla muestra "No respondió" después de actualizarse sola', on)
    ok(S.cancelados('saveAction') == 1, 'W4: el pedido viejo se canceló', S.abort)
    sin_errores(S, 'W4'); S.cerrar()

@caso('W')
def W5(b):
    """Abogada carga un resultado (no puede leer la ficha suelta, como en el motor real): a los 30 s se corta y se repite. Queda una sola vez."""
    S = Sesion(b, BASE, 'Mica'); p = S.p
    p.click('#nav button[data-view="agenda"]'); S.pasa(1000)
    r = p.locator('[data-result]').first; lid = r.get_attribute('data-result'); r.click(); S.pasa(600)
    p.click('#sheet [data-res="nofirmo"]'); S.pasa(300)
    m = p.query_selector('#sheet [data-motivo]')
    if m: m.click(); S.pasa(200)
    S.plan['saveAction'] = ['A']
    p.click('#sheet [data-save]'); S.pasa(29000)
    ok(S.n('saveAction') == 1 and S.n('getLead') == 2, 'W5: un pedido y dos miradas a la ficha que el motor le niega', (S.n('saveAction'), S.n('getLead')))
    S.pasa(3500)
    ok(S.n('saveAction') == 2, 'W5: a los 31,5 s se mandó de nuevo', S.n('saveAction'))
    ok(S.api._find(lid)['fase'] == 'Seguimiento', 'W5: quedó "Vino y no firmó"', S.api._find(lid)['fase'])
    ok(DUDA not in S.toast() and 'No se pudo' not in S.toast(), 'W5: sin aviso de error', S.toast())
    sin_errores(S, 'W5'); S.cerrar()

@caso('W')
def W6(b):
    """«La planilla está ocupada» (lo contesta el motor): avisa enseguida, como antes. No se repite ni se mira la ficha."""
    S = Sesion(b, BASE, 'Fran'); bt, lid = ff_boton(S)
    S.plan['cambiarFase'] = [('err', 'La planilla está ocupada, probá de nuevo en unos segundos.')]
    bt.click(); S.pasa(1500)
    ok('ocupada' in S.toast(), 'W6: avisa "La planilla está ocupada"', S.toast())
    S.pasa(40000)
    ok(S.n('cambiarFase') == 1 and S.n('getLead') == 0, 'W6: un solo pedido, sin miradas a la ficha', (S.n('cambiarFase'), S.n('getLead')))
    sin_errores(S, 'W6'); S.cerrar()

@caso('W')
def W7(b):
    """«Contacté» (levantarLead): guardó, la respuesta no llegó y se repite. Al repetirse el motor devuelve el nombre como figura en la planilla
    (otro que el de la app): no tiene que avisarle a Fran que "ya lo había levantado" esa misma persona."""
    S = Sesion(b, BASE, 'Fran'); p = S.p
    p.click('#nav button[data-view="tareas"]'); S.pasa(1200)
    bt = p.locator('[data-levante]').first; lid = bt.get_attribute('data-levante'); bt.scroll_into_view_if_needed()
    S.plan['levantarLead'] = ['A']
    bt.click(); S.pasa(10500)
    ok(S.n('levantarLead') == 1 and S.api._find(lid)['intaker'] == 'Fran Planilla', 'W7: a los 10 s (pasó el Deshacer) salió el pedido y el motor guardó', (S.n('levantarLead'), S.api._find(lid)['intaker']))
    S.pasa(32500)
    ok(S.n('levantarLead') == 2, 'W7: a los 30 s se cortó y se repitió', S.n('levantarLead'))
    ok('Ya lo había levantado' not in S.toast() and DUDA not in S.toast(), 'W7: sin aviso raro', S.toast())
    sin_errores(S, 'W7'); S.cerrar()

@caso('W')
def W8(b):
    """La respuesta del pedido cortado llega tarde (después de que el repetido ya contestó): se ignora, sin errores."""
    S = Sesion(b, BASE, 'Fran'); bt, lid = ff_boton(S)
    S.plan['cambiarFase'] = ['ret']; S.plan['getLead'] = [('err', 'x'), ('err', 'x')]
    bt.click(); S.pasa(32500)
    ok(S.n('cambiarFase') == 2 and S.api._find(lid)['fase'] == 'A', 'W8: se repitió y quedó en A', S.n('cambiarFase'))
    S.soltar(); S.pasa(2000)
    ok(S.api._find(lid)['fase'] == 'A' and DUDA not in S.toast(), 'W8: la respuesta tardía no cambia nada', S.toast())
    sin_errores(S, 'W8'); S.cerrar()

@caso('W')
def W9(b):
    """Celular dormido 2 minutos con un guardado en camino que no llegó (modo B): al volver se manda de nuevo solo."""
    S = Sesion(b, BASE, 'Fran'); bt, lid = ff_boton(S)
    S.plan['cambiarFase'] = ['B']
    bt.click(); S.p.wait_for_timeout(200)
    S.duerme(120000); S.pasa(14000)
    ok(S.n('cambiarFase') == 2 and S.api._find(lid)['fase'] == 'A', 'W9: al volver se repitió y quedó en A', (S.n('cambiarFase'), S.api._find(lid)['fase']))
    ok(DUDA not in S.toast(), 'W9: sin aviso de error', S.toast())
    sin_errores(S, 'W9'); S.cerrar()

@caso('W')
def W10(b):
    """Celular dormido 2 minutos; el guardado SÍ había entrado (modo A): al volver la app mira la ficha y no lo manda de nuevo."""
    S = Sesion(b, BASE, 'Fran'); bt, lid = ff_boton(S)
    S.plan['cambiarFase'] = ['A']
    bt.click(); S.p.wait_for_timeout(200)
    S.duerme(120000); S.pasa(14000)
    ok(S.n('cambiarFase') == 1 and S.n('getLead') >= 1, 'W10: miró la ficha y no repitió el guardado', (S.n('cambiarFase'), S.n('getLead')))
    ok(DUDA not in S.toast(), 'W10: sin aviso de error', S.toast())
    sin_errores(S, 'W10'); S.cerrar()

@caso('W')
def W11(b):
    """Celular dormido más de 5 minutos con un guardado que no llegó: ya no se manda solo (sería un cambio viejo); avisa y actualiza."""
    S = Sesion(b, BASE, 'Fran'); bt, lid = ff_boton(S)
    S.plan['cambiarFase'] = ['B']
    bt.click(); S.p.wait_for_timeout(200)
    S.duerme(400000); S.pasa(14000)
    ok(S.n('cambiarFase') == 1, 'W11: no se repitió solo', S.n('cambiarFase'))
    ok(S.api._find(lid)['fase'] == '', 'W11: no se guardó nada viejo')
    sin_errores(S, 'W11'); S.cerrar()

# =============================================================== V: guardados que se verifican mirando la ficha
def abrir_agendar(S, nombre='Oscar Lead Test'):
    p = S.p; p.click('#nav button[data-view="agendar"]'); S.pasa(1200)
    fila = p.locator('li.pa', has_text=nombre).first; fila.scroll_into_view_if_needed()
    lid = fila.get_attribute('data-ficha')
    fila.locator('[data-agendar]').first.click(); S.pasa(800)
    prox = p.locator('#sheet.on [data-agprox]')
    if prox.count(): prox.first.click()
    else:
        p.locator('#sheet.on [data-slot]').first.click()
    S.pasa(500)
    return lid

@caso('V')
def V1(b):
    """Agendar, el motor guardó y la respuesta no llegó (modo A): a los 12 s la app mira la ficha y la da por agendada. No se agenda dos veces."""
    S = Sesion(b, BASE, 'Fran'); lid = abrir_agendar(S)
    S.plan['agendar'] = ['A']
    S.p.click('#sheet.on [data-saveag]'); S.pasa(11000)
    ok(S.n('agendar') == 1 and S.n('getLead') == 0, 'V1: a los 11 s un pedido, sin mirar la ficha todavía', (S.n('agendar'), S.n('getLead')))
    S.pasa(2500)
    ok(S.n('getLead') == 1 and S.cancelados('agendar') == 1, 'V1: a los 12 s miró la ficha y canceló el pedido colgado', (S.n('getLead'), S.abort))
    S.pasa(60000)
    l = S.api._find(lid)
    ok(S.n('agendar') == 1 and l['fase'] == 'Consulta agendada' and [h for h in S.api.hist if h[0] == lid] == [(lid, 'Consulta agendada', 'A')], 'V1: quedó "Consulta agendada" una sola vez (no pasó a Reagenda)', (S.n('agendar'), l['fase'], S.api.hist))
    ok(DUDA not in S.toast() and NOQUEDO not in S.toast() and 'No se pudo' not in S.toast(), 'V1: sin aviso de error', S.toast())
    S.p.evaluate("()=>{const x=document.querySelector('#sheet.on [data-close]'); if (x) x.click();}"); S.pasa(12000)
    ok(S.p.evaluate("()=>!window.__appOcupado()"), 'V1: sin guardados pendientes')
    sin_errores(S, 'V1'); S.cerrar()

@caso('V')
def V2(b):
    """Agendar y el pedido no llegó a ejecutarse (modo B): a los 40 s la app mira la ficha, ve que NO quedó y lo dice claro. No se repite sola."""
    S = Sesion(b, BASE, 'Fran'); lid = abrir_agendar(S)
    S.plan['agendar'] = ['B']
    S.p.click('#sheet.on [data-saveag]'); S.pasa(39000)
    ok(S.n('agendar') == 1 and S.n('getLead') == 2 and NOQUEDO not in S.toast(), 'V2: a los 39 s un pedido, dos miradas, todavía sin aviso', (S.n('agendar'), S.n('getLead'), S.toast()))
    S.pasa(2500)
    t = S.toast(); S.foto(OUT, 'V2_no_quedo')
    ok(NOQUEDO in t, 'V2: aviso "No se guardó: el servidor no respondió. Probá de nuevo."', t)
    ok(S.n('agendar') == 1 and S.api._find(lid)['fase'] == 'A', 'V2: no se mandó de nuevo sola y en la planilla sigue en A', (S.n('agendar'), S.api._find(lid)['fase']))
    ok(S.p.locator('#sheet.on [data-saveag]').count() == 1, 'V2: la ventana de agendar vuelve a abrirse con lo elegido')
    S.pasa(3000)
    S.p.click('#sheet.on [data-saveag]'); S.pasa(3000)
    l = S.api._find(lid)
    ok(S.n('agendar') == 2 and l['fase'] == 'Consulta agendada' and len([h for h in S.api.hist if h[0] == lid]) == 1, 'V2: al tocar Agendar de nuevo queda "Consulta agendada" una sola vez', (S.n('agendar'), l['fase'], S.api.hist))
    sin_errores(S, 'V2'); S.cerrar()

@caso('V')
def V3(b):
    """Agendar guardó (modo A) y además no se puede leer la ficha: la app avisa que no sabe, se actualiza sola y, si tocan Agendar de nuevo
    con lo mismo, NO lo manda otra vez (lo dejaría como Reagenda)."""
    S = Sesion(b, BASE, 'Fran'); lid = abrir_agendar(S)
    S.plan['agendar'] = ['A']; S.plan['getLead'] = [('err', 'Error de prueba')] * 6
    S.plan['getData'] = ['ret']     # la actualización que la app pide sola después del aviso queda retenida un rato
    S.p.click('#sheet.on [data-saveag]'); S.pasa(41500)
    t = S.toast(); S.foto(OUT, 'V3_duda')
    ok(DUDA in t, 'V3: aviso "No llegó la confirmación de que se guardó…"', t)
    ok(S.p.locator('#sheet.on [data-saveag]').count() == 1, 'V3: se reabre la ventana de agendar')
    # toque inmediato, antes de que llegue la actualización: se frena
    S.pasa(1000)
    ok(len(S.ret) == 1, 'V3: la app pidió sola la actualización', len(S.ret))
    S.p.click('#sheet.on [data-saveag]'); S.pasa(600)
    ok(S.n('agendar') == 1 and 'Un momento' in S.toast(), 'V3: un toque apurado se frena con "Un momento: la app se está actualizando…"', (S.n('agendar'), S.toast()))
    S.soltar(); S.pasa(2500)
    bt = S.p.locator('#sheet.on [data-saveag]')
    if bt.count(): bt.click(); S.pasa(1500)
    l = S.api._find(lid); t = S.toast(); S.foto(OUT, 'V3_ya_agendada')
    ok(S.n('agendar') == 1, 'V3: con la app ya actualizada, tocar Agendar con lo mismo no manda nada', S.n('agendar'))
    ok('Ya está agendada así' in t or not bt.count(), 'V3: avisa "Ya está agendada así…"', t)
    ok(l['fase'] == 'Consulta agendada' and len([h for h in S.api.hist if h[0] == lid]) == 1, 'V3: en la planilla quedó "Consulta agendada" una sola vez', (l['fase'], S.api.hist))
    sin_errores(S, 'V3'); S.cerrar()

def abrir_nota(S, texto):
    p = S.p; p.click('#nav button[data-view="agendar"]'); S.pasa(1200)
    e = p.locator('li.pa', has_text='Oscar Lead Test').first; e.scroll_into_view_if_needed(); lid = e.get_attribute('data-ficha'); e.locator('.pa-who').click(); S.pasa(800)
    p.click('#sheet [data-fimodo="nota"]'); S.pasa(300); p.fill('#notaTxt', texto); S.pasa(200)
    return lid

def veces_nota(S, lid, texto):
    return sum(c['text'].count(': ' + texto) for c in (S.api._find(lid).get('comentarios') or []))

@caso('V')
def V4(b):
    """Nota, el motor guardó y la respuesta no llegó: a los 12 s la app la ve en la ficha y avisa "Nota guardada". Una sola vez."""
    S = Sesion(b, BASE, 'Fran'); tx = 'No atiende, le escribí (prueba)'; lid = abrir_nota(S, tx)
    S.plan['agregarNota'] = ['A']
    S.p.click('#sheet [data-notasave]'); S.pasa(13500)
    ok('Nota guardada' in S.toast(), 'V4: "✔ Nota guardada." a los 12-13 s', S.toast())
    S.pasa(40000)
    ok(S.n('agregarNota') == 1 and veces_nota(S, lid, tx) == 1, 'V4: la nota quedó una sola vez', (S.n('agregarNota'), veces_nota(S, lid, tx)))
    sin_errores(S, 'V4'); S.cerrar()

@caso('V')
def V5(b):
    """Nota que no llegó a guardarse: a los 40 s avisa que mire cómo quedó (no afirma nada), deja el texto en el cuadro y no la manda sola."""
    S = Sesion(b, BASE, 'Fran'); tx = 'Llamar mañana a la tarde (prueba)'; lid = abrir_nota(S, tx)
    S.plan['agregarNota'] = ['B']
    S.p.click('#sheet [data-notasave]'); S.pasa(41500)
    ok(DUDA in S.toast(), 'V5: aviso "No llegó la confirmación…"', S.toast())
    v = S.p.eval_on_selector('#notaTxt', 'e=>e.value') if S.p.query_selector('#notaTxt') else ''
    ok(tx in v, 'V5: el texto vuelve al cuadro para no perderlo', v)
    ok(S.n('agregarNota') == 1 and veces_nota(S, lid, tx) == 0, 'V5: no se mandó sola de nuevo', S.n('agregarNota'))
    sin_errores(S, 'V5'); S.cerrar()

@caso('V')
def V6(b):
    """«Pidió reagendar, sin día todavía» (el caso del 09/12): guardó y la respuesta no llegó. A los 12 s la app lo confirma mirando la ficha."""
    S = Sesion(b, BASE, 'Fran'); p = S.p
    p.click('#nav button[data-view="agenda"]'); S.pasa(1000)
    e = p.locator('[data-open]').first; lid = e.get_attribute('data-open'); e.click(); S.pasa(800)
    bt = p.locator('#sheet [data-reagsindia]'); bt.scroll_into_view_if_needed(); bt.click(); S.pasa(400)
    S.plan['reagendaSinDia'] = ['A']
    p.locator('#sheet [data-reagsindia]').click(); S.pasa(13500)
    l = S.api._find(lid)
    ok(S.n('reagendaSinDia') == 1 and S.n('getLead') == 1 and l['fase'] == 'Reagenda' and not l['fecha'], 'V6: un pedido, una mirada y quedó en Reagenda sin día', (S.n('reagendaSinDia'), S.n('getLead'), l['fase'], l['fecha']))
    S.pasa(40000)
    ok(S.n('reagendaSinDia') == 1 and DUDA not in S.toast() and NOQUEDO not in S.toast(), 'V6: no se repite ni avisa error', (S.n('reagendaSinDia'), S.toast()))
    ok(S.cancelados('reagendaSinDia') == 1, 'V6: el pedido colgado se canceló: ya no puede entrar media hora después', S.abort)
    sin_errores(S, 'V6'); S.cerrar()

# =============================================================== G: el resto
@caso('G')
def G1(b):
    """WhatsApp oficial colgado: a los 40 s avisa "No sé si le llegó… Fijate en uChat" (antes podía tardar minutos). No se manda dos veces."""
    S = Sesion(b, BASE, 'Fran'); p = S.p
    p.click('#nav button[data-view="tareas"]'); S.pasa(1200)
    bt = p.locator('li.tk [data-wsp]').first; bt.scroll_into_view_if_needed(); bt.click(); S.pasa(900)
    S.plan['enviarWsp'] = ['A']
    p.locator('#wspDlg [data-wspok]').click(); S.pasa(39000)
    ok(S.n('enviarWsp') == 1 and 'No sé si le llegó' not in S.toast(), 'G1: a los 39 s sigue esperando', S.toast())
    S.pasa(2500)
    t = S.toast(); S.foto(OUT, 'G1_wsp')
    ok('No sé si le llegó' in t and 'uChat' in t, 'G1: aviso de mirar uChat antes de mandarlo de nuevo', t)
    S.pasa(20000)
    ok(S.n('enviarWsp') == 1 and len(S.api.wsp_enviados) == 1, 'G1: salió una sola vez', (S.n('enviarWsp'), len(S.api.wsp_enviados)))
    ok(S.cancelados('enviarWsp') == 1, 'G1: el pedido colgado se canceló', S.abort)
    sin_errores(S, 'G1'); S.cerrar()

@caso('G')
def G2(b):
    """Entrar con el PIN y el pedido se cuelga: a los 40 s avisa "probá de nuevo" (antes quedaba esperando sin fin). No se manda solo otra vez."""
    S = Sesion(b, BASE, 'Fran', entrar=False); S.plan['login'] = ['B']
    p = S.p; S.abrir()
    p.click('button[data-yo="Fran"]'); S.pasa(500, paso=250); p.fill('#pin', '1234'); S.pasa(500, paso=250)
    S.pasa(38000)
    ok(S.n('login') == 1, 'G2: un pedido de entrada', S.n('login'))
    S.pasa(2500)
    h = S.hoja()
    ok('no respondió a tiempo' in h, 'G2: la ventana avisa que el servidor no respondió a tiempo', h)
    ok(S.n('login') == 1, 'G2: no se repitió solo', S.n('login'))
    p.fill('#pin', '1234'); S.pasa(4000, paso=250)
    ok(S.n('login') == 2 and S.n('getData') >= 1, 'G2: poniendo el PIN de nuevo entra', (S.n('login'), S.n('getData')))
    sin_errores(S, 'G2'); S.cerrar()

@caso('G')
def G3(b):
    """Un guardado colgado ya no frena las actualizaciones para siempre: después del tope la app vuelve a traer datos nuevos."""
    S = Sesion(b, BASE, 'Fran'); p = S.p
    p.click('#nav button[data-view="tareas"]'); S.pasa(1200)
    bt = p.locator('li.tk [data-wsp]').first; bt.scroll_into_view_if_needed(); bt.click(); S.pasa(900)
    S.plan['enviarWsp'] = ['B']
    p.locator('#wspDlg [data-wspok]').click(); S.pasa(42000)
    g0 = S.n('getData'); S.pasa(3000)
    S.api.pa[0]['nombre'] = 'Nombre Cambiado Afuera (prueba)'
    p.click('#btnRefresh'); S.pasa(2500)
    p.click('#nav button[data-view="agendar"]'); S.pasa(1200)
    ok(p.locator('li.pa', has_text='Nombre Cambiado Afuera').count() == 1, 'G3: la pantalla muestra lo nuevo que hay en la planilla')
    sin_errores(S, 'G3'); S.cerrar()

@caso('G')
def G4(b):
    """Todo normal (nada colgado): mismos pedidos que antes, ninguno repetido ni cancelado, ninguna mirada a la ficha."""
    S = Sesion(b, BASE, 'Fran'); bt, lid = ff_boton(S)
    bt.click(); S.pasa(2500)
    bc, dc = conf_boton(S, 'Confirmó'); bc.click(); S.pasa(2500)
    lid2 = abrir_agendar(S); S.p.click('#sheet.on [data-saveag]'); S.pasa(3000)
    S.pasa(45000)
    de = {}
    for f, m in S.ped: de[f] = de.get(f, 0) + 1
    print('   G4 pedidos:', json.dumps(dict(sorted(de.items())), ensure_ascii=False))
    ok(de.get('cambiarFase') == 1 and de.get('saveAction') == 1 and de.get('agendar') == 1 and not de.get('getLead'), 'G4: un pedido por cada guardado y ninguna mirada a la ficha', de)
    ok(not S.abort, 'G4: ningún pedido cancelado', S.abort)
    ok(S.api._find(lid2)['fase'] == 'Consulta agendada', 'G4: la consulta quedó agendada')
    sin_errores(S, 'G4'); S.cerrar()


@caso('G')
def G5(b):
    """La app abierta 5 minutos sin tocar nada y sin nada colgado: los mismos pedidos de fondo que antes (ninguno repetido)."""
    S = Sesion(b, BASE, 'Fran'); i0 = len(S.ped)
    S.pasa(300000, paso=1000)
    de = {}
    for f, m in S.ped[i0:]: de[f] = de.get(f, 0) + 1
    print('   G5 pedidos en 5 minutos:', json.dumps(dict(sorted(de.items())), ensure_ascii=False))
    ok(de.get('getData') == 2 and not S.abort, 'G5: dos actualizaciones automáticas (una cada 2 minutos) y ningún pedido cancelado', (de, S.abort))
    sin_errores(S, 'G5'); S.cerrar()

@caso('G')
def G6(b):
    """Servidor lento pero sano (cada pedido tarda 6 s, como un día cargado): nada se repite ni se corta."""
    S = Sesion(b, BASE, 'Fran'); bt, lid = ff_boton(S)
    S.plan['cambiarFase'] = ['ret']; S.plan['getData'] = ['ret']
    bt.click(); S.pasa(6000); S.soltar(); S.pasa(1500)
    ok(S.api._find(lid)['fase'] == 'A' and S.n('cambiarFase') == 1 and S.n('getLead') == 0, 'G6: guardado de 6 s: un pedido, sin mirar la ficha', (S.n('cambiarFase'), S.n('getLead')))
    n0 = S.n('getData'); S.p.click('#btnRefresh'); S.pasa(6000); S.soltar(); S.pasa(1500)
    ok(S.n('getData') - n0 == 1 and not S.gira() and not S.abort, 'G6: lectura de 6 s: un solo pedido', (S.n('getData') - n0, S.abort))
    sin_errores(S, 'G6'); S.cerrar()

@caso('G')
def G7(b):
    """La planilla ocupada de verdad: el guardado tarda 22 s y contesta bien. No se corta ni se manda dos veces (solo se mira la ficha a los 12 s)."""
    S = Sesion(b, BASE, 'Fran'); bt, lid = ff_boton(S)
    S.plan['cambiarFase'] = ['ret']
    bt.click(); S.pasa(22000); S.soltar(); S.pasa(1500)
    ok(S.api._find(lid)['fase'] == 'A' and S.n('cambiarFase') == 1, 'G7: un solo pedido de guardado', S.n('cambiarFase'))
    ok(S.n('getLead') == 1, 'G7: una mirada a la ficha (a los 12 s), que todavía no lo veía guardado', S.n('getLead'))
    ok(DUDA not in S.toast() and not [x for x in S.abort if x[0] == 'cambiarFase'], 'G7: sin aviso y sin cancelar el guardado', (S.toast(), S.abort))
    S.pasa(40000)
    ok(S.n('cambiarFase') == 1 and len([h for h in S.api.hist if h[0] == lid]) == 1, 'G7: después tampoco se repite', S.n('cambiarFase'))
    sin_errores(S, 'G7'); S.cerrar()

# =============================================================== T: cerrar turno · N: cargar y agendar a alguien nuevo
def abrir_reporte(S):
    p = S.p; p.click('#nav button[data-view="reporte"]'); S.pasa(2500)
    return p.locator('[data-turconf]').count()

@caso('T')
def T0(b):
    """El reporte del turno no llega (lo que le pasó a Pri a las 15:06): a los 12 s la app lo pide de nuevo sola y aparecen los botones."""
    S = Sesion(b, BASE, 'Fran'); S.plan['reporteTurno'] = ['B']
    S.p.click('#nav button[data-view="reporte"]'); S.pasa(11000)
    ok('Armando el reporte' in S.p.inner_text('#main') and S.n('reporteTurno') == 1, 'T0: a los 11 s sigue "Armando el reporte del turno…" con un pedido', S.n('reporteTurno'))
    S.pasa(2500)
    ok(S.n('reporteTurno') == 2 and S.p.locator('[data-turconf]').count() == 1, 'T0: a los 12 s salió el segundo pedido y aparece "Copiar el reporte y cerrar mi turno"', S.n('reporteTurno'))
    S.foto(OUT, 'T0_reporte'); sin_errores(S, 'T0'); S.cerrar()

@caso('T')
def T0b(b):
    """El reporte no llega en seis pedidos seguidos: la app no se queda armando para siempre; sigue pidiendo sola y, cuando Google contesta, lo muestra."""
    S = Sesion(b, BASE, 'Fran'); S.plan['reporteTurno'] = ['B'] * 6
    S.p.click('#nav button[data-view="reporte"]'); S.pasa(71000)
    ok(S.n('reporteTurno') == 6 and S.p.locator('[data-turconf]').count() == 0, 'T0b: a los 71 s van seis pedidos sin respuesta', S.n('reporteTurno'))
    S.pasa(3500)
    ok(S.n('reporteTurno') == 7 and S.p.locator('[data-turconf]').count() == 1, 'T0b: la app pidió de nuevo sola y el reporte apareció', S.n('reporteTurno'))
    ok(S.cancelados('reporteTurno') == 6, 'T0b: los seis colgados se cancelaron', len(S.abort))
    sin_errores(S, 'T0b'); S.cerrar()

@caso('T')
def T1(b):
    """Cerrar turno, el motor lo anotó y la respuesta no llegó: a los 12 s la app ve el cierre en la lista de turnos y lo da por cerrado. Un solo cierre."""
    S = Sesion(b, BASE, 'Fran'); n = abrir_reporte(S)
    ok(n == 1, 'T1: el reporte se armó')
    S.p.click('[data-turconf]'); S.pasa(400)
    S.plan['cerrarTurno'] = ['A']; r0 = S.n('reporteTurno')
    S.p.click('[data-turcerrar]'); S.pasa(11000)
    ok(S.n('cerrarTurno') == 1 and S.n('reporteTurno') == r0, 'T1: a los 11 s un pedido, sin mirar todavía', (S.n('cerrarTurno'), S.n('reporteTurno') - r0))
    S.pasa(3000)
    t = S.toast()
    ok('Turno cerrado' in t, 'T1: "✓ Turno cerrado y reporte copiado" a los 12-14 s', t)
    ok('Cerraste tu turno' in S.p.inner_text('#main'), 'T1: la pantalla muestra "Cerraste tu turno a las…"')
    S.pasa(45000)
    mios = [c for c in S.api.cierres if c['quien'] == 'Fran']
    ok(S.n('cerrarTurno') == 1 and len(mios) == 1 and S.cancelados('cerrarTurno') == 1, 'T1: un solo cierre anotado; el pedido colgado se canceló', (S.n('cerrarTurno'), len(mios), S.abort))
    sin_errores(S, 'T1'); S.cerrar()

@caso('T')
def T2(b):
    """Cerrar turno y el pedido no llegó a ejecutarse: a los 40 s avisa (9 s a la vista), no lo repite sola y la pantalla deja cerrarlo de nuevo."""
    S = Sesion(b, BASE, 'Fran'); abrir_reporte(S)
    S.p.click('[data-turconf]'); S.pasa(400)
    S.plan['cerrarTurno'] = ['B']
    S.p.click('[data-turcerrar]'); S.pasa(41500)
    t = S.toast(); S.foto(OUT, 'T2_duda')
    ok(DUDA in t and 'reporte igual quedó copiado' in t, 'T2: aviso de que no llegó la confirmación y que el reporte quedó copiado', t)
    S.pasa(5000)
    ok(DUDA in S.toast(), 'T2: el aviso sigue a la vista 5 s después', S.toast())
    ok(S.n('cerrarTurno') == 1 and not [c for c in S.api.cierres if c['quien'] == 'Fran'], 'T2: no se repitió sola y no hay cierre anotado', S.n('cerrarTurno'))
    S.pasa(5000)
    ok(S.p.locator('[data-turconf]').count() == 1, 'T2: vuelve a estar el botón para cerrar el turno')
    S.p.click('[data-turconf]'); S.pasa(400); S.p.click('[data-turcerrar]'); S.pasa(1500)
    mios = [c for c in S.api.cierres if c['quien'] == 'Fran']
    ok(len(mios) == 1 and S.n('cerrarTurno') == 2, 'T2: al tocar de nuevo queda cerrado una sola vez', (len(mios), S.n('cerrarTurno')))
    ok('Turno cerrado' in S.toast(), 'T2: avisa "✓ Turno cerrado y reporte copiado"', S.toast() or '(sin aviso)')
    sin_errores(S, 'T2'); S.cerrar()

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

@caso('N')
def N1(b):
    """Cargar y agendar a alguien nuevo, el motor lo cargó y la respuesta no llegó ("se queda en Agendando…"): a los 12 s la app lo busca por el
    teléfono, lo encuentra agendado y sigue. Una sola fila."""
    S = Sesion(b, BASE, 'Fran'); tel = abrir_nuevo(S)
    S.plan['agendarNuevo'] = ['A']; q0 = S.n('leadsDeFase')
    S.p.click('#sheet.on [data-saveag]'); S.pasa(11000)
    ok(S.n('agendarNuevo') == 1 and S.n('leadsDeFase') == q0 and len(con_tel(S, tel)) == 1, 'N1: a los 11 s un pedido (el motor ya lo cargó), sin buscar todavía', (S.n('agendarNuevo'), S.n('leadsDeFase') - q0))
    S.pasa(3000)
    t = S.toast()
    ok('Agendada: Persona Nueva Prueba' in t, 'N1: "📅 Agendada: …" a los 12-14 s', t)
    S.pasa(45000)
    ok(S.n('agendarNuevo') == 1 and len(con_tel(S, tel)) == 1 and S.cancelados('agendarNuevo') == 1, 'N1: una sola fila cargada; el pedido colgado se canceló', (S.n('agendarNuevo'), len(con_tel(S, tel)), S.abort))
    ok(DUDA not in S.toast(), 'N1: sin aviso de error', S.toast())
    sin_errores(S, 'N1'); S.cerrar()

@caso('N')
def N2(b):
    """Lo mismo, pero el pedido no llegó a ejecutarse: a los 40 s avisa que no llegó la confirmación y no lo manda sola. Al repetirlo queda una sola fila."""
    S = Sesion(b, BASE, 'Fran'); tel = abrir_nuevo(S)
    S.plan['agendarNuevo'] = ['B']
    S.p.click('#sheet.on [data-saveag]'); S.pasa(41500)
    ok(DUDA in S.toast(), 'N2: aviso "No llegó la confirmación…"', S.toast())
    ok(S.n('agendarNuevo') == 1 and len(con_tel(S, tel)) == 0, 'N2: no se mandó sola de nuevo y no hay fila', (S.n('agendarNuevo'), len(con_tel(S, tel))))
    S.pasa(4000)
    bt = S.p.locator('#sheet.on [data-saveag]')
    ok(bt.count() == 1, 'N2: la ventana sigue con lo elegido para repetirlo')
    if bt.count(): bt.click(); S.pasa(3000)
    ok(len(con_tel(S, tel)) == 1 and 'Agendada' in S.toast(), 'N2: al repetirlo queda cargado y agendado una sola vez', (len(con_tel(S, tel)), S.toast()))
    sin_errores(S, 'N2'); S.cerrar()

@caso('N')
def N3(b):
    """Quedó cargado (modo A), no se pudo verificar y la persona toca Agendar de nuevo: el motor avisa "Ese teléfono ya existe" (no se duplica)."""
    S = Sesion(b, BASE, 'Fran'); tel = abrir_nuevo(S)
    S.plan['agendarNuevo'] = ['A']; S.plan['leadsDeFase'] = [('err', 'Error de prueba')] * 6
    S.p.click('#sheet.on [data-saveag]'); S.pasa(41500)
    ok(DUDA in S.toast(), 'N3: aviso de que no llegó la confirmación', S.toast())
    S.pasa(4000)
    bt = S.p.locator('#sheet.on [data-saveag]')
    if bt.count(): bt.click(); S.pasa(3000)
    h = S.hoja()
    ok(len(con_tel(S, tel)) == 1, 'N3: sigue habiendo una sola fila', len(con_tel(S, tel)))
    ok('ya existe' in h or not bt.count(), 'N3: la app muestra que ese teléfono ya existe', h[:120])
    sin_errores(S, 'N3'); S.cerrar()

with sync_playwright() as pw:
    br = pw.chromium.launch()
    for g, f in CASOS:
        if g not in GRUPOS and f.__name__ not in GRUPOS: continue
        print('\n— %s: %s' % (f.__name__, (f.__doc__ or '').strip().split('\n')[0]), flush=True)
        try: f(br)
        except Exception as e:
            ok(False, '%s: la prueba se cortó' % f.__name__, repr(e)[:300])
    br.close()
srv.shutdown()
bien = sum(1 for c, _ in RES if c); mal = [t for c, t in RES if not c]
print('\n==== %d comprobaciones: %d bien, %d con falla' % (len(RES), bien, len(mal)))
for t in mal: print('   FALLA ' + t)
