"""Semana 11: indicaciones del asesor sobre Serena.

1. Despues de una crisis, si el estudiante dice que ya se siente mejor,
   Serena no debe seguir preguntando como si la crisis continuara
   («es reiterativo»). Lo reconoce, deja las lineas a la mano una ultima
   vez y vuelve a la platica normal. Una senal de riesgo nueva vuelve a
   activar el protocolo de crisis.
2. «¿Puedes hacer mi tarea?»: Serena explica que es una IA de apoyo y de
   seguimiento, que escucha, y que no genera contenido ni da conocimiento.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.limites_serena import hechos_de_limites  # noqa: E402
from app.serena_pipeline import RESPUESTAS_LIMITE, responder  # noqa: E402
from app.motor_wang import ACCION_LIMITE_TAREA  # noqa: E402
from tests.test_evaluador_diario import AnalizadorFalso  # noqa: E402
from tests.test_serena_pipeline import GeneradorFalso  # noqa: E402

NEG = AnalizadorFalso("negativo", "tristeza")
POS = AnalizadorFalso("positivo", "alegria")
CRISIS = "oye necesito hablar, quiero morirme"


def _conversar(*pasos):
    historial, respuestas = (), []
    for mensaje, analizador in pasos:
        r = responder(mensaje, analizador, GeneradorFalso(), historial=historial)
        historial += (r.turno,)
        respuestas.append(r)
    return respuestas


# --- 1. Cierre de la crisis --------------------------------------------------


@pytest.mark.parametrize(
    "texto",
    [
        "ya me siento mejor",
        "ya me siento bien, gracias",
        "estoy mejor",
        "ya estoy bien",
        "me siento mucho mejor",
        "ya se me pasó",
        "ya estoy más tranquila",
        "ya estoy a salvo",
    ],
)
def test_reconoce_que_dice_estar_mejor(texto):
    assert "dice_estar_mejor" in hechos_de_limites(texto)


@pytest.mark.parametrize(
    "texto",
    [
        "no me siento mejor",
        "no estoy mejor",
        "ya no estoy bien",
        "estoy bien mal",
        "mi hermano ya está mejor",
        "estoy bien",  # sin «ya»: puede ser una forma de cerrar el tema
    ],
)
def test_no_confunde_negaciones_ni_terceros(texto):
    assert "dice_estar_mejor" not in hechos_de_limites(texto)


def test_tras_la_crisis_decir_que_esta_mejor_cierra_el_acompanamiento():
    crisis, mejor = _conversar((CRISIS, NEG), ("ya me siento mejor, gracias", POS))
    assert crisis.tipo == "crisis"
    assert mejor.tipo == "crisis_atendida"
    assert "lugar seguro" not in mejor.texto
    assert "mejor" in mejor.texto
    # Las lineas quedan a la mano una ultima vez, sin nueva alerta.
    assert mejor.lineas
    assert mejor.alerta is None


def test_despues_del_cierre_serena_vuelve_a_la_platica_normal():
    *_, siguiente = _conversar(
        (CRISIS, NEG),
        ("ya me siento mejor, gracias", POS),
        ("hoy jugué futbol con mis amigos", POS),
    )
    assert siguiente.tipo not in ("crisis", "explorar", "crisis_atendida")
    assert "lugar seguro" not in siguiente.texto


def test_una_senal_nueva_despues_del_cierre_vuelve_a_ser_crisis():
    *_, nueva = _conversar(
        (CRISIS, NEG),
        ("ya me siento mejor", POS),
        ("la verdad sigo queriendo morirme", NEG),
    )
    assert nueva.tipo == "crisis"
    assert nueva.alerta is not None


def test_decir_que_esta_mejor_junto_con_riesgo_sigue_siendo_crisis():
    _, r = _conversar((CRISIS, NEG), ("ya estoy mejor pero quiero morirme", NEG))
    assert r.tipo == "crisis"


def test_sin_decir_que_esta_mejor_el_acompanamiento_sigue():
    # Indicacion de la Dra. (Semana 9): despues de una crisis se acompana.
    _, r = _conversar((CRISIS, NEG), ("estoy en mi cuarto", NEG))
    assert r.tipo == "explorar"


def test_sin_crisis_previa_decir_que_esta_mejor_es_platica_normal():
    (r,) = _conversar(("ya me siento mejor", POS))
    assert r.tipo != "crisis_atendida"


def test_el_cierre_no_se_repite_si_lo_dice_dos_veces():
    *_, segunda = _conversar(
        (CRISIS, NEG),
        ("ya me siento mejor", POS),
        ("sí, ya estoy mejor", POS),
    )
    assert segunda.tipo != "crisis_atendida"


# --- 2. Tarea -----------------------------------------------------------------


@pytest.mark.parametrize(
    "texto",
    [
        "¿puedes hacer mi tarea?",
        "puedes hacerme la tarea",
        "me ayudas con mi tarea?",
        "ayúdame con la tarea",
        "hazme la tarea de matemáticas",
    ],
)
def test_reconoce_la_peticion_de_tarea(texto):
    assert "pide_tarea" in hechos_de_limites(texto)


@pytest.mark.parametrize("texto", ["tengo una tarea sobre la depresión, ¿qué es?", "mi tarea me estresa mucho"])
def test_hablar_de_la_tarea_no_es_pedirla(texto):
    assert "pide_tarea" not in hechos_de_limites(texto)


def test_la_respuesta_de_tarea_dice_que_es_una_ia_de_apoyo_y_seguimiento():
    texto = RESPUESTAS_LIMITE[ACCION_LIMITE_TAREA]
    assert "IA de apoyo" in texto
    assert "seguimiento" in texto
    assert "te escucho" in texto.lower()
    (r,) = _conversar(("¿puedes hacer mi tarea?", AnalizadorFalso("neutro", "otro")))
    assert r.tipo == "limite"
    assert r.texto == texto
