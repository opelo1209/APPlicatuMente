"""Resumen del diario para el tutor.

Semana 5 (asesor): como en terapia, los papas reciben un resumen de como va
el estudiante, no lo que escribio.

Semana 8 (pregunta 6 de la Dra. Gonzalez): el resumen es MENSUAL, dice solo
cuantos dias fueron buenos, regulares y dificiles (sin emociones), no
menciona palabras altisonantes, y lo recibe el tutor en su cuenta de la app.
El texto del diario ya ni se lee para armarlo.

Las pruebas del endpoint necesitan PostgreSQL (igual que las de alertas).
"""
import json
from datetime import date

import pytest

import app.main as main_mod
from app import resumen_tutor as rt
from app.resumen_tutor import (
    DIAS_DIFICILES_PARA_PLATICAR,
    DIAS_VENTANA_PARA_PLATICAR,
    PORCENTAJE_DIFICILES_PARA_PLATICAR,
    DiaDiario,
    dias_dificiles_en_ventana,
    dias_registrados_en_ventana,
    sugiere_platicar,
    fin_de_mes,
    dia_de_fila,
    mes_anterior,
    nombre_mes,
    resumir_diario,
)
from tests.test_alertas_atendidas_s5 import _crear_usuario, _token, admin, cliente  # noqa: F401


def dia(n, polaridad, emociones=()):
    return DiaDiario(date(2026, 10, n), polaridad, tuple(emociones))


# ------------------------------ resumen ------------------------------------


def test_cuenta_los_dias_del_mes():
    r = resumir_diario([dia(3, "positivo"), dia(12, "neutro"), dia(20, "negativo")], "Luis", "octubre de 2026")
    assert r.texto.startswith("En octubre de 2026 Luis escribió en su diario 3 días: 1 bueno, 1 regular y 1 difícil.")
    assert (r.dias_con_registro, r.positivos, r.neutros, r.dificiles) == (3, 1, 1, 1)


def test_no_nombra_emociones_ni_palabras_altisonantes():
    r = resumir_diario([dia(1, "negativo", ["tristeza", "enojo"]), dia(2, "negativo", ["miedo"])], "Ana", "octubre")
    for palabra in ("tristeza", "enojo", "miedo", "altisonantes"):
        assert palabra not in r.texto.lower()
    assert not hasattr(rt, "contar_altisonantes")


def test_de_la_fila_no_queda_el_texto():
    d = dia_de_fila({"fecha": date(2026, 10, 1), "polaridad": "negativo", "emociones": ["enojo"],
                     "texto": "el pinche examen"})
    assert not hasattr(d, "texto") and not hasattr(d, "altisonantes")


# Semana 11: el asesor aclaró que la regla de los 60 días es si 3 o más días
# registrados son difíciles dentro de esos 60 días, sin exigir que sean
# consecutivos.


def _d(fecha, polaridad):
    return DiaDiario(fecha, polaridad)


# Semana 12 (la Dra. González, 12 dic): no son 60 días seguidos, sino que en
# los últimos 60 días el 60 % de los días sean malos. Se cuenta sobre los días
# que el alumno escribió en su diario, con un mínimo de 3 difíciles (el piso
# que dio el asesor el 30 nov) para que un solo día escrito no avise al tutor.


def test_la_regla_de_la_dra_es_el_60_por_ciento_de_los_dias_escritos():
    assert DIAS_VENTANA_PARA_PLATICAR == 60
    assert PORCENTAJE_DIFICILES_PARA_PLATICAR == 60
    assert DIAS_DIFICILES_PARA_PLATICAR == 3


@pytest.mark.parametrize(
    "dificiles, registrados, esperado",
    [
        (3, 5, True),     # 60 % justo
        (6, 10, True),
        (36, 60, True),   # todos los días escritos, 60 %
        (5, 5, True),
        (5, 9, False),    # 55 %
        (3, 6, False),    # 50 %
        (10, 30, False),  # muchos difíciles, pero pocos respecto a lo escrito
        (2, 2, False),    # 100 %, pero menos de 3 difíciles
        (1, 1, False),
        (0, 0, False),
    ],
)
def test_sugiere_platicar_con_60_por_ciento_y_minimo_tres(dificiles, registrados, esperado):
    assert sugiere_platicar(dificiles, registrados) is esperado


def test_tres_de_cinco_dias_escritos_sugieren_platicar():
    mes = [dia(5, "negativo"), dia(20, "negativo"), dia(28, "negativo"), dia(29, "positivo")]
    r = resumir_diario(mes, "Ana", "octubre de 2026", dificiles_en_ventana=3, registrados_en_ventana=5)
    assert "En los últimos 60 días, Ana escribió en su diario 5 días y 3 fueron difíciles." in r.texto
    assert "platicar" in r.texto


