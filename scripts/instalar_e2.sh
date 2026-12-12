#!/usr/bin/env bash
#
# Semana 11: instala el analizador E2 (RoBERTuito secuencial + SBERT) en el
# servidor ml.izt.uam.mx. Se corre desde la maquina local, que tiene los
# artefactos privados en ~/modelos_s10/ensamble_e2.
#
#   scripts/instalar_e2.sh prototipo preparar      # copia e instala, NO activa
#   scripts/instalar_e2.sh prototipo activar       # ANALIZADOR_E2=1 y reinicia
#   scripts/instalar_e2.sh prototipo desactivar    # vuelve a pysentimiento
#   scripts/instalar_e2.sh produccion preparar --confirmo-produccion
#   scripts/instalar_e2.sh produccion activar  --confirmo-produccion
#
# «preparar» no cambia lo que ve el estudiante: deja los artefactos, el
# modelo mpnet y las dependencias (requirements-e2.txt) listos. «activar» solo
# tiene efecto si el codigo desplegado ya trae app/analizador_ensamble.py
# (PR de la Semana 11 unido a produccion, o publicado en el prototipo).
#
# Memoria: E2 + Qwen 1.5B usan ~3.3 GB. El prototipo tiene MemoryMax=3G en su
# unidad de systemd; antes de activar ahi hay que subirlo (requiere sudo con
# contrasena, lo hace el usuario):
#   sudo systemctl edit aptm-prototipo   ->  [Service] MemoryMax=5G
#   sudo systemctl daemon-reload && sudo systemctl restart aptm-prototipo
#
# Los artefactos son privados: se copian con permisos 700/600 y nunca pasan
# por el repositorio ni por Drive.
set -euo pipefail

SERVIDOR="${SERVIDOR:-uam-ml}"
ORIGEN_E2="${ORIGEN_E2:-$HOME/modelos_s10/ensamble_e2}"
MPNET="models--sentence-transformers--paraphrase-multilingual-mpnet-base-v2"
CACHE_LOCAL="${HF_HOME:-$HOME/.cache/huggingface}/hub/$MPNET"
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"

ENTORNO="${1:-}"
ACCION="${2:-}"
CONFIRMA="${3:-}"

uso() { sed -n '3,12p' "$0" | sed 's/^# \{0,1\}//'; exit 2; }
registrar() { printf '[instalar_e2] %s\n' "$*"; }
# Fecha del respaldo de demo.env. Se calcula aquí y no en el servidor: dentro
# de las comillas simples del ssh, $(date) llegaba sin expandir y el respaldo
# quedaba con el nombre literal (pasó al activar E2 en producción, 11 dic).
sello() { date +%Y%m%d-%H%M%S; }

case "$ENTORNO" in
  prototipo)  DESTINO=/opt/aptm-prototipo; SERVICIO=aptm-prototipo ;;
  produccion) DESTINO=/opt/aptm;           SERVICIO=aptm-backend ;;
  *) uso ;;
esac
case "$ACCION" in preparar|activar|desactivar) ;; *) uso ;; esac
if [ "$ENTORNO" = produccion ] && [ "$CONFIRMA" != "--confirmo-produccion" ]; then
  registrar "ABORTA: producción requiere --confirmo-produccion (y la autorización del asesor)."
  exit 1
fi

E2_REMOTO="$DESTINO/modelos/ensamble_e2"
ENV_REMOTO="$DESTINO/demo.env"

