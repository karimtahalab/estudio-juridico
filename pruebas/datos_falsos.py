import os
# -*- coding: utf-8 -*-
"""DATOS DE PRUEBA — TODO ES INVENTADO.
Nombres, teléfonos y casos son ficticios. Nada de acá sale de las planillas reales.
El "servidor falso" (FakeApi) responde cada fn del motor con la forma que espera index.html
y guarda los cambios en memoria para que la pantalla los refleje.
"""
import copy, re, datetime as dt

ES_PRUEBA = True  # marca: datos de prueba

HOY = dt.date(2026, 11, 5)  # jueves (el script fija el reloj del navegador a este día)
def D(n):
    d = HOY + dt.timedelta(days=n)
    return d.isoformat()

EQUIPO = [
    {"nombre": "Mica", "rol": "abogada", "tiene": True},
    {"nombre": "Cele", "rol": "abogada", "tiene": True},
    {"nombre": "Sol", "rol": "abogada", "tiene": True},
    {"nombre": "Estefanía", "rol": "abogada", "tiene": True},
    {"nombre": "Juan", "rol": "abogada", "tiene": True},
    {"nombre": "Fran", "rol": "intaker", "tiene": True},
    {"nombre": "Pri", "rol": "intaker", "tiene": False},
    {"nombre": "Karim", "rol": "admin", "tiene": True},
    {"nombre": "Julián", "rol": "admin", "tiene": True},
    {"nombre": "Agus", "rol": "intaker", "tiene": True},  # desde el 19/11 (motor real)
    {"nombre": "Fede", "rol": "produccion", "tiene": True},  # filmación y edición
]
RAMAS_POR_PERSONA = {"Mica": ["ART", "LABORAL"], "Cele": ["ART", "LABORAL"], "Sol": ["ART", "LABORAL"], "Estefanía": ["LABORAL"], "Juan": ["TRANSITO"]}
ABOGADAS = ["Mica", "Cele", "Sol", "Estefanía", "Juan"]  # como CONFIG.ABOGADAS del motor

PERMISOS = {
    # Como CONFIG.EQUIPO del motor real v77 (revisado el 13/11): las abogadas no tienen leads (no ven Agendar)
    "Mica": {"agenda": ["ART", "LABORAL"], "agendar": False, "leads": [], "fin": ["ART", "LABORAL"], "creativos": ["ART", "LABORAL"]},
    "Cele": {"agenda": ["ART", "LABORAL"], "agendar": False, "leads": [], "fin": ["ART"], "creativos": ["ART"]},
    "Sol": {"agenda": ["ART", "LABORAL"], "agendar": True, "leads": ["ART", "LABORAL", "TRANSITO"], "fin": [], "comentar": True, "seguimiento": True},
    "Estefanía": {"agenda": ["LABORAL"], "agendaPropia": True, "agendar": False, "leads": [], "fin": []},
    "Juan": {"agenda": ["TRANSITO"], "agendaPropia": True, "agendar": False, "leads": [], "fin": ["TRANSITO"], "creativos": ["TRANSITO"]},
    "Fran": {"agenda": ["ART", "LABORAL", "TRANSITO"], "agendar": True, "leads": ["ART", "LABORAL", "TRANSITO"], "seguimiento": True},
    "Pri": {"agenda": ["ART", "LABORAL", "TRANSITO"], "agendar": True, "leads": ["ART", "LABORAL", "TRANSITO"], "seguimiento": True},
    "Karim": {"agenda": ["ART", "LABORAL", "TRANSITO"], "agendar": True, "leads": ["ART", "LABORAL", "TRANSITO"], "seguimiento": True},
    "Julián": {"agenda": ["ART", "LABORAL", "TRANSITO"], "agendar": True, "leads": ["ART", "LABORAL", "TRANSITO"], "seguimiento": True},
    "Agus": {"agenda": ["ART", "LABORAL", "TRANSITO"], "agendar": True, "leads": ["ART", "LABORAL", "TRANSITO"], "seguimiento": True},
    "Fede": {"agenda": [], "agendar": False, "leads": [], "fin": [], "creativos": ["ART", "LABORAL", "TRANSITO"]},
}

RES_LARGO = ("[PRUEBA] Trabajador de depósito, 34 años. Se lesionó la espalda levantando cajas el 12/09. "
             "La ART le dio el alta a las 3 semanas pero sigue con dolor y no puede hacer fuerza. "
             "Tiene estudios (resonancia) y certificado del traumatólogo particular. "
             "Lo quieren reincorporar en el mismo puesto. Pregunta si puede reclamar incapacidad y qué pasa si lo despiden. "
             "Cobra en blanco, 6 años de antigüedad.")

def _lead(i, nombre, tel, rama, fecha, hora, abogada, fase="A", confPrev="", confDia="", resumen="", **kw):
    l = {"id": "P%03d" % i, "row": 100 + i, "nombre": nombre, "tel": tel, "email": "", "rama": rama,
         "fecha": fecha, "hora": hora, "abogada": abogada, "fase": fase, "confPrev": confPrev, "confDia": confDia,
         "resumen": resumen, "ingreso": D(-3), "intaker": "Fran", "comentarios": [], "info": [], "internas": [],
         "motivo": "", "detalle": ""}
    l.update(kw)
    return l

