# -*- coding: utf-8 -*-
"""Capturas rápidas de la guía. Uso: python3 ver_guia.py <dir con index.html> <dir salida> [quien] [tam] [importe] [esquema]"""
import sys, os
quien = sys.argv[3] if len(sys.argv) > 3 else 'Sol'
tam = sys.argv[4] if len(sys.argv) > 4 else 'cel390'
importe = sys.argv[5] if len(sys.argv) > 5 else ''
esquema = sys.argv[6] if len(sys.argv) > 6 else 'light'
import probar_guia_lib as L
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    br = pw.chromium.launch()
    page, ctx, shot, api = L.B.explora(br, quien, L.TAM[tam], 'g', L.OUT)
    page.emulate_media(color_scheme=esquema)
    print('nav', L.nav(page))
    L.ir(page, 'facturacion')
    if importe: L.escribir(page, importe)
    print(L.texto(page)[:1500])
    L.foto(page, 'guia_%s_%s_%s_%s' % (quien, tam, importe or 'sin', esquema))
    print('desborde', L.desborde(page), 'errores', L.B.REPORT['errores'])
    ctx.close(); br.close()