preparar() {
  [ -f "$ORIGEN_E2/manifest.json" ] || { registrar "No existe $ORIGEN_E2/manifest.json"; exit 1; }
  [ -d "$CACHE_LOCAL" ] || { registrar "No existe la caché local de mpnet: $CACHE_LOCAL"; exit 1; }

  registrar "1/4 Artefactos E2 -> $SERVIDOR:$E2_REMOTO (700/600)"
  ssh "$SERVIDOR" "mkdir -p '$E2_REMOTO' && chmod 700 '$DESTINO/modelos' '$E2_REMOTO'"
  rsync -a --delete --chmod=D700,F600 "$ORIGEN_E2/" "$SERVIDOR:$E2_REMOTO/"

  registrar "2/4 Modelo mpnet -> $SERVIDOR:$DESTINO/hf_cache/hub/"
  ssh "$SERVIDOR" "mkdir -p '$DESTINO/hf_cache/hub'"
  rsync -a "$CACHE_LOCAL" "$SERVIDOR:$DESTINO/hf_cache/hub/"

  registrar "3/4 Dependencias (requirements-e2.txt) en $DESTINO/.venv"
  scp -q "$RAIZ/mock_backend/requirements-e2.txt" "$SERVIDOR:$DESTINO/requirements-e2.txt"
  ssh "$SERVIDOR" "'$DESTINO/.venv/bin/pip' install -q -r '$DESTINO/requirements-e2.txt'"

  registrar "4/4 Comprobación sin red (no reinicia el servicio)"
  ssh "$SERVIDOR" "cd '$DESTINO' && HF_HOME='$DESTINO/hf_cache' HF_HUB_OFFLINE=1 '$DESTINO/.venv/bin/python' - '$E2_REMOTO'" <<'PY'
import json, sys
from pathlib import Path
import joblib, torch, transformers
from sentence_transformers import SentenceTransformer
d = Path(sys.argv[1])
m = json.loads((d / "manifest.json").read_text())
joblib.load(d / m["sbert"]["clasificador"])
SentenceTransformer(m["sbert"]["codificador"], device="cpu").encode(["hola"])
transformers.AutoModelForSequenceClassification.from_pretrained(d / m["robertuito"]["ruta"])
print("E2_LISTO", torch.__version__, transformers.__version__, m["umbrales"])
PY
  registrar "Listo. Para encenderlo: scripts/instalar_e2.sh $ENTORNO activar ${CONFIRMA}"
}

activar() {
  ssh "$SERVIDOR" "test -f '$DESTINO/app/analizador_ensamble.py'" || {
    registrar "ABORTA: el código desplegado en $DESTINO no trae analizador_ensamble.py."
    registrar "Primero hay que publicar la Semana 11 en $ENTORNO."
    exit 1
  }
  ssh "$SERVIDOR" "test -f '$E2_REMOTO/manifest.json'" || { registrar "Falta 'preparar'."; exit 1; }
  if [ "$ENTORNO" = prototipo ]; then
    LIMITE=$(ssh "$SERVIDOR" "systemctl show $SERVICIO -p MemoryMax --value")
    if [ "$LIMITE" != infinity ] && [ "$LIMITE" -lt 4500000000 ]; then
      registrar "ABORTA: MemoryMax=$LIMITE. E2 + Qwen necesitan ~3.3 GB; súbelo a 5G (ver cabecera)."
      exit 1
    fi
  fi
  registrar "Respaldo de demo.env y ANALIZADOR_E2=1"
  ssh "$SERVIDOR" "cp -p '$ENV_REMOTO' '$ENV_REMOTO.bak-e2-$(sello)' && \
    sed -i '/^ANALIZADOR_E2=/d; /^ANALIZADOR_E2_DIR=/d' '$ENV_REMOTO' && \
    printf 'ANALIZADOR_E2=1\nANALIZADOR_E2_DIR=%s\n' '$E2_REMOTO' >> '$ENV_REMOTO' && \
    { grep -q '^HF_HOME=' '$ENV_REMOTO' || printf 'HF_HOME=%s\n' '$DESTINO/hf_cache' >> '$ENV_REMOTO'; }"
  reiniciar
}

desactivar() {
  registrar "Quitando ANALIZADOR_E2 de demo.env (respaldo incluido)"
  ssh "$SERVIDOR" "cp -p '$ENV_REMOTO' '$ENV_REMOTO.bak-e2-$(sello)' && \
    sed -i '/^ANALIZADOR_E2=/d; /^ANALIZADOR_E2_DIR=/d' '$ENV_REMOTO'"
  reiniciar
}

reiniciar() {
  registrar "Reiniciando $SERVICIO (la carga de E2 tarda ~40 s)"
  ssh "$SERVIDOR" "sudo -n /usr/bin/systemctl restart $SERVICIO"
  for _ in $(seq 1 30); do
    sleep 5
    if ssh "$SERVIDOR" "systemctl is-active --quiet $SERVICIO"; then
      registrar "$SERVICIO activo. Memoria: $(ssh "$SERVIDOR" "systemctl show $SERVICIO -p MemoryCurrent --value") bytes"
      return 0
    fi
  done
  registrar "ERROR: $SERVICIO no arrancó; revisa: journalctl -u $SERVICIO -n 50"
  exit 1
}

"$ACCION"