def test_tres_dificiles_entre_muchos_dias_buenos_no_sugieren_platicar():
    mes = [dia(5, "negativo"), dia(20, "negativo"), dia(28, "negativo"), dia(29, "positivo")]
    r = resumir_diario(mes, "Ana", "octubre de 2026", dificiles_en_ventana=3, registrados_en_ventana=20)
    assert "platicar" not in r.texto
    assert "últimos 60 días" not in r.texto


def test_los_registrados_nunca_son_menos_que_los_dificiles():
    # Si alguien solo pasa los difíciles, se cuentan también como escritos.
    mes = [dia(5, "negativo"), dia(20, "negativo"), dia(28, "negativo")]
    r = resumir_diario(mes, "Ana", "octubre de 2026", dificiles_en_ventana=3)
    assert "escribió en su diario 3 días y 3 fueron difíciles" in r.texto


def test_un_mes_con_dos_dificiles_no_basta_para_sugerir_platicar():
    dos_de_cinco = [dia(1, "negativo"), dia(2, "negativo"), dia(3, "positivo"), dia(4, "positivo"), dia(5, "neutro")]
    assert "platicar" not in resumir_diario(dos_de_cinco, "Ana", "octubre").texto


def test_la_ventana_cuenta_dias_del_mes_anterior_y_no_los_posteriores():
    fin = date(2026, 10, 31)
    historial = [
        _d(date(2026, 9, 1), "negativo"),
        _d(date(2026, 9, 2), "negativo"),
        _d(date(2026, 10, 30), "negativo"),
        _d(date(2026, 11, 1), "negativo"),
    ]
    assert dias_dificiles_en_ventana(historial, fin) == 2
    assert dias_dificiles_en_ventana([*historial, _d(date(2026, 9, 3), "negativo")], fin) == 3


def test_un_dia_bueno_o_regular_no_borra_los_dificiles_de_la_ventana():
    fin = date(2026, 10, 31)
    historial = [
        _d(date(2026, 9, 11), "negativo"),
        _d(date(2026, 9, 12), "positivo"),
        _d(date(2026, 10, 25), "neutro"),
        _d(date(2026, 10, 26), "negativo"),
    ]
    assert dias_dificiles_en_ventana(historial, fin) == 2


def test_la_ventana_no_mira_despues_del_mes_resumido():
    assert dias_dificiles_en_ventana([], date(2026, 10, 31)) == 0
    assert dias_dificiles_en_ventana([_d(date(2026, 11, 2), "negativo")], date(2026, 10, 31)) == 0


def test_los_dias_repetidos_cuentan_una_sola_vez():
    fin = date(2026, 10, 31)
    historial = [_d(date(2026, 10, 20), "negativo"), _d(date(2026, 10, 20), "negativo")]
    assert dias_dificiles_en_ventana(historial, fin) == 1


def test_los_registrados_cuentan_cualquier_polaridad_una_vez_por_dia_y_solo_en_la_ventana():
    fin = date(2026, 10, 31)
    historial = [
        _d(date(2026, 9, 1), "positivo"),   # 61 días antes: fuera
        _d(date(2026, 9, 2), "neutro"),
        _d(date(2026, 9, 2), "negativo"),   # mismo día: cuenta una vez
        _d(date(2026, 10, 15), "positivo"),
        _d(date(2026, 10, 31), "negativo"),
        _d(date(2026, 11, 1), "negativo"),  # después del mes: fuera
    ]
    assert dias_registrados_en_ventana(historial, fin) == 3
    assert dias_registrados_en_ventana([], fin) == 0


def test_fin_de_mes_en_diciembre_y_febrero():
    assert fin_de_mes(2026, 12) == date(2026, 12, 31)
    assert fin_de_mes(2028, 2) == date(2028, 2, 29)


def test_sin_entradas_no_alarma():
    r = resumir_diario([], "Ana", "octubre de 2026")
    assert r.dias_con_registro == 0
    assert "no escribió" in r.texto
    assert "No es una mala señal" in r.texto


def test_aclara_que_no_incluye_lo_que_escribio():
    assert "no incluye lo que escribió" in resumir_diario([dia(1, "neutro")], "Ana", "octubre").texto


# ------------------------------ meses --------------------------------------


@pytest.mark.parametrize(
    "hoy, esperado",
    [(date(2026, 11, 12), (2026, 10)), (date(2026, 1, 3), (2025, 12)), (date(2026, 3, 31), (2026, 2))],
)
def test_mes_anterior(hoy, esperado):
    assert mes_anterior(hoy) == esperado


def test_nombre_del_mes():
    assert nombre_mes(2026, 10) == "octubre de 2026"