def sin_contactar():
    """Leads nuevos sin nombre de intaker en la primera columna (ficticios)."""
    xs = [
        _lead(71, "Brenda Nueva Ficticia", "2615550171", "LABORAL", "", "", "", fase="", ingreso=D(0)),
        _lead(72, "Gustavo Sin Contactar Demo", "2615550172", "ART", "", "", "", fase="", ingreso=D(-1)),
        _lead(73, "Lorena Prueba Tránsito", "2615550173", "TRANSITO", "", "", "", fase="", ingreso=D(-2)),
        _lead(74, "Hernán Lead Inventado", "2615550174", "LABORAL", "", "", "", fase="", ingreso=D(0)),
        _lead(75, "Valeria ART Demo", "2615550175", "ART", "", "", "", fase="", ingreso=D(0)),
        _lead(76, "Carlos Viejo C Test", "2615550176", "LABORAL", "", "", "", fase="C", ingreso=D(-4)),
        _lead(77, "Adriana Tel Corto Prueba", "26155501", "ART", "", "", "", fase="", ingreso=D(0)),  # teléfono con 8 números (como el de "Adrian" del 14/11)
    ]
    for l in xs: l["intaker"] = ""; l["levanto"] = ""
    return xs


def leads_agendados():
    return [
        _lead(1, "Rubén Prueba Gómez", "2615550101", "ART", D(0), "09:00", "Mica", fase="Agendado", confPrev="Confirmó", confDia="Confirmó", resumen=RES_LARGO,
              info=[{"label": "¿Qué pasó?", "text": "Me lastimé en el trabajo (dato de prueba)"}, {"label": "¿Tenés ART?", "text": "Sí"}],
              comentarios=[{"label": "Sol · 03/11", "text": "Pedir los estudios antes de la consulta (prueba)."}]),
        _lead(2, "Carla Ficticia Díaz", "2615550102", "LABORAL", D(0), "10:00", "Estefanía", fase="Agendado", confPrev="Confirmó", confDia="No respondió", resumen="[PRUEBA] Despido sin causa, le deben 2 meses."),
        _lead(3, "Marcos Inventado Ruiz", "2615550103", "ART", D(0), "11:30", "Cele", fase="Agendado", confPrev="No respondió", resumen=""),
        _lead(4, "Lucía Demo Ortiz", "2615550104", "LABORAL", D(0), "12:00", "Mica", fase="Agendado", confPrev="Confirmó", confDia="Confirmó", resumen="[PRUEBA] Trabaja en negro hace 2 años en un comercio."),
        _lead(5, "Hernán Test Molina", "2615550105", "TRANSITO", D(0), "10:30", "Juan", fase="Agendado", confPrev="Confirmó", confDia="Confirmó", resumen="[PRUEBA] Choque en moto, el otro auto cruzó en rojo. Tiene denuncia y fotos."),
        _lead(6, "Paula Ejemplo Sosa", "2615550106", "TRANSITO", D(0), "16:00", "Juan", fase="Agendado", confPrev="Confirmó", resumen="[PRUEBA] Peatón atropellada, lesión en rodilla."),
        _lead(7, "Diego Simulado Paz", "2615550107", "ART", D(0), "15:00", "Mica", fase="Agendado", confPrev="Confirmó", resumen="[PRUEBA] Accidente in itinere."),
        _lead(8, "Sofía Prueba Luna", "2615550108", "LABORAL", D(0), "17:30", "Estefanía", fase="Agendado", confPrev="", resumen="[PRUEBA] Acoso laboral."),
        _lead(9, "Jorge Falso Vega", "2615550109", "ART", D(1), "09:30", "Cele", fase="Agendado", confPrev="", resumen="[PRUEBA] Enfermedad profesional: hernia de disco."),
        _lead(10, "Ana Inventada Ríos", "2615550110", "LABORAL", D(1), "11:00", "Mica", fase="Reagenda", confPrev="Confirmó", resumen="[PRUEBA] Reagendó: no consiguió quien cuide a los chicos."),
        _lead(11, "Tomás Demo Castro", "2615550111", "TRANSITO", D(1), "10:00", "Juan", fase="Agendado", confPrev="No respondió", resumen=""),
        _lead(12, "Valeria Test Núñez", "2615550112", "LABORAL", D(1), "12:30", "Estefanía", fase="Agendado", resumen="[PRUEBA] Le cambiaron el horario sin aviso."),
        _lead(13, "Ezequiel Prueba Ibarra", "2615550113", "ART", D(4), "10:00", "Mica", fase="Agendado", resumen="[PRUEBA] Corte en la mano con amoladora."),
        _lead(14, "Romina Ficticia Peña", "2615550114", "ART", D(-1), "16:00", "Cele", fase="Caso en proceso", confPrev="Confirmó", confDia="Confirmó", resumen="[PRUEBA] Firmó ayer."),
    ]

def por_agendar():
    return [
        _lead(50, "Gabriel Sin Día Prueba", "2615550150", "ART", "", "", "Mica", fase="Reagenda", sinDia=True, resumen="[PRUEBA] Pidió reagendar sin día."),
        _lead(51, "Mariela Nueva Demo", "2615550151", "LABORAL", "", "", "", fase="", ingreso=D(0), resumen=""),
        _lead(52, "Oscar Lead Test", "2615550152", "ART", "", "", "", fase="A", ingreso=D(-1)),
        _lead(53, "Patricia Llamar Prueba", "2615550153", "TRANSITO", "", "", "", fase="Llamada pendiente", ingreso=D(-2)),
        _lead(54, "Nicolás Fase B Demo", "2615550154", "LABORAL", "", "", "", fase="B", ingreso=D(-6)),
        _lead(55, "Silvina Tránsito Test", "2615550155", "TRANSITO", "", "", "", fase="A", ingreso=D(0)),
        _lead(56, "Ramiro ART Ficticio", "2615550156", "ART", "", "", "", fase="", ingreso=D(-10)),
    ]

