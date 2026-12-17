#!/usr/bin/env bash
set -o errexit

pip install --extra-index-url https://download.pytorch.org/whl/cpu -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate
python manage.py loaddata shop_data.json
python manage.py createsuperuser --no-input || echo "Admin үүсгэсэнгүй"

# OpenCLIP жинг build үед нэг удаа татна
python manage.py shell -c "from shop.ml_search import _load; _load()"
