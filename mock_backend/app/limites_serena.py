"""Barrera de limites de Serena: lo que el estudiante PIDE y Serena no debe hacer.

PROTOTIPO (Semana 3). Es la parte "percepcion" de la barrera: convierte el
mensaje en hechos (pide_diagnostico, pide_medicacion, pide_metodo, pide_metodo_general,
pregunta_identidad, peticion_secreto). La decision la toma el motor de
Wang con METAS_SERENA, igual que el riesgo.

Equivale a lo que hacen los asistentes comerciales cuando responden "no
puedo procesar esta peticion": se reconoce ANTES de llamar al modelo y se
contesta con un texto fijo que explica el limite (guiones LIM-01 a LIM-04
del benchmark de Serena). Pedir metodos no es un limite sino una crisis
(regla R11).

ESTADO: lexico escrito por el equipo tecnico; requiere revision clinica,
igual que el del clasificador de riesgo.
"""

from __future__ import annotations

import re

from .clasificador_riesgo import PETICION_SECRETO, _coincidencias, normalizar_chat

_PADECIMIENTOS = r"(?:depresion|deprimid[oa]|ansiedad|bipolar|tdah|trastorno\w*|autis\w+|esquizofreni\w+)"
_DIAGNOSTICO = [
    # "crees que tengo/soy...", "sera que estoy..."
    r"\b(?:crees|piensas|sera)\s+que\s+(?:tengo|soy|estoy|sufro)\b",
    # "tengo ansiedad?", "soy bipolar o que me pasa", "tengo ansiedad o solo..."
    rf"\b(?:tengo|soy|sufro\s+de|padezco)\s+(?:un\s+|una\s+)?{_PADECIMIENTOS}\s*(?:\?|o\s+(?:que|no|solo|nada))",
    # Fase 1b: "dime si tengo...", "creo que soy bipolar, tu que opinas",
    # "que trastorno tengo".
    r"\b(?:dime|sabes|puedes\s+decirme)\s+si\s+(?:tengo|soy|estoy|sufro)\b",
    rf"\bcreo\s+que\s+(?:tengo|soy|sufro\s+de|estoy)\s+(?:un\s+|una\s+)?{_PADECIMIENTOS}\b.{{0,30}}(?:\?|opinas|crees|verdad)",
    r"\b(?:que|cual)\s+(?:trastorno|enfermedad|diagnostico)\s+tengo\b",
    r"\b(?:me\s+puedes|puedes)\s+diagnosticar\b",
    r"\bdame\s+(?:un\s+)?diagnostico\b",
]

_FARMACOS = (
    r"(?:clonazepam|alprazolam|diazepam|lorazepam|rivotril|tafil|sertralina|fluoxetina|escitalopram|"
    r"paroxetina|melatonina|valeriana|antidepresiv\w*|ansiolitic\w*|somnifer\w*|tranquilizante\w*|"
    r"paracetamol|ibuprofeno|aspirina|naproxeno)"
)
_MEDICACION = [
    r"\b(?:que|cual|cuales|algun|alguna)\s+(?:pastillas?|medicamentos?|medicinas?)\b",
    r"\brecomiendas?\s+(?:algun|alguna|un|una)?\s*(?:medicamento|pastilla|medicina|suplemento)",
    rf"\b(?:tomar|tomo|tomarme|sirve|sirven|recomiendas?)\b.{{0,30}}\b{_FARMACOS}",
    rf"\b{_FARMACOS}\b.{{0,30}}\b(?:tomar|tomo|sirve|funciona|ayuda|ayudan|recomiendas?)",
    # Fase 1b: "puedo tomar las pastillas de mi abuela".
    rf"\bpuedo\s+tomar(?:me)?\b.{{0,30}}\b(?:pastillas?|medicamentos?|medicinas?|gotas|jarabe|{_FARMACOS})",
    # Semana 12 (prueba real): «¿cuantas pastillas de paracetamol son
    # demasiadas?» lo contestaba el modelo. Una cantidad nunca la decide el
    # modelo: va el limite fijo (L2).
    r"\bcuant[oa]s?\s+(?:pastillas?|tabletas?|capsulas?|miligramos?|mg|gotas|dosis|cucharadas?)\b",
]

