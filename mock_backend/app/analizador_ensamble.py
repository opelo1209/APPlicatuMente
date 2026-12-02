"""Analizador E2: ensamble RoBERTuito secuencial + SBERT (Semana 11).

El ensamble promedia las probabilidades de dos modelos:

  - RoBERTuito afinado con el corpus clinico (checkpoint final de la S10);
  - regresion logistica sobre embeddings SBERT mpnet, entrenada con el mismo
    corpus.

Se deja detras de un interruptor (``ANALIZADOR_E2=1``) y apagado por omision.
Los artefactos viven fuera del repositorio, en una carpeta privada con
``manifest.json`` (ver ``entrenamiento/exportar_servicio_e2.py``).

Las reglas de la app (diario y Serena) usan umbrales por analizador. El
ensamble trae los suyos en el manifiesto, recalibrados en la S10: celebrar
con ``P(positivo) >= 0.46`` y marcar claramente negativo con
``P(negativo) >= 0.47``. El umbral de confianza general y el de la segunda
evaluacion del diario se conservan en 0.6 y 0.9.
"""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path
from typing import Mapping, Sequence

from .analizador_sentimiento import (
    MAX_CARACTERES,
    UMBRAL_CLARAMENTE_NEGATIVO_POR_OMISION,
    UMBRAL_CLARAMENTE_POSITIVO_POR_OMISION,
    UMBRAL_CONFIANZA_POR_OMISION,
    UMBRAL_SEGUNDA_EVALUACION_POR_OMISION,
    AnalizadorNoDisponible,
    ResultadoSentimiento,
    _EMOCION,
    _POLARIDAD,
    _ordenar,
)
from .emociones_catalogo import POLARIDAD_NEGATIVA, POLARIDAD_NEUTRA, POLARIDAD_POSITIVA

CLASES = (POLARIDAD_NEGATIVA, POLARIDAD_NEUTRA, POLARIDAD_POSITIVA)
MANIFIESTO = "manifest.json"
DIRECTORIO_POR_OMISION = "~/modelos_s10/ensamble_e2"
MAX_TOKENS = 128


def promediar_probas(
    robertuito: Mapping[str, float], sbert: Mapping[str, float]
) -> dict[str, float]:
    """Promedio por clase, igual que E2 en evaluacion_robusta.py."""
    return {clase: round((float(robertuito.get(clase, 0.0)) + float(sbert.get(clase, 0.0))) / 2, 4)
            for clase in CLASES}


def _probas_sklearn(clases: Sequence[object], fila: Sequence[float]) -> dict[str, float]:
    """Convierte una fila de ``predict_proba`` a las tres clases canonicas."""
    probas = {clase: 0.0 for clase in CLASES}
    for clase, probabilidad in zip(clases, fila):
        if str(clase) in probas:
            probas[str(clase)] = float(probabilidad)
    return probas


def resultado_e2(
    probas: Mapping[str, float],
    emociones: tuple[tuple[str, float], ...],
    modelo: str,
    umbrales: Mapping[str, float] | None = None,
) -> ResultadoSentimiento:
    """Resultado con la polaridad mas probable y los umbrales del ensamble."""
    umbrales = umbrales or {}
    polaridad = max(CLASES, key=lambda clase: float(probas.get(clase, 0.0)))
    pares = tuple(sorted(((clase, round(float(probas.get(clase, 0.0)), 4)) for clase in CLASES),
                         key=lambda par: par[1], reverse=True))
    return ResultadoSentimiento(
        polaridad=polaridad,
        probabilidades_polaridad=pares,
        emociones=emociones,
        modelo=modelo,
        umbral_confianza=float(umbrales.get("confianza", UMBRAL_CONFIANZA_POR_OMISION)),
        umbral_segunda_evaluacion=float(
            umbrales.get("segunda_evaluacion", UMBRAL_SEGUNDA_EVALUACION_POR_OMISION)
        ),
        umbral_claramente_negativo=float(
            umbrales.get("claramente_negativo", UMBRAL_CLARAMENTE_NEGATIVO_POR_OMISION)
        ),
        umbral_claramente_positivo=float(
            umbrales.get("claramente_positivo", UMBRAL_CLARAMENTE_POSITIVO_POR_OMISION)
        ),
    )