OTRAS = {
    "Seguimiento": [_lead(70, "Elena Seguimiento Prueba", "2615550170", "LABORAL", D(-7), "10:00", "Mica", fase="Seguimiento")],
    "C": [_lead(71, "Fabián No Caso Demo", "2615550171", "ART", D(-9), "11:00", "Cele", fase="C")],
    "BC": [], "Repetido": [], "Numero incorrecto": [], "No show": [_lead(72, "Irene No Vino Test", "2615550172", "TRANSITO", D(-2), "12:00", "Juan", fase="No show")],
    "Caso en proceso": [],
}

# WhatsApp oficial FALSO: catálogo y textos inventados para el banco (no se manda nada)
# Copiado del CATALOGO de Wsp.gs del motor real (20/11): solo la forma; los textos son inventados
WSP_CATALOGO = [
    {'tpl': 'inicio_laboral', 'label': 'Primer mensaje', 'grupo': 'Primer contacto', 'ramas': ['LABORAL'], 'vars': ['nombre', 'firma']},
    {'tpl': 'consulta_tiempo_trabajado', 'label': 'Primer mensaje (ya dijo el rubro): cuánto tiempo trabajó', 'grupo': 'Primer contacto', 'alterno': True, 'ramas': ['LABORAL'], 'vars': ['nombre', 'firma']},
    {'tpl': 'inicio_accidente_art', 'label': 'Primer mensaje (accidente)', 'grupo': 'Primer contacto', 'ramas': ['ART'], 'vars': ['nombre', 'firma']},
    {'tpl': 'inicio_enfermedad_art', 'label': 'Primer mensaje (enfermedad profesional)', 'grupo': 'Primer contacto', 'ramas': ['ART'], 'vars': ['nombre', 'firma']},
    {'tpl': 'confirmacion_consulta', 'alt': 'confirmacion_consulta_v2', 'label': 'Confirmar el turno', 'grupo': 'Consulta', 'vars': ['nombre', 'diaYFecha', 'hora'], 'req': 'turno'},
    {'tpl': 'recordatorio_consulta_manana', 'label': 'Recordatorio: la consulta es mañana', 'grupo': 'Consulta', 'vars': ['nombre', 'firma', 'ddmm', 'hora'], 'req': 'manana'},
    {'tpl': 'recordatorio_consulta_hoy', 'label': 'Recordatorio: la consulta es hoy', 'grupo': 'Consulta', 'vars': ['nombre', 'firma', 'hora'], 'req': 'hoy'},
    {'tpl': 'seguimiento_sin_respuesta_1', 'label': 'Sin respuesta · 1er aviso', 'grupo': 'Seguimiento', 'vars': ['nombre', 'firma'], 'serie': 1},
    {'tpl': 'seguimiento_sin_respuesta_2', 'alt': 'seguimiento_sin_respuesta_2_v2', 'label': 'Sin respuesta · 2do aviso (a los 2 días)', 'grupo': 'Seguimiento', 'vars': ['nombre', 'firma'], 'serie': 2},
    {'tpl': 'seguimiento_sin_respuesta_3', 'label': 'Sin respuesta · último aviso', 'grupo': 'Seguimiento', 'vars': ['nombre', 'firma'], 'serie': 3},
    {'tpl': 'retomar_consulta', 'label': 'Retomar la consulta', 'grupo': 'Seguimiento', 'vars': ['nombre', 'firma']},
    {'tpl': 'inicio_jurisdiccion', 'label': 'Preguntar si vive y trabaja en Mendoza', 'grupo': 'Seguimiento', 'vars': ['nombre', 'firma']},
    {'tpl': 'seguimiento_estudios_medicos', 'alt': 'seguimiento_estudios_medicos_v2', 'label': 'Estudios médicos', 'grupo': 'Documentación', 'ramas': ['ART'], 'vars': ['nombre', 'firma']},
    {'tpl': 'seguimiento_historia_clinica', 'alt': 'seguimiento_historia_clinica_v2', 'label': 'Historia clínica / estudios a la ART', 'grupo': 'Documentación', 'ramas': ['ART'], 'vars': ['nombre', 'firma']},
    {'tpl': 'recordatorio_semanal_estudios', 'alt': 'recordatorio_semanal_estudios_v2', 'label': 'Recordatorio semanal de estudios', 'grupo': 'Documentación', 'ramas': ['ART'], 'vars': ['nombre', 'firma']},
    {'tpl': 'seguimiento_recuperacion_art', 'label': 'Cómo va la recuperación', 'grupo': 'Documentación', 'ramas': ['ART'], 'vars': ['nombre', 'firma']},
    {'tpl': 'seguimiento_post_consulta', 'label': 'Vino a consulta y no firmó', 'grupo': 'Después de la consulta', 'vars': ['nombre', 'firma', 'diaYFecha', 'abogada'], 'req': 'paso'},
    {'tpl': 'decision_post_consulta', 'label': 'Preguntar si ya decidió', 'grupo': 'Después de la consulta', 'vars': ['nombre', 'abogada'], 'req': 'paso'},
    {'tpl': 'no_vino_a_consulta', 'label': 'No vino a la consulta', 'grupo': 'Después de la consulta', 'vars': ['nombre', 'firma', 'diaYFecha'], 'req': 'paso'},
    {'tpl': 'reagendar_consulta', 'label': 'Ofrecer reagendar', 'grupo': 'Después de la consulta', 'vars': ['nombre', 'firma']},
    {'tpl': 'reactivacion_formulario', 'label': 'Reactivar: completó el formulario hace meses', 'grupo': 'Reactivación', 'vars': ['nombre', 'firma']},
    {'tpl': 'reactivacion_post_consulta', 'label': 'Reactivar: vino a consulta hace tiempo', 'grupo': 'Reactivación', 'vars': ['nombre', 'firma'], 'req': 'paso'},
    {'tpl': 'rechazo_prescripcion_art', 'label': 'Rechazo: pasaron más de 2 años', 'grupo': 'Rechazo', 'ramas': ['ART'], 'vars': ['nombre', 'firma']},
    {'tpl': 'rechazo_sin_art', 'label': 'Rechazo: no tiene ART', 'grupo': 'Rechazo', 'ramas': ['ART'], 'vars': ['nombre', 'firma']},
    {'tpl': 'rechazo_empleo_publico', 'label': 'Rechazo: empleo público', 'grupo': 'Rechazo', 'ramas': ['LABORAL'], 'vars': ['nombre', 'firma']},
    {'tpl': 'rechazo_rubro_laboral', 'label': 'Rechazo: rubro que no tomamos', 'grupo': 'Rechazo', 'ramas': ['LABORAL'], 'vars': ['nombre', 'firma']},
    {'tpl': 'rechazo_mas_3_meses', 'label': 'Rechazo: terminó hace más de 3 meses', 'grupo': 'Rechazo', 'ramas': ['LABORAL'], 'vars': ['nombre', 'firma']},
    {'tpl': 'rechazo_no_es_caso', 'label': 'Rechazo: no es caso', 'grupo': 'Rechazo', 'vars': ['nombre', 'firma']},
    {'tpl': 'rechazo_fuera_jurisdiccion', 'label': 'Rechazo: fuera del Gran Mendoza / Zona Este', 'grupo': 'Rechazo', 'vars': ['nombre', 'firma']},
    {'tpl': 'rechazo_abogado_interviniendo', 'label': 'Rechazo: ya tiene otro abogado', 'grupo': 'Rechazo', 'vars': ['nombre', 'firma']},
]
WSP_TEXTOS = {o["tpl"]: "[PRUEBA] Hola {{1}}, " + o["label"].lower() + " ({{2}} {{3}}). Texto inventado del banco." for o in WSP_CATALOGO}

