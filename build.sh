#!/usr/bin/env bash

set -euo pipefail

echo "Instalando dependencias..."
python -m pip install -r requirements.txt

echo "Preparando archivos estáticos..."
python manage.py collectstatic --noinput

echo "Compilación completada."