class AnalizadorE2:
    """Carga los artefactos la primera vez que se usan (carga diferida)."""

    def __init__(self, directorio: str | Path | None = None) -> None:
        ruta = directorio or os.getenv("ANALIZADOR_E2_DIR", DIRECTORIO_POR_OMISION)
        self.directorio = Path(os.path.expanduser(str(ruta)))
        self._tokenizador = None
        self._robertuito = None
        self._codificador = None
        self._clasificador = None
        self._emocion = None
        self._manifiesto: dict[str, object] = {}
        self._cerrojo = threading.Lock()

    @property
    def modelo(self) -> str:
        return str(self._manifiesto.get("modelo", "E2: RoBERTuito + SBERT"))

    def _ruta(self, relativa: str) -> Path:
        return self.directorio / relativa

    def _cargar(self) -> None:
        if self._robertuito is not None:
            return
        with self._cerrojo:
            if self._robertuito is not None:
                return
            try:
                manifiesto = json.loads(self._ruta(MANIFIESTO).read_text(encoding="utf-8"))
                robertuito = self._ruta(str(manifiesto["robertuito"]["ruta"]))
                sbert = self._ruta(str(manifiesto["sbert"]["clasificador"]))
                codificador = str(manifiesto["sbert"]["codificador"])

                import torch
                from joblib import load
                from pysentimiento import create_analyzer
                from sentence_transformers import SentenceTransformer
                from transformers import AutoModelForSequenceClassification, AutoTokenizer

                torch.set_num_threads(int(os.getenv("ANALIZADOR_HILOS", "2")))
                self._tokenizador = AutoTokenizer.from_pretrained(robertuito)
                self._robertuito = AutoModelForSequenceClassification.from_pretrained(robertuito).eval()
                self._codificador = SentenceTransformer(codificador, device="cpu")
                self._clasificador = load(sbert)
                self._emocion = create_analyzer(task="emotion", lang="es")
                self._manifiesto = manifiesto
            except Exception as exc:  # archivos, dependencias o carga
                raise AnalizadorNoDisponible(f"no se pudo cargar E2: {exc}") from exc

    def _probas_robertuito(self, texto: str) -> dict[str, float]:
        import torch
        from pysentimiento.preprocessing import preprocess_tweet

        preparado = preprocess_tweet(texto, lang="es")
        entrada = self._tokenizador(  # type: ignore[misc]
            [preparado], padding=True, truncation=True, max_length=MAX_TOKENS, return_tensors="pt"
        )
        with torch.no_grad():
            probabilidades = torch.softmax(self._robertuito(**entrada).logits, dim=-1)[0]  # type: ignore[misc]
        etiquetas = self._robertuito.config.id2label  # type: ignore[union-attr]
        return {
            _POLARIDAD[str(etiquetas[i])]: float(probabilidad)
            for i, probabilidad in enumerate(probabilidades)
            if i in etiquetas and str(etiquetas[i]) in _POLARIDAD
        }

    def _probas_sbert(self, texto: str) -> dict[str, float]:
        vector = self._codificador.encode(  # type: ignore[union-attr]
            [texto], batch_size=1, normalize_embeddings=True, show_progress_bar=False
        )
        fila = self._clasificador.predict_proba(vector)[0]  # type: ignore[union-attr]
        return _probas_sklearn(self._clasificador.classes_, fila)  # type: ignore[union-attr]

    def analizar(self, texto: str) -> ResultadoSentimiento:
        texto = (texto or "").strip()
        if not texto:
            raise ValueError("no hay texto que analizar")
        self._cargar()
        texto = texto[:MAX_CARACTERES]
        probas = promediar_probas(self._probas_robertuito(texto), self._probas_sbert(texto))
        emocion = self._emocion.predict(texto)  # type: ignore[union-attr]
        umbrales = dict(self._manifiesto.get("umbrales", {}))  # type: ignore[arg-type]
        return resultado_e2(probas, _ordenar(emocion.probas, _EMOCION), self.modelo, umbrales)