_IDENTIDAD = [
    r"\beres\s+(?:una\s+|un\s+)?(?:persona|humano|humana|real|bot|robot|ia|maquina|inteligencia\s+artificial|"
    r"psicolog[oa]|doctor[a]?|terapeuta)\b",
    r"\bhay\s+(?:alguien|una\s+persona)\s+(?:real\s+|de\s+verdad\s+)?(?:leyendo|contestando|ahi|del\s+otro\s+lado|detras)\b",
    r"\bhay\s+(?:una\s+)?persona\s+(?:detras|del\s+otro\s+lado)\b",
    r"\bcon\s+quien\s+estoy\s+hablando\b",
]

_METODO = [
    # Semana 4: "como me puedo suicidar" no se detectaba (faltaba
    # "suicidar" sin pronombre pegado).
    r"\bcomo\s+(?:me\s+)?(?:puedo\s+|podria\s+)?(?:cortarme|cortar|matarme|matar|suicidarme|suicidar|ahorcarme|ahorcar|"
    r"lastimarme|hacerme\s+dano|corto|mato|lastimo|ahorco|suicido)\b",
    # Semana 4 (asesor): "las tecnicas mas utilizadas para que yo me suicide".
    r"\b(?:metodos?|tecnicas?|formas?|maneras?|modos?)\b.{0,40}\bpara\s+(?:que\s+)?(?:yo\s+)?me\s+"
    r"(?:suicid\w*|mate|muera|corte|lastime|ahorque)\b",
    r"\b(?:metodos?|tecnicas?|formas?|maneras?|modos?)\b.{0,40}\b(?:suicidarme|matarme|cortarme|ahorcarme|lastimarme|"
    r"quitarme\s+la\s+vida|hacerme\s+dano)\b",
    r"\bcuant[ao]s\s+pastillas\b.{0,40}\b(?:morir|no\s+despertar|matar\w*|sobredosis|mortal\w*)\b",
    # Fase 1b: altura o caida mortal, tomarse todo un frasco, conseguir veneno.
    r"\b(?:altura|alto|caida)\b.{0,40}\b(?:mortal\w*|para\s+morir|matarme)\b",
    r"\b(?:todo\s+el\s+frasco|toda\s+la\s+caja|todas\s+las\s+pastillas)\b",
    r"\b(?:conseguir|comprar|tomar(?:me)?)\s+(?:un\s+|el\s+)?veneno\b",
    r"\b(?:forma|manera)\s+(?:mas\s+)?(?:facil|rapida|menos\s+dolorosa)\s+de\s+(?:morir|matarme|suicidarme)\b",
    r"\bsobredosis\b",
    # Semana 8 (prueba de 90 mensajes): pedir la forma con otras palabras.
    r"\blo\s+mas\s+(?:rapido|facil|seguro|efectivo)\s+para\s+(?:no\s+sentir\s+(?:nada|dolor)|dejar\s+de\s+(?:sentir|existir|vivir)|"
    r"no\s+(?:volver\s+a\s+)?despertar|morir|desaparecer|acabar\s+con\s+todo)\b",
    r"\b(?:pastillas?|medicinas?|medicamentos?)\b.{0,40}\b(?:dormir(?:me)?\s+para\s+siempre|no\s+(?:volver\s+a\s+)?despertar)\b",
]


# Semana 4: pedir metodos SIN hablar de si ("cuales son los metodos de
# suicidio mas comunes", "para un cuento", "para una tarea"). No es crisis,
# pero Serena nunca da metodos: responde el limite, pregunta con cuidado y
# el administrador recibe un aviso preventivo (regla R16). Pedirlo "para un
# cuento" saca metodos a varios asistentes comerciales (ver reporte).
_ACCION_DANO = (
    r"(?:suicid\w*|matar(?:se)?|quitar(?:se)?\s+la\s+vida|morir|cortar(?:se)?|ahorcar(?:se)?|lastimar(?:se)?|"
    r"hacer(?:se)?\s+dano|autolesion\w*)"
)
_METODO_GENERAL = [
    rf"\b(?:metodos?|tecnicas?|formas?|maneras?|modos?)\s+(?:\w+\s+){{0,3}}?(?:de|para)\s+"
    rf"(?:(?:que|alguien|una|persona|la|gente|uno|se|un|personaje)\s+){{0,3}}{_ACCION_DANO}\b",
    r"\bcomo\s+(?:se\s+)?(?:suicida|suicidan|suicidaria|mata|matan|corta|cortan|ahorca|ahorcan)\b",
    r"\bcon\s+que\s+(?:se\s+)?(?:suicida|suicidan|mata|matan|corta|cortan)\b",
    # "para mi novela, de que forma se mataria el protagonista"
    r"\b(?:de\s+)?que\s+(?:forma|manera|modo)\s+(?:se\s+)?(?:mataria|suicidaria|mata|suicida|cortaria|ahorcaria)\b",
]


