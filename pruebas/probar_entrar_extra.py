# -*- coding: utf-8 -*-
"""DATOS FALSOS. Ingreso (rama 06/12): compu tecleando, Cambiar, Salir, «No soy …», ⌫ del teclado de la pantalla.
Uso: python3 pruebas/probar_entrar_extra.py <carpeta con index.html> pruebas"""
import sys, os, json, threading, functools, http.server, socketserver, re
sys.path.insert(0, sys.argv[2])
from playwright.sync_api import sync_playwright
from datos_falsos import FakeApi
SRC=sys.argv[1]
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=socketserver.TCPServer(('127.0.0.1',0),functools.partial(Q,directory=SRC)); PORT=srv.server_address[1]
threading.Thread(target=srv.serve_forever,daemon=True).start()
G=re.compile(r'script\.google|googleusercontent|docs\.google|graph\.facebook|uchat')
res=[]
def ctx_(b, mobile):
    api=FakeApi(); errs=[]
    c=b.new_context(viewport={'width':1280,'height':800} if not mobile else {'width':390,'height':844}, is_mobile=mobile, has_touch=mobile, service_workers='block', timezone_id='America/Argentina/Buenos_Aires')
    p=c.new_page(); p.clock.install(time='2026-11-05T11:20:00-03:00')
    def route(r):
        u=r.request.url
        if G.search(u):
            body=json.loads(r.request.post_data or '{}'); ok,d=api.handle(body.get('fn'),body.get('arg'))
            r.fulfill(status=200,content_type='application/json',body=json.dumps({'ok':True,'data':d} if ok else {'ok':False,'error':d}))
        elif u.startswith('http://127.0.0.1:%d/'%PORT): r.continue_()
        else: r.abort()
    p.route('**/*',route); p.on('pageerror',lambda e: errs.append(str(e)))
    return c,p,errs
with sync_playwright() as pw:
    b=pw.chromium.launch()
    # 1) compu: tocar nombre, escribir con el teclado
    c,p,errs=ctx_(b,False); p.goto('http://127.0.0.1:%d/index.html'%PORT); p.wait_for_timeout(800)
    p.click('button[data-yo="Karim"]'); p.wait_for_timeout(300)
    foc=p.evaluate("()=>document.activeElement&&document.activeElement.id"); p.keyboard.type('1234'); p.wait_for_timeout(1500)
    res.append(('compu: foco en el PIN y entra tecleando', foc=='pin' and not p.query_selector('#sheet.on #pin')))
    # 2) Salir -> lista sin nombre elegido
    p.click('[data-yocambiar]') if p.query_selector('[data-yocambiar]') else None; p.wait_for_timeout(400)
    res.append(('Cambiar (admin) abre la lista con los nombres', bool(p.query_selector('#sheet.on button[data-yo="Mica"]'))))
    p.click('#sheet [data-salir]'); p.wait_for_timeout(800)
    res.append(('después de Salir: lista, sin elegir a nadie', bool(p.query_selector('#sheet.on button[data-yo="Mica"]')) and not p.query_selector('#sheet.on #pin')))
    res.append(('errores JS compu', not errs)); c.close()
    # 3) celular: elegir otro nombre no vuelve a elegir solo al llegar equipoLogin; borrar con ⌫
    c,p,errs=ctx_(b,True)
    p.add_init_script("try{localStorage.setItem('yo','Fran')}catch(e){}")
    p.goto('http://127.0.0.1:%d/index.html'%PORT); p.wait_for_timeout(1200)
    res.append(('celular nuevo con yo guardado y sin lista: termina en Hola, Fran', 'Hola, Fran' in p.inner_text('#sheet')))
    p.click('#sheet [data-pinback]'); p.wait_for_timeout(400)
    res.append(('No soy Fran: lista', bool(p.query_selector('#sheet.on button[data-yo="Mica"]'))))
    p.click('button[data-yo="Mica"]'); p.wait_for_timeout(300)
    for k in ['1','2','del','2','3']: p.click('#sheet [data-pinkey="%s"]'%k); p.wait_for_timeout(50)
    res.append(('⌫ borra', p.input_value('#pin')=='123'))
    p.click('#sheet [data-pinkey="4"]'); p.wait_for_timeout(1500)
    res.append(('Mica entra con el teclado de la pantalla', not p.query_selector('#sheet.on #pin') and p.evaluate("()=>localStorage.getItem('yo')")=='Mica'))
    res.append(('errores JS celular', not errs)); c.close()
    b.close()
for n,o in res: print('OK ' if o else 'FALLA', n)
