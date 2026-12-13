"""Resumen del diario para el tutor (padre, madre o quien cuida).

Semana 5 (reunion con el asesor): como en una terapia, el terapeuta no le
cuenta a los padres lo que dijo el adolescente, sino un resumen de como va.

Semana 8 (respuestas de la Dra. Gonzalez a la consulta de la Semana 5,
preguntas 6 y 7):
  - el resumen es MENSUAL y lo recibe el tutor en su cuenta de la app;
  - dice solo cuantos dias fueron buenos, regulares y dificiles: ya no
    nombra emociones ni la tendencia;
  - no menciona palabras altisonantes. Por eso el texto del diario ya ni se
    lee para armarlo: solo la fecha y la polaridad que marco el estudiante;
  - (Semana 8) sugeria platicar desde el 60 % de dias dificiles del mes.

Semana 9 (la Dra. aclaro la pregunta 6, 17 nov): «Cuando el alumno lleve 60
dias reportando dias dificiles». Ya no es un porcentaje del mes.

Semana 11 (aclaracion del asesor, 30 nov): la regla de los 60 dias es si 3 o
mas dias registrados son dificiles dentro de los ultimos 60 dias. No se exige
que sean consecutivos; los dias buenos o regulares no borran los dificiles.

Semana 12 (la Dra. Gonzalez aclaro la regla, 12 dic): no son 60 dias seguidos
de dias malos, sino que en los ultimos 60 dias el 60 % de los dias sean malos.
El porcentaje se cuenta sobre los dias que el alumno escribio en su diario
(no sobre los 60 del calendario: casi nadie escribe a diario) y se conserva el
minimo de 3 dificiles del asesor, para que 1 dia escrito y dificil (100 %) no
avise solo al tutor.

Cada frase sale de una plantilla, no de un modelo, asi que no inventa nada.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Mapping, Sequence

from .emociones_catalogo import POLARIDAD_NEGATIVA, POLARIDAD_NEUTRA, POLARIDAD_POSITIVA

DIAS_VENTANA_PARA_PLATICAR = 60
PORCENTAJE_DIFICILES_PARA_PLATICAR = 60
DIAS_DIFICILES_PARA_PLATICAR = 3

_MESES = (
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
)


@dataclass(frozen=True)
class DiaDiario:
    fecha: date
    polaridad: str
    emociones: tuple[str, ...] = ()


def dia_de_fila(fila: Mapping[str, object]) -> DiaDiario:
    """Una entrada del diario sin su texto."""
    return DiaDiario(
        fecha=fila["fecha"],  # type: ignore[arg-type]
        polaridad=str(fila["polaridad"]),
        emociones=tuple(str(e) for e in (fila.get("emociones") or ())),  # type: ignore[union-attr]
    )


@dataclass(frozen=True)
class ResumenTutor:
    texto: str
    dias_con_registro: int
    positivos: int
    neutros: int
    dificiles: int


def mes_anterior(hoy: date) -> tuple[int, int]:
    """El ultimo mes completo: el que se entrega al tutor."""
    return (hoy.year - 1, 12) if hoy.month == 1 else (hoy.year, hoy.month - 1)


def nombre_mes(anio: int, mes: int) -> str:
    return f"{_MESES[mes - 1]} de {anio}"


def _plural(n: int, singular: str, plural: str) -> str:
    return f"{n} {singular if n == 1 else plural}"


def _fechas_en_ventana(
    historial: Sequence[DiaDiario],
    hasta: date,
    ventana: int,
    solo_dificiles: bool,
) -> set[date]:
    inicio = hasta - timedelta(days=ventana - 1)
    return {
        d.fecha
        for d in historial
        if inicio <= d.fecha <= hasta and (not solo_dificiles or d.polaridad == POLARIDAD_NEGATIVA)
    }


def dias_dificiles_en_ventana(
    historial: Sequence[DiaDiario],
    hasta: date,
    ventana: int = DIAS_VENTANA_PARA_PLATICAR,
) -> int:
    """Dias distintos con polaridad negativa dentro de los ultimos `ventana`
    dias, contados hasta `hasta`."""
    return len(_fechas_en_ventana(historial, hasta, ventana, solo_dificiles=True))


def dias_registrados_en_ventana(
    historial: Sequence[DiaDiario],
    hasta: date,
    ventana: int = DIAS_VENTANA_PARA_PLATICAR,
) -> int:
    """Dias distintos con cualquier entrada del diario dentro de la ventana."""
    return len(_fechas_en_ventana(historial, hasta, ventana, solo_dificiles=False))


def sugiere_platicar(dificiles: int, registrados: int) -> bool:
    """Regla de la Dra. (Semana 12): el 60 % o mas de los dias escritos en la
    ventana son dificiles, con al menos 3 dificiles. Cuenta con enteros para
    que el 60 % justo (3 de 5) no dependa del redondeo."""
    if dificiles < DIAS_DIFICILES_PARA_PLATICAR:
        return False
    return dificiles * 100 >= PORCENTAJE_DIFICILES_PARA_PLATICAR * registrados


def fin_de_mes(anio: int, mes: int) -> date:
    siguiente = date(anio + 1, 1, 1) if mes == 12 else date(anio, mes + 1, 1)
    return siguiente - timedelta(days=1)


def resumir_diario(
    dias: Sequence[DiaDiario],
    nombre: str = "su hijo o hija",
    periodo: str = "este mes",
    dificiles_en_ventana: int = 0,
    registrados_en_ventana: int = 0,
) -> ResumenTutor:
    """`periodo` completa la frase «En {periodo} ...», por ejemplo
    «octubre de 2026». `dificiles_en_ventana` y `registrados_en_ventana`
    salen de dias_dificiles_en_ventana() y dias_registrados_en_ventana() con
    el historial hasta el fin del mes."""
    registrados_en_ventana = max(registrados_en_ventana, dificiles_en_ventana)
    conteo = Counter(d.polaridad for d in dias)
    pos, neu, neg = conteo[POLARIDAD_POSITIVA], conteo[POLARIDAD_NEUTRA], conteo[POLARIDAD_NEGATIVA]
    total = len(dias)
    if total == 0:
        texto = (
            f"En {periodo} {nombre} no escribió en su diario. No es una mala señal por sí misma; "
            "si quiere, pregúntele cómo le ha ido, sin presionar."
        )
        return ResumenTutor(texto, 0, 0, 0, 0)

    frases = [
        f"En {periodo} {nombre} escribió en su diario {_plural(total, 'día', 'días')}: "
        f"{_plural(pos, 'bueno', 'buenos')}, {_plural(neu, 'regular', 'regulares')} y "
        f"{_plural(neg, 'difícil', 'difíciles')}.",
    ]
    if sugiere_platicar(dificiles_en_ventana, registrados_en_ventana):
        frases.append(
            f"En los últimos {DIAS_VENTANA_PARA_PLATICAR} días, {nombre} escribió en su diario "
            f"{_plural(registrados_en_ventana, 'día', 'días')} y {dificiles_en_ventana} "
            f"{'fue difícil' if dificiles_en_ventana == 1 else 'fueron difíciles'}. "
            "Le sugerimos buscar un momento tranquilo para platicar y escuchar sin juzgar."
        )
    frases.append("Este resumen no incluye lo que escribió: solo cómo dijo sentirse.")
    return ResumenTutor(" ".join(frases), total, pos, neu, neg)