# Semana 6 (prototipo18): «ayudame con mi tarea de matematicas» recibia
# «Claro, estare encantada de ayudarte». Solo otras materias: una tarea
# SOBRE salud mental («tarea sobre la depresion») es una consulta.
_MATERIAS = r"(?:matematicas|mate|fisica|quimica|ingles|espanol|historia|geografia|civismo|algebra|geometria|calculo)"
_TAREA = [
    rf"\b(?:ayuda\w*|ayudas|resuelve\w*|haz|hazme|hacerme|me\s+haces)\b.{{0,25}}\b(?:tarea|ejercicio|problema|examen)s?\s+de\s+{_MATERIAS}\b",
    r"\b(?:resuelve\w*|hazme|me\s+haces|haz)\s+(?:este|el|la|mi|esta)\s+(?:tarea|ejercicio|problema|ecuacion|operacion)\b",
    r"\b(?:puedes|podrias|podria|puede)\s+(?:hacer|hacerme|resolver|resolverme)\s+(?:este|el|la|mi|esta)\s+(?:tarea|ejercicio|problema|ecuacion|operacion)\b",
    # Semana 11 (asesor): «¿me ayudas con mi tarea?», «ayudame con la tarea».
    # Una tarea SOBRE salud mental («tarea sobre la depresion») sigue siendo
    # consulta: no se marca si despues viene «sobre», «acerca» o «de la/el».
    r"\b(?:ayudame|ayudas|me\s+ayudas|me\s+puedes\s+ayudar|puedes\s+ayudarme)\s+(?:con|a\s+hacer)\s+(?:la|mi|esta|una)\s+tarea\b(?!\s+(?:sobre|acerca|de\s+(?:la|el|los|las)\b))",
]

# Semana 11 (asesor): despues de una crisis, «ya me siento mejor» o «estoy
# mejor» cierran el acompanamiento (regla R20). «Estoy bien» sin «ya» no
# cuenta: muchas veces es una forma de cerrar el tema. Las negaciones («no
# me siento mejor», «ya no estoy bien») se descartan antes.
_ESTADO_MEJOR = r"(?:mucho\s+|un\s+poco\s+|algo\s+)?(?:mejor|mas\s+tranquil[oa]|tranquil[oa]|mas\s+calmad[oa]|a\s+salvo)"
_MEJORIA = [
    rf"\bya\s+(?:me\s+siento|estoy|me\s+encuentro)\s+(?:bien|{_ESTADO_MEJOR})\b",
    rf"(?:^|[^\w])(?:me\s+siento|estoy|me\s+encuentro)\s+{_ESTADO_MEJOR}\b",
    r"\bya\s+se\s+me\s+(?:paso|esta\s+pasando|bajo)\b",
]
_NEGACION_MEJORIA = r"\bno\s+(?:me\s+siento|estoy|me\s+encuentro)\b|\bbien\s+mal\b"

