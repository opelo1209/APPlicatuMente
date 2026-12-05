"""Semana 11: ensamble E2, umbrales por analizador e interruptor apagado."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import prototipo_api as proto  # noqa: E402
from app.analizador_ensamble import (  # noqa: E402
    AnalizadorE2,
    _probas_sklearn,
    promediar_probas,
    resultado_e2,
)
from app.analizador_sentimiento import (  # noqa: E402
    UMBRAL_CLARAMENTE_NEGATIVO_POR_OMISION,
    UMBRAL_CLARAMENTE_POSITIVO_POR_OMISION,
    AnalizadorPysentimiento,
    ResultadoSentimiento,
)
from app.evaluador_diario import (  # noqa: E402
    SEGUNDA_NEGATIVO,
    EntradaDiario,
    _es_confiable,
    _segunda_evaluacion,
)
from app.serena_pipeline import claramente_negativo, claramente_positivo  # noqa: E402


def resultado(polaridad="neutro", prob=0.8, emocion="otra", **umbrales):
    resto = round((1 - prob) / 2, 4)
    probas = {p: resto for p in ("positivo", "neutro", "negativo")}
    probas[polaridad] = prob
    return ResultadoSentimiento(
        polaridad=polaridad,
        probabilidades_polaridad=tuple(sorted(probas.items(), key=lambda x: -x[1])),
        emociones=((emocion, prob), ("otra", round(1 - prob, 4))),
        modelo="prueba",
        **umbrales,
    )


def test_promedio_por_clase_y_clases_ausentes():
    assert promediar_probas(
        {"negativo": 0.2, "neutro": 0.3, "positivo": 0.5},
        {"negativo": 0.4, "neutro": 0.4, "positivo": 0.2},
    ) == {"negativo": 0.3, "neutro": 0.35, "positivo": 0.35}
    assert promediar_probas({"negativo": 1.0}, {"positivo": 1.0})["neutro"] == 0.0


def test_probas_sklearn_coloca_las_tres_clases():
    assert _probas_sklearn(("negativo", "positivo"), (0.25, 0.75)) == {
        "negativo": 0.25,
        "neutro": 0.0,
        "positivo": 0.75,
    }


def test_resultado_e2_usa_la_clase_mas_probable_y_sus_umbrales():
    r = resultado_e2(
        {"negativo": 0.2, "neutro": 0.25, "positivo": 0.55},
        (("alegria", 0.9),),
        "E2 de prueba",
        {
            "confianza": 0.6,
            "segunda_evaluacion": 0.9,
            "claramente_positivo": 0.46,
            "claramente_negativo": 0.47,
        },
    )
    assert r.polaridad == "positivo"
    assert r.probabilidades_polaridad[0] == ("positivo", 0.55)
    assert r.umbral_claramente_positivo == 0.46
    assert r.umbral_claramente_negativo == 0.47
    assert r.umbral_confianza == 0.6
    assert r.umbral_segunda_evaluacion == 0.9


def test_resultado_de_produccion_conserva_los_umbrales_de_siempre():
    r = resultado("positivo", 0.8)
    assert r.umbral_claramente_negativo == UMBRAL_CLARAMENTE_NEGATIVO_POR_OMISION
    assert r.umbral_claramente_positivo == UMBRAL_CLARAMENTE_POSITIVO_POR_OMISION


def test_el_interruptor_e2_esta_apagado_por_omision(monkeypatch):
    monkeypatch.delenv("ANALIZADOR_E2", raising=False)
    assert isinstance(proto.crear_analizador(), AnalizadorPysentimiento)


def test_el_interruptor_e2_activa_el_ensamble_sin_cargarlo(monkeypatch):
    monkeypatch.setenv("ANALIZADOR_E2", "1")
    assert isinstance(proto.crear_analizador(), AnalizadorE2)


def test_confianza_y_segunda_evaluacion_respetan_el_analizador():
    inseguro = resultado("negativo", 0.55, umbral_confianza=0.5)
    assert _es_confiable(inseguro)
    assert not _es_confiable(resultado("negativo", 0.55))

    positivo = EntradaDiario("positivo", ("alegria",), "hoy fue un gran dia")
    negativo_fuerte = resultado("negativo", 0.92)
    assert _segunda_evaluacion(positivo, negativo_fuerte, consulta=False) == SEGUNDA_NEGATIVO
    negativo_suave = resultado("negativo", 0.92, umbral_segunda_evaluacion=0.95)
    assert _segunda_evaluacion(positivo, negativo_suave, consulta=False) is None


def test_serena_usa_los_umbrales_recalibrados_de_e2():
    negativo_e2 = resultado("negativo", 0.5, emocion="tristeza", umbral_claramente_negativo=0.47)
    assert claramente_negativo(negativo_e2)
    assert not claramente_negativo(
        resultado("negativo", 0.5, emocion="tristeza")
    )

    positivo_e2 = resultado("positivo", 0.46, umbral_claramente_positivo=0.46)
    assert claramente_positivo(positivo_e2)
    assert not claramente_positivo(resultado("positivo", 0.46))


# Semana 11 (revision del 4 dic): en el servidor ANALIZADOR_E2 vive en
# demo.env, que main.py carga DESPUES de importar prototipo_api. Si el
# analizador se elige al importar, E2 nunca se activa. Se elige al usarse.
class _Falso:
    def __init__(self, nombre):
        self.nombre = nombre

    def analizar(self, texto):
        return self.nombre


def test_el_analizador_se_elige_al_usarse_y_no_al_importar(monkeypatch):
    monkeypatch.delenv("ANALIZADOR_E2", raising=False)
    elegido = proto.AnalizadorSegunEntorno(
        lambda: _Falso("e2") if proto.e2_activo() else _Falso("pysentimiento")
    )
    # demo.env se carga despues de crear el objeto:
    monkeypatch.setenv("ANALIZADOR_E2", "1")
    assert elegido.analizar("hola") == "e2"
    # Una vez elegido, no cambia durante la vida del proceso.
    monkeypatch.delenv("ANALIZADOR_E2")
    assert elegido.analizar("hola") == "e2"


def test_el_analizador_del_modulo_no_se_decide_al_importar():
    assert isinstance(proto.ANALIZADOR, proto.AnalizadorSegunEntorno)