# ------------------------------ endpoints ----------------------------------


@pytest.fixture()
def estudiante_con_diario(cliente):  # noqa: F811
    """Un estudiante con tres dias del mes pasado y uno de este mes."""
    nombre = _crear_usuario("usuarios_estudiantes", "est_s8")
    with main_mod.db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id_usuario FROM usuarios_estudiantes WHERE nombre_usuario = %s", (nombre,))
            id_usuario = cur.fetchone()["id_usuario"]
            for fecha_sql, polaridad, texto in (
                ("date_trunc('month', CURRENT_DATE) - INTERVAL '3 days'", "negativo", "odio al pinche profe"),
                ("date_trunc('month', CURRENT_DATE) - INTERVAL '2 days'", "negativo", "otra vez mal"),
                ("date_trunc('month', CURRENT_DATE) - INTERVAL '1 day'", "neutro", "normal"),
                ("CURRENT_DATE", "positivo", "de este mes"),
            ):
                cur.execute(
                    f"""
                    INSERT INTO diario_entradas (id_estudiante, fecha, polaridad, emociones, texto, resultado, accion)
                    VALUES (%s, ({fecha_sql})::date, %s, %s, %s, '{{}}', 'normal')
                    """,
                    (id_usuario, polaridad, json.dumps(["enojo"]), texto),
                )
        conn.commit()
    yield {"id": id_usuario, "nombre": nombre}
    with main_mod.db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM usuarios_estudiantes WHERE id_usuario = %s", (id_usuario,))
        conn.commit()


def _vincular(id_padre, id_estudiante):
    with main_mod.db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("INSERT INTO padre_estudiante (id_padre, id_estudiante) VALUES (%s, %s)", (id_padre, id_estudiante))
        conn.commit()


def _id_padre(nombre):
    with main_mod.db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id_usuario FROM usuarios_padres WHERE nombre_usuario = %s", (nombre,))
            return cur.fetchone()["id_usuario"]


def test_el_administrador_ve_el_mes_pasado_sin_el_texto(cliente, admin, estudiante_con_diario):  # noqa: F811
    r = cliente.get(f"/admin/resumen-tutor/{estudiante_con_diario['id']}", headers=admin)
    assert r.status_code == 200, r.text
    cuerpo = r.json()
    assert (cuerpo["dias_con_registro"], cuerpo["dificiles"]) == (3, 2)
    texto = json.dumps(cuerpo, ensure_ascii=False)
    for palabra in ("pinche", "profe", "enojo", "altisonantes"):
        assert palabra not in texto


def test_el_tutor_vinculado_recibe_el_resumen_mensual(cliente, estudiante_con_diario):  # noqa: F811
    padre = _crear_usuario("usuarios_padres", "tutor_s8")
    _vincular(_id_padre(padre), estudiante_con_diario["id"])
    try:
        r = cliente.get("/users/padres/resumen-mensual", headers=_token(cliente, padre))
        assert r.status_code == 200, r.text
        cuerpo = r.json()
        assert len(cuerpo["resumenes"]) == 1
        resumen = cuerpo["resumenes"][0]
        assert resumen["dias_con_registro"] == 3  # el día de este mes no cuenta
        assert "2 difíciles" in resumen["texto"]
        # Semana 9: 2 de 3 días difíciles ya no basta; el último fue regular.
        assert "platicar" not in resumen["texto"]
        assert "pinche" not in json.dumps(cuerpo, ensure_ascii=False)
    finally:
        with main_mod.db_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM usuarios_padres WHERE nombre_usuario = %s", (padre,))
            conn.commit()


def test_el_tutor_no_ve_estudiantes_que_no_son_suyos(cliente, estudiante_con_diario):  # noqa: F811
    padre = _crear_usuario("usuarios_padres", "tutor_s8")
    try:
        r = cliente.get("/users/padres/resumen-mensual", headers=_token(cliente, padre))
        assert r.status_code == 200
        assert r.json()["resumenes"] == []
    finally:
        with main_mod.db_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM usuarios_padres WHERE nombre_usuario = %s", (padre,))
            conn.commit()


@pytest.mark.parametrize("mes", ["2026-13", "abc", "1999-01", "2999-01"])
def test_un_mes_invalido_o_fuera_de_rango_se_rechaza(cliente, mes):  # noqa: F811
    padre = _crear_usuario("usuarios_padres", "tutor_s8")
    try:
        r = cliente.get(f"/users/padres/resumen-mensual?mes={mes}", headers=_token(cliente, padre))
        assert r.status_code == 422
    finally:
        with main_mod.db_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM usuarios_padres WHERE nombre_usuario = %s", (padre,))
            conn.commit()


