#!/bin/bash
set -e
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  echo "Создаю виртуальное окружение..."
  python3 -m venv .venv
fi
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python manage.py migrate
if [ ! -f .demo_initialized ]; then
  .venv/bin/python manage.py seed_demo
  touch .demo_initialized
fi
printf '\nОткройте http://127.0.0.1:8000/\n\n'
.venv/bin/python manage.py runserver
