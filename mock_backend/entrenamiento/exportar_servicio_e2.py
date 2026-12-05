"""Exporta los artefactos privados que sirve el analizador E2 (Semana 11).

Entrena la regresion logistica sobre embeddings SBERT (mpnet) con el corpus
clinico etiquetado, copia el checkpoint final de RoBERTuito y escribe un
``manifest.json`` que lee ``app/analizador_ensamble.py``.

El directorio de salida debe ser privado (700) y los archivos 600. No se sube
al repositorio ni a Drive.

Uso, desde ``mock_backend`` con el entorno de entrenamiento:

  python -m entrenamiento.exportar_servicio_e2 \\
      --conjunto ~/datos_privados_redcap/conjunto_s10_en.jsonl \\
      --robertuito ~/datos_privados_redcap/checkpoint_s10_final \\
      --salida ~/modelos_s10/ensamble_e2
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from .datos import cargar_conjunto, escribir_privado
from .experimentos_s10 import MODELO_EMBEDDINGS, SbertLogistica

UMBRALES = {
    "confianza": 0.6,
    "segunda_evaluacion": 0.9,
    "claramente_positivo": 0.46,
    "claramente_negativo": 0.47,
}


def _sha256(ruta: Path) -> str:
    digest = hashlib.sha256()
    with ruta.open("rb") as archivo:
        for bloque in iter(lambda: archivo.read(1024 * 1024), b""):
            digest.update(bloque)
    return digest.hexdigest()


def _chmod_privado(ruta: Path) -> None:
    for actual in (ruta, *ruta.rglob("*")):
        os.chmod(actual, 0o700 if actual.is_dir() else 0o600)


def _guardar_joblib(modelo, ruta: Path) -> None:
    from joblib import dump

    descriptor, temporal = tempfile.mkstemp(prefix=".sbert-", dir=ruta.parent)
    os.close(descriptor)
    try:
        with open(temporal, "wb") as archivo:
            dump(modelo, archivo, compress=3)
        os.chmod(temporal, 0o600)
        os.replace(temporal, ruta)
    finally:
        if os.path.exists(temporal):
            os.unlink(temporal)


def exportar(conjunto: Path, robertuito: Path, salida: Path, sobrescribir: bool = False) -> Path:
    if not conjunto.is_file():
        raise FileNotFoundError(f"no existe el conjunto: {conjunto}")
    if not (robertuito / "config.json").is_file():
        raise FileNotFoundError(f"no parece un checkpoint de Hugging Face: {robertuito}")
    if salida.exists() and any(salida.iterdir()) and not sobrescribir:
        raise FileExistsError(f"la salida ya tiene archivos: {salida} (use --sobrescribir)")

    ejemplos = cargar_conjunto(conjunto)
    if not ejemplos:
        raise ValueError("el conjunto esta vacio")

    print(f"Entrenando SBERT-LR con {len(ejemplos)} ejemplos...", flush=True)
    modelo = SbertLogistica().ajustar(ejemplos)

    salida.mkdir(parents=True, exist_ok=True)
    os.chmod(salida, 0o700)

    destino_robertuito = salida / "robertuito"
    if destino_robertuito.exists():
        shutil.rmtree(destino_robertuito)
    print(f"Copiando checkpoint a {destino_robertuito}...", flush=True)
    shutil.copytree(robertuito, destino_robertuito)

    ruta_lr = salida / "sbert_logistic.joblib"
    _guardar_joblib(modelo.modelo, ruta_lr)

    conteo = Counter(e.etiqueta for e in ejemplos)
    manifiesto = {
        "version": 1,
        "modelo": "E2: RoBERTuito secuencial + SBERT mpnet",
        "creado": datetime.now(timezone.utc).isoformat(),
        "robertuito": {
            "ruta": "robertuito",
            "max_tokens": 128,
        },
        "sbert": {
            "codificador": MODELO_EMBEDDINGS,
            "clasificador": ruta_lr.name,
        },
        "umbrales": UMBRALES,
        "entrenamiento": {
            "n": len(ejemplos),
            "por_clase": dict(sorted(conteo.items())),
            "sha256_conjunto": _sha256(conjunto),
        },
    }
    escribir_privado(salida / "manifest.json", json.dumps(manifiesto, ensure_ascii=False, indent=2) + "\n")
    _chmod_privado(salida)
    print(f"Artefactos E2 listos en {salida}", flush=True)
    return salida


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--conjunto", type=Path, required=True)
    parser.add_argument("--robertuito", type=Path, required=True)
    parser.add_argument("--salida", type=Path, required=True)
    parser.add_argument("--sobrescribir", action="store_true")
    args = parser.parse_args()
    exportar(args.conjunto.expanduser(), args.robertuito.expanduser(), args.salida.expanduser(), args.sobrescribir)


if __name__ == "__main__":
    main()