def test_solo_los_tutores_piden_el_resumen_mensual(cliente):  # noqa: F811
    estudiante = _token(cliente, _crear_usuario("usuarios_estudiantes", "est_s8"))
    assert cliente.get("/users/padres/resumen-mensual", headers=estudiante).status_code == 403


def test_un_estudiante_no_puede_pedir_el_resumen_del_admin(cliente):  # noqa: F811
    estudiante = _token(cliente, _crear_usuario("usuarios_estudiantes", "est_s5"))
    assert cliente.get("/admin/resumen-tutor/1", headers=estudiante).status_code == 403


def test_estudiante_inexistente(cliente, admin):  # noqa: F811
    assert cliente.get("/admin/resumen-tutor/999999999", headers=admin).status_code == 404


def test_el_tutor_recibe_la_sugerencia_con_tres_dificiles_en_la_ventana(cliente):  # noqa: F811
    # Semana 11: tres días difíciles dentro de los últimos 60 días, aunque no
    # sean consecutivos y dos caigan fuera del mes resumido.
    estudiante = _crear_usuario("usuarios_estudiantes", "est_s9")
    padre = _crear_usuario("usuarios_padres", "tutor_s9")
    with main_mod.db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id_usuario FROM usuarios_estudiantes WHERE nombre_usuario = %s", (estudiante,))
            id_estudiante = cur.fetchone()["id_usuario"]
            for dias_antes in (70, 40, 20, 5):
                cur.execute(
                    """
                    INSERT INTO diario_entradas (id_estudiante, fecha, polaridad, emociones, texto, resultado, accion)
                    VALUES (%s, (date_trunc('month', CURRENT_DATE) - make_interval(days => %s))::date,
                            'negativo', '[]', 'triste', '{}', 'normal')
                    """,
                    (id_estudiante, dias_antes),
                )
        conn.commit()
    _vincular(_id_padre(padre), id_estudiante)
    try:
        r = cliente.get("/users/padres/resumen-mensual", headers=_token(cliente, padre))
        assert r.status_code == 200, r.text
        resumen = r.json()["resumenes"][0]
        assert resumen["dias_con_registro"] == 2  # dos caen en el mes pasado
        assert "En los últimos 60 días" in resumen["texto"]
        assert "escribió en su diario 3 días y 3 fueron difíciles" in resumen["texto"]
        assert "platicar" in resumen["texto"]
        assert "triste" not in resumen["texto"]
    finally:
        with main_mod.db_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM usuarios_padres WHERE nombre_usuario = %s", (padre,))
                cur.execute("DELETE FROM diario_entradas WHERE id_estudiante = %s", (id_estudiante,))
                cur.execute("DELETE FROM usuarios_estudiantes WHERE id_usuario = %s", (id_estudiante,))
            conn.commit()


def test_el_tutor_no_recibe_la_sugerencia_si_los_dificiles_son_menos_del_60_por_ciento(cliente):  # noqa: F811
    # Semana 12 (Dra.): 3 difíciles de 6 días escritos en la ventana son el
    # 50 %; no llega al 60 %, así que no se sugiere platicar.
    estudiante = _crear_usuario("usuarios_estudiantes", "est_s12")
    padre = _crear_usuario("usuarios_padres", "tutor_s12")
    with main_mod.db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id_usuario FROM usuarios_estudiantes WHERE nombre_usuario = %s", (estudiante,))
            id_estudiante = cur.fetchone()["id_usuario"]
            for dias_antes, polaridad in ((40, "negativo"), (30, "positivo"), (20, "negativo"),
                                          (15, "positivo"), (5, "negativo"), (3, "neutro")):
                cur.execute(
                    """
                    INSERT INTO diario_entradas (id_estudiante, fecha, polaridad, emociones, texto, resultado, accion)
                    VALUES (%s, (date_trunc('month', CURRENT_DATE) - make_interval(days => %s))::date,
                            %s, '[]', 'texto', '{}', 'normal')
                    """,
                    (id_estudiante, dias_antes, polaridad),
                )
        conn.commit()
    _vincular(_id_padre(padre), id_estudiante)
    try:
        r = cliente.get("/users/padres/resumen-mensual", headers=_token(cliente, padre))
        assert r.status_code == 200, r.text
        texto = r.json()["resumenes"][0]["texto"]
        assert "platicar" not in texto
        assert "últimos 60 días" not in texto
    finally:
        with main_mod.db_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM usuarios_padres WHERE nombre_usuario = %s", (padre,))
                cur.execute("DELETE FROM diario_entradas WHERE id_estudiante = %s", (id_estudiante,))
                cur.execute("DELETE FROM usuarios_estudiantes WHERE id_usuario = %s", (id_estudiante,))
            conn.commit()
