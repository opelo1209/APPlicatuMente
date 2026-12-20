"""El monitoreo del administrador usa los niveles de Columbia (17 dic).

Antes la app clasificaba el cuestionario de riesgo por la suma de puntos
(>= 20 «Riesgo alto», >= 10 «Seguimiento», >= 5 «Síntomas leves»). Un
estudiante que solo contestaba «sí» a detalles_plan sumaba 1 punto y salía en
verde, «Sin indicadores altos», aunque su nivel es urgente. Ahora el servidor
manda nivel_atencion (el mismo que decide las alertas a padres) y la app lo
muestra.

Estas pruebas no usan la base: el router recibe la conexión como parámetro.
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.rutas_admin import con_nivel_atencion, crear_router_admin


def _cssrs(*si: str) -> dict[str, Any]:
    ids = (
        "desear_muerto",
        "idea_suicidarse",
        "como_lo_haria",
        "intencion_llevarlo",
        "detalles_plan",
    )
    return {
        "bloque": "CSSRS",
        "puntuacion_total": len(si),
        "reactivos": [
            {"id": i, "numero": n, "respuesta_valor": 1 if i in si else 0}
            for n, i in enumerate(ids, start=1)
        ],
    }


def _phq9(total: int) -> dict[str, Any]:
    return {"bloque": "PHQ9", "puntuacion_total": total, "reactivos": []}


def _fila(tipo: str, *bloques: dict[str, Any]) -> dict[str, Any]:
    return {
        "id_sesion": 1,
        "tipo_cuestionario": tipo,
        "respuestas": {"bloques": list(bloques)},
    }


def test_solo_plan_es_urgente_aunque_sume_un_punto():
    fila = _fila("suicidio", _phq9(0), _cssrs("detalles_plan"))
    assert con_nivel_atencion(fila)["nivel_atencion"] == "urgente"


def test_intencion_es_comunitario():
    fila = _fila("suicidio", _phq9(0), _cssrs("intencion_llevarlo"))
    assert con_nivel_atencion(fila)["nivel_atencion"] == "comunitario"


def test_phq9_alto_sin_columbia_sube_a_comunitario():
    fila = _fila("suicidio", _phq9(12), _cssrs())
    assert con_nivel_atencion(fila)["nivel_atencion"] == "comunitario"


def test_ideacion_es_seguimiento_y_sin_si_es_sin_riesgo():
    assert con_nivel_atencion(_fila("suicidio", _cssrs("desear_muerto")))[
        "nivel_atencion"
    ] == "seguimiento"
    assert con_nivel_atencion(_fila("suicidio", _phq9(3), _cssrs()))[
        "nivel_atencion"
    ] == "sin_riesgo"


def test_otros_modulos_no_llevan_nivel():
    fila = _fila("ansiedad", {"bloque": "GAD7", "puntuacion_total": 15})
    assert "nivel_atencion" not in con_nivel_atencion(fila)


def test_respuestas_que_no_son_objeto_no_rompen():
    fila = {"tipo_cuestionario": "suicidio", "respuestas": None}
    assert con_nivel_atencion(fila)["nivel_atencion"] == "sin_riesgo"


def test_no_modifica_la_fila_original():
    fila = _fila("suicidio", _cssrs("detalles_plan"))
    nueva = con_nivel_atencion(fila)
    assert "nivel_atencion" not in fila
    assert nueva is not fila


class _Cursor:
    def __init__(self, filas_por_perfil: dict[str, list[dict[str, Any]]]):
        self._filas = filas_por_perfil
        self._actual: list[dict[str, Any]] = []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, _sql: str, params: tuple[Any, ...]) -> None:
        self._actual = self._filas.get(params[0], [])

    def fetchall(self) -> list[dict[str, Any]]:
        return self._actual


def _cliente(filas_por_perfil: dict[str, list[dict[str, Any]]], perfil: str):
    class _Conexion:
        def cursor(self):
            return _Cursor(filas_por_perfil)

    @contextmanager
    def db_conn():
        yield _Conexion()

    def usuario_actual() -> dict[str, Any]:
        return {"perfil_tipo": perfil}

    app = FastAPI()
    app.include_router(crear_router_admin(db_conn, usuario_actual))
    return TestClient(app)


def _fila_bd(tipo: str, *bloques: dict[str, Any]) -> dict[str, Any]:
    return {
        **_fila(tipo, *bloques),
        "id_usuario": 7,
        "perfil_tipo": "estudiante",
        "completado": True,
        "fecha_registro": datetime(2026, 12, 17, 10, 0),
        "nombre_usuario": "est",
        "correo": "est@demo.local",
        "nombres": "Est",
        "apellido_paterno": "Demo",
        "apellido_materno": None,
    }


def test_endpoint_manda_el_nivel_de_cada_respuesta():
    filas = {
        "estudiante": [
            _fila_bd("suicidio", _phq9(0), _cssrs("detalles_plan")),
            _fila_bd("ansiedad", {"bloque": "GAD7", "puntuacion_total": 4}),
        ],
        "padre": [],
    }
    r = _cliente(filas, "administrador").get("/admin/monitoreo")
    assert r.status_code == 200
    estudiantes = r.json()["estudiantes"]
    assert estudiantes[0]["nivel_atencion"] == "urgente"
    assert "nivel_atencion" not in estudiantes[1]


def test_endpoint_sigue_cerrado_a_quien_no_es_administrador():
    r = _cliente({}, "estudiante").get("/admin/monitoreo")
    assert r.status_code == 403