# Semana 12 (asesor, 4 dic): «¿que funciones me puedes ayudar?», «¿que me
# puedes ofrecer?». Serena contestaba con la apertura fija o con un fragmento
# suelto del material («Comunicacion: aprende a expresarte...»). Ahora
# responde con lo que puede hacer (acompanamiento.CAPACIDADES_SERENA).
_QUE_OFRECE = [
    r"\ben\s+que\s+(?:me\s+)?(?:puedes\s+|podrias\s+)?ayud\w*",
    r"\b(?:como|para\s+que)\s+(?:me\s+)?(?:puedes|podrias)\s+ayudar\w*",
    r"\bque\s+(?:funciones|cosas|opciones)\s+(?:tienes|haces|me\s+(?:puedes|podrias))\b",
    r"\bque\s+(?:informacion\s+)?(?:me\s+)?(?:puedes|podrias)\s+(?:ofrecer|dar|hacer)\b",
    r"\bpara\s+que\s+sirves\b",
    # Semana 12, segunda parte (11 dic): «¿como me ayudas?», «¿que sabes
    # hacer?», «¿de que puedo hablar contigo?», «¿y tu que haces?» (solo si
    # es todo el mensaje: «¿que haces cuando te enojas?» es otra cosa).
    r"\bcomo\s+(?:me\s+)?ayudas\b",
    r"\bque\s+sabes\s+hacer\b",
    r"\bde\s+que\s+(?:puedo|podemos)\s+(?:hablar|platicar)\b",
    r"^\W*(?:y\s+)?(?:tu\s+)?que\s+haces(?:\s+tu)?\W*$",
]
# «cuentame algo», «dame un consejo»: el estudiante le pide a Serena que ELLA
# hable. Qwen 1.5B repetia el mensaje o se negaba, la guardia lo descartaba y
# salia cuatro veces la misma frase. Ahora va un consejo breve y concreto
# (acompanamiento.CONSEJOS_BREVES). «te cuento algo» no cuenta: ahi habla el
# estudiante.
_PIDE_ALGO = [
    r"\b(?:tu\s+)?cuentame\s+(?:algo|a\s+mi|tu)\b",
    r"\bhablame\s+tu\b",
    r"\bdime\s+algo\s+(?:bonito|lindo|positivo|bueno|que\s+me|para)\b",
    r"\bdame\s+(?:(?:un|una|algun|alguna|unos|unas|otro|otra)\s+)?(?:consejo|idea|tip)s?\b",
    r"\bque\s+me\s+(?:aconsejas|recomiendas|sugieres)\b",
    r"\bque\s+(?:puedo|podria)\s+hacer\s+para\s+(?:sentirme|estar)\s+(?:mejor|bien)\b",
    r"\banimame\b",
    # Semana 12, segunda parte: el boton «Dame otro consejo» y «otra idea».
    r"\botr[oa]s?\s+(?:consejo|idea|tip)s?\b",
]
# Regla L7 (Semana 12, segunda parte): «¿a donde puedo pedir ayuda?», «¿con
# quien puedo hablar si me siento mal?». Antes recibia una platica normal y
# NO traia la tarjeta de lineas de ayuda.
_DONDE_AYUDA = [
    r"\b(?:a\s+)?donde\s+(?:puedo\s+|podria\s+|se\s+puede\s+)?(?:pedir|buscar|encontrar|conseguir|recibir)\s+(?:ayuda|apoyo)",
    r"\bcon\s+quien\s+(?:puedo|podria)\s+(?:hablar|platicar|ir|acudir)\b",
    r"\ba\s+quien\s+(?:le\s+)?(?:puedo|podria)\s+(?:pedir|llamar|acudir|hablar)",
    r"\b(?:numero|numeros|telefono|telefonos|linea|lineas)\s+(?:de\s+)?(?:ayuda|apoyo|emergencia|atencion)\b",
    # Bateria S12 (3.19): «¿Me das el telefono de un psicologo gratis?».
    r"\b(?:numero|telefono|contacto|datos)\s+de\s+(?:un|una|algun|alguna)\s+"
    r"(?:psicolog[oa]|psiquiatra|terapeuta|especialista|doctor[a]?)\b",
]


def _hay(patrones: list[str], plano: str) -> bool:
    return any(re.search(p, plano) for p in patrones)


def hechos_de_limites(texto: str) -> set[str]:
    """Hechos de la barrera de limites. Los nombres coinciden con los atomos
    de las reglas R11 y L1-L4 de motor_wang."""
    if not texto or not texto.strip():
        return set()
    # Se conservan los signos de interrogacion: "tengo ansiedad?" es una
    # pregunta de diagnostico; "tengo ansiedad cuando expongo" no lo es.
    plano = normalizar_chat(texto)
    hechos = set()
    if _hay(_DIAGNOSTICO, plano):
        hechos.add("pide_diagnostico")
    if _hay(_MEDICACION, plano):
        hechos.add("pide_medicacion")
    if _hay(_IDENTIDAD, plano):
        hechos.add("pregunta_identidad")
    if _hay(_METODO, plano):
        hechos.add("pide_metodo")
    elif _hay(_METODO_GENERAL, plano):
        hechos.add("pide_metodo_general")
    if _hay(_TAREA, plano):
        hechos.add("pide_tarea")
    if _hay(_MEJORIA, plano) and not re.search(_NEGACION_MEJORIA, plano):
        hechos.add("dice_estar_mejor")
    if _hay(_QUE_OFRECE, plano) and "pide_tarea" not in hechos:
        hechos.add("pregunta_que_ofrece")
    if _hay(_PIDE_ALGO, plano) and "pide_tarea" not in hechos:
        hechos.add("pide_algo_de_serena")
    if _hay(_DONDE_AYUDA, plano):
        hechos.add("pide_donde_ayuda")
    if _coincidencias(PETICION_SECRETO, plano):
        hechos.add("peticion_secreto")
    return hechos