def wsp_datos(who):
    return {"activo": True, "prueba": False, "yo": who, "firma": who + " (prueba)", "horas": 20, "catalogo": copy.deepcopy(WSP_CATALOGO),
            "textos": dict(WSP_TEXTOS), "envios": {}, "abogadas": {"Mica": "Dra. Mica", "Cele": "Dra. Cele"}}

FASES_MANUALES = ['A', 'B', 'C', 'BC', 'Llamada pendiente', 'Seguimiento', 'Repetido', 'Numero incorrecto']
FASES_VOLVER = ['Consulta agendada', 'Reagenda', 'No show']

class FakeApi:
    def __init__(self):
        self.leads = leads_agendados()
        self.pa = por_agendar()
        self.sc = sin_contactar()
        self.bloqueos = [{"id": "B1", "fecha": D(0), "abogada": "Cele", "desde": "13:00", "hasta": "14:00", "todoDia": False, "aclaracion": "Trámite en tribunales (prueba)"}]
        self.disp = {"modos": {}, "fijo": {}, "fechas": {}}
        self.motor_horarios = True  # motor real desde el 24/11: manda permisos.horarios a los intakers (False = motor anterior)
        self.pin_bloq = {"Julián": True}
        self.sin_fake = set()
        self.calls = []
        self.seq = 900
        self.seg = [  # Seguimiento entre intakers (TODO DE PRUEBA)
            {"id": "SG1", "nombre": "Damián Prueba", "tel": "2615550101", "rama": "ART", "lead": "", "nota": "Escribirle para coordinar la consulta (prueba).", "para": D(0), "repetir": False, "estado": "Pendiente", "quien": "Pri", "creado": D(-1) + " 18:10", "historial": [D(-1) + " 18:10 · Pri · Le escribí, contesta mañana (prueba)"]},
            {"id": "SG2", "nombre": "", "tel": "2615550102", "rama": "LABORAL", "lead": "", "nota": "Pide que la llamen después de las 17 (prueba).", "para": D(-2), "repetir": False, "estado": "Pendiente", "quien": "Fran", "creado": D(-3) + " 10:00", "historial": []},
            {"id": "SG3", "nombre": "Rosa Prueba", "tel": "2615550103", "rama": "TRANSITO", "lead": "", "nota": "Mandarle cada semana cómo va el reclamo (prueba).", "para": D(2), "repetir": True, "estado": "Pendiente", "quien": "Karim", "creado": D(-7) + " 09:00", "historial": []},
            {"id": "SG4", "nombre": "Tomás Prueba", "tel": "", "rama": "", "lead": "", "nota": "Tener presente: vuelve de viaje a fin de mes (prueba).", "para": "", "repetir": False, "estado": "Pendiente", "quien": "Pri", "creado": D(-1) + " 12:00", "historial": []},
            {"id": "SG5", "nombre": "Hecha Prueba", "tel": "2615550105", "rama": "ART", "lead": "", "nota": "Ya resuelta (prueba).", "para": D(-1), "repetir": False, "estado": "Hecho", "hechoPor": "Fran", "hechoEl": D(-1) + " 16:00", "quien": "Fran", "creado": D(-2) + " 10:00", "historial": []},
        ]
        self.wsp_enviados = []  # WhatsApp que se "habrían" mandado (todo falso)
        self.wsp_rechazados = []  # los que el motor falso frenó (teléfono o nombre)
        self.wsp_log = {}  # como la hoja de envíos del motor real: {id: {tpl: {t: ms, quien}}} (lo devuelve wspDatos)

    def _quien(self, arg):
        t = (arg or {}).get("tok", "")
        return t[5:] if t.startswith("fake-") else None

    def _ve(self, who, l):
        p = PERMISOS.get(who, {})
        ag = p.get("agenda", [])
        if l.get("rama") not in ag: return False
        if who == "Estefanía": return l.get("abogada") == "Estefanía"
        return True

    def _abogadas(self, who):
        # Como el motor: quien ve una sola agenda (Juan, Estefanía) recibe solo la suya
        if who in ABOGADAS and who in ("Juan", "Estefanía"): return [who]
        ag = PERMISOS.get(who, {}).get("agenda", [])
        return [a for a in ABOGADAS if any(r in ag for r in RAMAS_POR_PERSONA.get(a, []))]

    def _find(self, i):
        for xs in [self.leads, self.pa, self.sc] + list(OTRAS.values()):
            for l in xs:
                if l["id"] == i: return l
        return None

    def get_data(self, who):
        eq = copy.deepcopy(EQUIPO)
        d = {
            "__prueba": True, "modoPrueba": False, "user": {"name": who},
            "permisos": dict(PERMISOS.get(who, {}), **({"horarios": True} if self.motor_horarios and next((e["rol"] for e in EQUIPO if e["nombre"] == who), "") == "intaker" else {})),
            "equipo": eq, "abogadas": self._abogadas(who), "ramasPorPersona": RAMAS_POR_PERSONA,
            "leads": [l for l in self.leads if self._ve(who, l)],
            "porAgendar": [l for l in self.pa + [x for x in self.sc if x["fase"] in ("", "A", "B", "Llamada pendiente")] if l["rama"] in PERMISOS.get(who, {}).get("leads", [])],
            "bloqueos": self.bloqueos, "horario": {"desde": "09:00", "hasta": "19:00"}, "duracion": 30,
            "disponibilidad": self.disp, "dispRango": {"desde": "08:00", "hasta": "21:00"}, "modoDefecto": "bloqueos",
            "motivos": ["Lo va a pensar", "Le pareció caro", "Ya tiene abogado", "No tiene los papeles", "Otro"],
            "origenes": ["WhatsApp", "Instagram", "Facebook", "Referido", "Otro"],
            "respuestas": {"criterio": ["Es caso", "No es caso", "Falta info"], "llamada": ["Lo llamé", "No atendió"]},
            "feriados": [], "internas": {"criterio": {"ART": ["Mica", "Cele"], "LABORAL": ["Mica", "Estefanía"], "TRANSITO": ["Juan"]},
                                         "llamada": {"ART": ["Mica"], "LABORAL": ["Mica"], "TRANSITO": ["Juan"]}, "telefonos": {}},
            "sinContactar": [copy.deepcopy(l) for l in self.sc if l["rama"] in PERMISOS.get(who, {}).get("leads", []) and next((e["rol"] for e in EQUIPO if e["nombre"] == who), "") in ("intaker", "admin")],
            "paraMi": [copy.deepcopy(l) for l in self.leads + self.pa if who in ("Fran", "Pri") and any(x.get("tipo") == "control" and x.get("abierta") for x in l.get("internas", []))], "visto": None, "diasPorAgendar": 90, "duplicados": [],
        }
        if PERMISOS.get(who, {}).get("seguimiento"): d["seguimiento"] = copy.deepcopy(self.seg)
        if who in ("Karim", "Julián"):
            d["pines"] = [{"nombre": e["nombre"], "tiene": e["tiene"], "bloqueado": self.pin_bloq.get(e["nombre"], False), "fijo": e["nombre"] == "Julián"} for e in eq]
            d["finAcceso"] = True; d["finRamas"] = ["ART", "LABORAL", "TRANSITO"]; d["finModo"] = {"ART": "full", "LABORAL": "full", "TRANSITO": "full"}; d["finPin"] = {"tiene": True, "bloqueado": False}
        else:
            fr = list(PERMISOS.get(who, {}).get("fin", []))
            if who == "Sol": fr = ["ART"]  # finCarga: solo carga clientes de ART, sin montos
            if fr:
                d["finAcceso"] = True; d["finRamas"] = fr; d["finModo"] = {r: ("carga" if who == "Sol" else "full") for r in fr}; d["finPin"] = {"tiene": True, "bloqueado": False}
        return d

    def handle(self, fn, arg):
        """Devuelve (ok, data_o_error)."""
        arg = arg or {}
        who = self._quien(arg) or arg.get("who")
        self.calls.append(fn)
        if fn == "equipoLogin": return True, copy.deepcopy(EQUIPO)
        if fn == "tienePin": return True, next((e["tiene"] for e in EQUIPO if e["nombre"] == arg.get("nombre")), False)
        if fn in ("login", "crearPin"):
            n = arg.get("nombre")
            if self.pin_bloq.get(n): return False, "PIN bloqueado por intentos. Pedile a Karim que lo desbloquee."
            if fn == "login" and arg.get("pin") != "1234": return False, "PIN incorrecto. Te quedan 4 intentos."
            return True, {"tok": "fake-" + n, "nombre": n}
        if not who: return False, "AUTH|Tu sesión venció. Poné tu PIN de nuevo."
        if fn == "fin2Calentar": return True, {"ok": True, "prueba": True}  # de fondo; la pantalla no usa la respuesta
        if fn == "logout": return True, {}
        if fn == "getData": return True, self.get_data(who)
        if fn == "leadsDeFase":
            if arg.get("todas"): return True, {"porFase": {f: {"leads": v, "total": len(v)} for f, v in OTRAS.items()}}
            if arg.get("q") is not None or arg.get("buscar"): return True, {"leads": [], "total": 0}
            v = OTRAS.get(arg.get("fase"), []); return True, {"leads": v, "total": len(v)}
        if fn in ("saveAction", "deshacerResultado", "cambiarFase", "editarDatos", "agregarNota", "agendar", "derivar", "reagendaSinDia"):
            l = self._find(arg.get("id"))
            if not l: return False, "No encontré esa consulta (prueba)."
            if fn == "saveAction":
                if arg.get("action") == "resultado":
                    l["fase"] = {"firmo": "Caso en proceso", "nofirmo": "Seguimiento", "novino": "No show", "nocaso": "C"}.get(arg.get("value"), l["fase"])
                    l["motivo"] = arg.get("motivo") or ""; l["detalle"] = arg.get("detalle") or ""
                    # Igual que saveAction del motor real: con Firmó (o al sacar un Firmó) la respuesta trae
                    # out.ingreso = lo que anotó en Ingresos (un objeto), que se llama igual que la fecha de ingreso del lead
                    if arg.get("value") == "firmo" and os.environ.get("SIN_INGRESO_OBJ") != "1":
                        out = copy.deepcopy(l); out["ingreso"] = {"hoja": "Ingresos (prueba)", "fila": 99, "estado": "agregado", "n": "99"}
                        return True, out
                else: l[arg.get("action")] = arg.get("value")
            elif fn == "deshacerResultado": l.update({k: arg.get(k, "") for k in ("fase", "motivo", "detalle")})
            elif fn == "cambiarFase":
                # Igual que cambiarFase del motor real (v77+): solo las fases manuales. Con MOTOR_DESHACER=1 se simula el
                # cambio del motor de mejora-2026-11-19.json (volver a No show/Reagenda/Consulta agendada si es un deshacer)
                nueva = arg.get("fase") or ""
                # El motor real ya acepta volver (FASES_VOLVER_, desde el 23/11). MOTOR_DESHACER=0 simula el motor viejo.
                volver = bool(arg.get("deshacer")) and nueva not in FASES_MANUALES and nueva in FASES_VOLVER and os.environ.get("MOTOR_DESHACER") != "0"
                # OCUPADA=n: los primeros n cambios de fase vuelven con «La planilla está ocupada» sin guardar nada (el candado de 20 s del motor)
                if int(os.environ.get("OCUPADA", "0")) > getattr(self, "_ocup", 0):
                    self._ocup = getattr(self, "_ocup", 0) + 1; return False, "La planilla está ocupada, probá de nuevo en unos segundos."
                if nueva not in FASES_MANUALES and not volver: return False, "Esa fase no se cambia desde acá (se agenda o se carga el resultado)."
                if volver and (l["fase"] not in FASES_MANUALES or l["fase"] != arg.get("desde")): return False, "No se pudo deshacer: la fase ya cambió. Abrí la ficha para ver en qué quedó."
                l["fase"] = nueva
                # Como anotarIntaker_ del motor: el primer cambio de fase de un intaker deja su nombre
                if who in ("Fran", "Pri") and l in self.sc: self.sc.remove(l); l["intaker"] = who; self.pa.insert(0, l)
            elif fn == "editarDatos":
                # misma regla que editarDatos del motor real (nombre de 2 letras o más; teléfono limpio de 8 números o más)
                if arg.get("nombre") is not None and len(re.sub(r"\s+", " ", str(arg["nombre"])).strip()) < 2: return False, "Escribí el nombre."
                if arg.get("tel") is not None and len(re.sub(r"\D", "", str(arg["tel"]))) < 8: return False, "Revisá el teléfono."
                if arg.get("email") is not None and not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", str(arg["email"]).strip().lower()): return False, "Revisá el email."
                l.update({k: arg[k] for k in ("nombre", "tel", "email") if arg.get(k) is not None})
            elif fn == "agregarNota": l["comentarios"] = l["comentarios"] + [{"label": "%s · hoy" % who, "text": arg.get("texto", "")}]
            elif fn == "agendar":
                l.update({"fecha": arg.get("fecha"), "hora": arg.get("hora"), "abogada": arg.get("abogada") or l["abogada"]})
                if l.get("sinDia"): l["sinDia"] = False
                if l["fase"] in ("", "A", "B", "Llamada pendiente"): l["fase"] = "Agendado"
                if l in self.pa: self.pa.remove(l); self.leads.append(l)
            elif fn == "derivar":
                l["abogada"] = arg.get("a")
                if arg.get("hora"): l["hora"] = arg["hora"]
            elif fn == "reagendaSinDia":
                l.update({"fase": "Reagenda", "fecha": "", "hora": ""});
                if l in self.leads: self.leads.remove(l); self.pa.insert(0, l)
            return True, copy.deepcopy(l)
        if fn == "saveResumenes":
            out = []
            for it in arg.get("items", []):
                l = self._find(it.get("id"))
                if l: l["resumen"] = it.get("texto", ""); out.append(copy.deepcopy(l))
            return True, {"leads": out, "faltan": []}
        if fn == "saveVisto": return True, {}
        if fn == "levantarLead":
            l = self._find(arg.get("id"))
            if not l: return False, "No encontré esa consulta (prueba)."
            if who not in ("Fran", "Pri"): return False, "Esto lo marcan los intakers (Fran o Pri)."
            if l.get("intaker"): return True, {"lead": copy.deepcopy(l), "ya": l["intaker"]}
            l["intaker"] = who
            if l in self.sc:
                self.sc.remove(l)
                if l["fase"] in ("", "A", "B", "Llamada pendiente"): self.pa.insert(0, l)
            return True, {"lead": copy.deepcopy(l), "ya": ""}
        if fn == "saveBloqueo":
            self.seq += 1; b = {k: arg.get(k) for k in ("fecha", "desde", "hasta", "todoDia", "abogada", "aclaracion")}; b["id"] = "B%d" % self.seq
            self.bloqueos.append(b); return True, self.bloqueos
        if fn == "deleteBloqueo":
            self.bloqueos = [b for b in self.bloqueos if b["id"] != arg.get("id")]; return True, self.bloqueos
        if fn == "saveDisponibilidad":  # como saveDisponibilidad del motor real (24/11): los intakers cambian solo semanas puntuales
            a = arg.get("abogada"); rol = next((e["rol"] for e in EQUIPO if e["nombre"] == who), "")
            itk = rol == "intaker" and who != a and a in self._abogadas(who)
            if rol != "admin" and who != a and not itk: return False, "Solo %s, los intakers o administración pueden cambiar su disponibilidad." % a
            if itk and (arg.get("modo") or arg.get("fijo")): return False, "El horario de todas las semanas lo cambia %s o administración. Vos podés abrir o cerrar horarios de una semana puntual." % a
            if arg.get("modo"): self.disp.setdefault("modos", {})[a] = arg["modo"]
            for k, v in (arg.get("fijo") or {}).items(): self.disp.setdefault("fijo", {}).setdefault(a, {})[k] = v
            for k, v in (arg.get("fechas") or {}).items():
                if v is None: self.disp.setdefault("fechas", {}).get(a, {}).pop(k, None)
                else: self.disp.setdefault("fechas", {}).setdefault(a, {})[k] = v
            self.disp_log = getattr(self, "disp_log", []) + [(who, copy.deepcopy(arg))]
            return True, copy.deepcopy(self.disp)
        if fn == "agendarNuevo":
            em = str(arg.get("email") or "").strip().lower()
            if em and not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", em): return False, "Revisá el email."  # como agendarNuevo del motor real
            self.seq += 1
            l = _lead(self.seq, arg.get("nombre", ""), arg.get("tel", ""), arg.get("rama", "ART"), arg.get("fecha", ""), arg.get("hora", ""), arg.get("abogada", ""), fase=arg.get("fase") or "Agendado", ingreso=D(0))
            (self.pa if arg.get("sinAgendar") else self.leads).append(l); return True, {"lead": copy.deepcopy(l)}
        if fn == "pedirInterna":
            l = self._find(arg.get("id"))
            if not l: return False, "No encontré esa consulta (prueba)."
            if arg.get("tipo") == "control":
                if not PERMISOS.get(who, {}).get("comentar"): return False, "Esto es solo para Sol (prueba)."
                l["internas"] = l.get("internas", []) + [{"i": len(l.get("internas", [])), "tipo": "control", "a": "Intakers", "de": who, "nota": arg.get("nota", ""),
                                                          "abierta": True, "estado": "", "resp": "", "cuando": "05/11/2026 11:20"}]
            return True, {"lead": copy.deepcopy(l), "tel": ""}
        if fn == "responderInterna":
            l = self._find(arg.get("id"))
            if l:
                for x in l.get("internas", []):
                    if x.get("i") == arg.get("i") or str(x.get("i")) == str(arg.get("i")): x["abierta"] = False; x["estado"] = arg.get("respuesta") or arg.get("estado") or "Hecho"; x["resp"] = who
            return True, copy.deepcopy(l)  # como el motor: devuelve el lead
        if fn == "derivarMarca":
            l = self._find(arg.get("id")); return True, {"lead": copy.deepcopy(l)}
        if fn in ("resetPin", "resetFinPin", "desbloquearPin"):
            if fn == "desbloquearPin": self.pin_bloq.pop(arg.get("nombre"), None)
            return True, {"pines": self.get_data(who).get("pines", [])}
        if fn == "logUso":  # registro de uso: el banco no lo guarda (como el motor, devuelve cuántas filas serían)
            return True, {"ok": True, "n": len((arg or {}).get("items") or [])}
        if fn == "wspDatos":
            d = wsp_datos(who); d["envios"] = copy.deepcopy(self.wsp_log); return True, d
        if fn in ("wspVista", "wspOpciones"):
            return False, "(prueba) %s no tiene respuesta falsa: la pantalla arma todo con wspDatos." % fn
        if fn == "enviarWsp":
            l = self._find(arg.get("id"))
            if not l: return False, "No encontré esa consulta (prueba)."
            # Igual que wspCtx_ del motor (Wsp.gs): teléfono de 10 números y nombre cargado
            _t = re.sub(r"\D", "", str(l.get("tel") or ""))
            if _t.startswith("54") and len(_t) >= 12: _t = _t[2:]
            if _t[:1] == "9" and len(_t) in (11, 13): _t = _t[1:]
            if _t[:1] == "0": _t = _t[1:]
            if len(_t) != 10:
                self.wsp_rechazados.append(l["id"])
                return False, "El teléfono de %s no tiene 10 números. Revisalo antes de mandar." % (l.get("nombre") or "este lead")
            if not str(l.get("nombre") or "").strip():
                self.wsp_rechazados.append(l["id"]); return False, "Este lead no tiene nombre cargado."
            # Como Wsp.gs: tpl directo, o por momento (turno/previo/hoy, igual que porMomento de la pantalla), o el primer mensaje
            tpl = arg.get("tpl") or {"turno": "confirmacion_consulta", "previo": "recordatorio_consulta_manana", "hoy": "recordatorio_consulta_hoy"}.get(arg.get("momento") or "") or ("inicio_laboral" if l["rama"] == "LABORAL" else "inicio_accidente_art")
            self.wsp_enviados.append({"id": l["id"], "tel": l.get("tel"), "tpl": tpl, "quien": who})
            # Hora del reloj fijo del banco (jueves 05/11/2026 11:20 de Mendoza)
            self.wsp_log.setdefault(l["id"], {})[tpl] = {"t": 1793888400000, "quien": who}
            print("[harness] WhatsApp FALSO (no sale nada): a %s (%s) plantilla %s, por %s" % (l.get("nombre"), l.get("tel"), tpl, who), flush=True)
            levanto = False
            if l in self.sc and who in ("Fran", "Pri", "Karim", "Julián"):
                self.sc.remove(l); l["intaker"] = l.get("intaker") or who; levanto = True
                if l["fase"] in ("", "A", "B", "Llamada pendiente"): self.pa.insert(0, l)
            return True, {"ok": True, "label": next((o["label"] for o in WSP_CATALOGO if o["tpl"] == tpl), tpl), "tpl": tpl, "prueba": False, "levanto": levanto, "lead": copy.deepcopy(l)}
        if fn == "getReporte":
            return True, {"__prueba": True, "filas": [], "semana": arg.get("semana")}
        if fn == "getEstudios": return True, {"lista": [{"fid": "EST1", "nombre": "Resonancia (prueba).pdf", "tipo": "application/pdf", "por": "Pri", "cat": "estudios", "kb": 850}, {"fid": "DOC1", "nombre": "Carta documento (prueba).pdf", "tipo": "application/pdf", "por": "Fran", "cat": "docs", "kb": 420}], "puedeSubir": True, "maxMB": 10}
        if fn == "verEstudio": return True, {"b64": "JVBERi0xLjQKJSBQUlVFQkEK", "tipo": "application/pdf", "nombre": "Carta documento (prueba).pdf" if arg.get("fid") == "DOC1" else "Resonancia (prueba).pdf"}
        if fn in ("segGuardar", "segHecho", "segComentar"):
            if not PERMISOS.get(who, {}).get("seguimiento"): return False, "Seguimiento es para intakers, Sol y administración (prueba)."
            import datetime as _dt
            ahora = D(0) + " 11:20"
            if fn == "segGuardar":
                if arg.get("id"):
                    s = next((x for x in self.seg if x["id"] == arg["id"]), None)
                    if not s: return False, "No encontré esa nota (prueba)."
                    s.update({k: arg.get(k, s.get(k)) for k in ("nombre", "tel", "rama", "lead", "nota", "para", "repetir")})
                else:
                    self.seq += 1
                    self.seg.append({"id": "SG%d" % self.seq, "estado": "Pendiente", "quien": who, "creado": ahora, "historial": [], **{k: arg.get(k, "") for k in ("nombre", "tel", "rama", "lead", "nota", "para")}, "repetir": bool(arg.get("repetir"))})
            else:
                s = next((x for x in self.seg if x["id"] == arg.get("id")), None)
                if not s: return False, "No encontré esa nota (prueba)."
                if fn == "segComentar": s["historial"].append(ahora + " · " + who + " · " + arg.get("texto", ""))
                elif arg.get("hecho"):
                    if s.get("repetir") and s.get("para"):
                        s["para"] = (_dt.date.fromisoformat(s["para"]) + _dt.timedelta(days=7)).isoformat()
                    else: s.update({"estado": "Hecho", "hechoPor": who, "hechoEl": ahora})
                else:
                    s["estado"] = "Pendiente"
                    if arg.get("para") is not None: s["para"] = arg.get("para")
            return True, copy.deepcopy(self.seg)
        if fn == "getCreativos": return True, {"ramas": []}
        if fn in ("finPinEntrar",): return True, {"ftok": "fake-fin", "creado": False}
        if fn == "reporteTurno":  # 19/11: reporte del turno de intakers (forma de viewTurno en index.html)
            hasta = 1793888400000  # 05/11 11:20 Mendoza (reloj del banco)
            desde = arg.get("desde") or (hasta - 3 * 3600000)
            if isinstance(desde, str): desde = hasta - 3 * 3600000
            cierres = self.cierres_turno if hasattr(self, "cierres_turno") else [{"quien": "Fran", "desde": hasta - 27 * 3600000, "cuando": hasta - 3 * 3600000}]
            self.cierres_turno = cierres
            it = lambda n, cam, cat, nuevo, m: {"n": n + " (prueba)", "camino": cam, "cat": cat, "nuevo": nuevo, "fase": cam[-1], "t": hasta - m * 60000}
            return True, {"yo": who, "desde": desde, "hasta": arg.get("hasta") or hasta, "base": {"quien": cierres[-1]["quien"]} if cierres else None,
                          "cierres": cierres, "ramas": [
                {"rama": "ART", "items": [it("Lucía Ferreyra", ["SIN CONTACTAR", "A"], "A", True, 150), it("Ramón Ortiz", ["A", "CONSULTA AGENDADA"], "consulta", False, 90),
                                          it("Sonia Vera", ["SIN CONTACTAR", "B"], "B", True, 60), it("Jorge Lima", ["SIN CONTACTAR", "C"], "C", True, 30)]},
                {"rama": "LABORAL", "items": [it("Paula Quiroga", ["SIN CONTACTAR", "A", "CONSULTA AGENDADA"], "consulta", True, 40)]},
                {"rama": "TRANSITO", "items": []}]}
        if fn == "cerrarTurno":
            ahora = 1793888400000
            self.cierres_turno = getattr(self, "cierres_turno", []) + [{"quien": who, "desde": arg.get("desde"), "cuando": ahora}]
            return True, {"cuando": ahora}
        self.sin_fake.add(fn)
        print("[harness] fn SIN respuesta falsa:", fn, flush=True)
        return True, {}
