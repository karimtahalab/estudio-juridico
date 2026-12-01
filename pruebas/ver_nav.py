# -*- coding: utf-8 -*-
"""Recorte de la barra de abajo. Uso: python3 ver_nav.py <dir> <out> <quien> <ancho>"""
import sys, os
quien, ancho = sys.argv[3], int(sys.argv[4])
import probar_guia_lib as L
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    br = pw.chromium.launch()
    page, ctx, shot, api = L.B.explora(br, quien, {'vp': {'width': ancho, 'height': 700}, 'dsf': 3}, 'n', L.OUT)
    L.ir(page, 'facturacion')
    m = page.evaluate("""() => [...document.querySelectorAll('#nav button')].filter(b => !b.hidden).sort((a,b)=>(+a.style.order)-(+b.style.order)).map(b => { const r=document.createRange(); const t=[...b.childNodes].filter(n=>n.nodeType===3).pop(); r.selectNodeContents(t); const tr=r.getBoundingClientRect(), br=b.getBoundingClientRect(); return t.textContent.trim()+': texto '+tr.width.toFixed(1)+' en '+br.width.toFixed(1)+' · alto '+tr.height.toFixed(0); })""")
    print('\n'.join(m))
    page.screenshot(path=os.path.join(L.OUT, 'nav_%s_%d.png' % (quien, ancho)), clip={'x': 0, 'y': 700 - 90, 'width': ancho, 'height': 90})
    ctx.close(); br.close()
