import sys, os
sys.argv=[sys.argv[0], sys.argv[1], '/tmp/panel_tras']
sys.path.insert(0,'pruebas')
import explora_base as B
from playwright.sync_api import sync_playwright
N={'p':0,'saldo':1100000}
class Api(B.FakeApi):
    def handle(self, fn, arg):
        if fn=='getFin2Panel':
            N['p']+=1
            z=[{'idx':2026*12+i,'cobrado':9e6,'gastado':5e6,'clientes':0,'acuerdos':0,'honorarios':0} for i in range(-1,11)]
            return True, {'rama':'TRANSITO','hoyIdx':2026*12+11,'anio':2026,'meses':z,'ytd':{'cobrado':1e8,'gastado':5e7,'acuerdos':0,'honorarios':0,'clientes':0},'proyeccion':[{'idx':2026*12+11+i,'m':0} for i in range(6)],'despues':0,'atrasado':0,'debido':0,'atrasados':[],'nAtrasados':0,'sinPlan':[],'sinFacturar':[],'nSinFacturar':0,'gastosCat':[],'entro':[],'paga':[],'ticket':0,'promCobro3':0,'tieneAcuerdos':False,'tieneClientes':False,'tieneFacturas':False,'facturaArt':False,'ramas':['ART','LABORAL','TRANSITO'],'generado':'15:00',
              'caja':{'rama':'TRANSITO','hoja':'x','tipo':'socios','personas':[{'n':'Karim','nTxt':'Karim','pct':'25%','saldo':N['saldo'],'deberia':1,'difSocio':0,'estado':'','cobros':0,'gastos':0,'noReparte':False},{'n':'Juan','nTxt':'Juan','pct':'50%','saldo':5,'deberia':1,'difSocio':0,'estado':'','cobros':0,'gastos':0,'noReparte':False}],'efectivo':0,'creditos':[],'movimientos':[],'totalMano':N['saldo']+5,'enFacturan':0,'totalCaja':N['saldo']+5}}
        if fn=='getFin2':
            return True, {'rama':'TRANSITO','modo':'full','resumen':{'cobrado':0,'gastado':0,'retirado':0},'cobros':[],'gastos':[],'retiros':[],'secciones':['cobros','gastos','retiros'],'forms':{'retiro':[{'k':'monto','label':'Monto','tipo':'monto','req':True}],'gasto':[{'k':'monto','label':'Monto','tipo':'monto','req':True}]}}
        if fn=='saveFin2':
            N['saldo']=600000; N['save']=N.get('save',0)+1; return True, {'ok':True,'fila':12}
        return super().handle(fn, arg)
B.FakeApi=Api
os.makedirs('/tmp/panel_tras',exist_ok=True)
with sync_playwright() as pw:
    br=pw.chromium.launch()
    page,ctx,shot,api=B.explora(br,'Karim',{'vp':{'width':390,'height':844},'dsf':2},'pt','/tmp/panel_tras')
    page.click('[data-view="reportes"]'); page.wait_for_timeout(600)
    page.click('[data-repmodo="finanzas"]'); page.wait_for_timeout(600)
    inp=page.query_selector('#main input')
    if inp:
        inp.fill('123456'); page.wait_for_timeout(1200)
        b=page.query_selector('#main button:has-text("Entrar")')
        if b: b.click(); page.wait_for_timeout(1200)
    page.click('[data-f2per="panel"]'); page.wait_for_timeout(900)
    page.click('[data-f2prama="TRANSITO"]'); page.wait_for_timeout(1200)
    t=page.inner_text('#main').replace(' ',' ')
    print('antes: 1.100.005 en panel:', '1.100.005' in t, '· pedidos de panel', N['p'], '· f2Tras global:', page.evaluate("typeof f2Tras"))
    page.click('[data-f2per="mes"]'); page.wait_for_timeout(900)
    n0=N['p']
    if page.locator('[data-f2rama="TRANSITO"]').count(): page.click('[data-f2rama="TRANSITO"]'); page.wait_for_timeout(900)
    print('botones nuevo:', page.evaluate("[...document.querySelectorAll('[data-f2nuevo]')].map(b=>b.getAttribute('data-f2nuevo'))"))
    page.click('[data-f2nuevo="retiro"]'); page.wait_for_timeout(600)
    page.fill('#sheet [data-f2k="monto"]','500000'); page.wait_for_timeout(200)
    page.keyboard.press('Tab'); print('hoja:', page.inner_text('#sheet')[:200].replace('\n',' | '))
    page.click('#sheet [data-f2save]'); page.wait_for_timeout(2500)
    print('toast:', page.evaluate("(document.querySelector('.toast,#toast')||{}).innerText"))
    print('guardados', N.get('save'), '· pedidos nuevos de panel tras guardar', N['p']-n0)
    page.click('[data-f2per="panel"]'); page.wait_for_timeout(1500)
    t=page.inner_text('#main').replace(' ',' ')
    print('después: 600.005 en panel:', '600.005' in t, '· viejo:', '1.100.005' in t)
