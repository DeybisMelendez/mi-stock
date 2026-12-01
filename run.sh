#!/usr/bin/env bash
#
# Script para ejecutar el servidor de desarrollo de Mi Stock.
#
# Uso:
#   ./run.sh              -> servidor en http://127.0.0.1:8000
#   ./run.sh 9000         -> servidor en http://127.0.0.1:9000
#   ./run.sh 0.0.0.0 8000 -> servidor accesible desde la red local
#
set -euo pipefail

# Ubicación del proyecto (raíz del repo, donde está manage.py)
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

# El virtualenv del proyecto vive en el directorio .env/ (sí, se llama
# .env/ aunque sea un virtualenv; no es un archivo de variables).
VENV_DIR="$PROJECT_DIR/.env"

if [ ! -x "$VENV_DIR/bin/python" ]; then
    echo "Error: no se encontró el virtualenv en $VENV_DIR" >&2
    echo "Créalo con: python3 -m venv .env && .env/bin/pip install -r requirements.txt" >&2
    exit 1
fi

# Las variables reales (DJANGO_SECRET_KEY, DJANGO_DEBUG) viven en .secret.
if [ ! -f "$PROJECT_DIR/.secret" ]; then
    echo "Error: falta el archivo .secret en la raíz del proyecto." >&2
    echo "Crea uno con las claves: DJANGO_SECRET_KEY=... y DJANGO_DEBUG=True" >&2
    exit 1
fi

# Argumentos opcionales: host y puerto.
HOST="${1:-127.0.0.1}"
PORT="${2:-8000}"

echo "Activando virtualenv: $VENV_DIR"
# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"

echo "Servidor en http://$HOST:$PORT  (Ctrl+C para detener)"
exec python manage.py runserver "$HOST:$PORT"
