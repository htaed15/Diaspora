.PHONY: run test cov lint format up logs

# Локальный запуск на Linux и macOS. На Windows те же шаги делают скрипты из scripts/windows.

run:  ## сайт и админка на http://127.0.0.1:8000
	python manage.py runserver

test:  ## все тесты
	python manage.py test

cov:  ## тесты с отчётом о покрытии, как в CI
	coverage run manage.py test
	coverage report

lint:  ## проверки ruff и форматирования, как в CI
	ruff check .
	ruff format --check .

format:  ## исправить то, что ruff умеет исправлять сам
	ruff check --fix .
	ruff format .

up:  ## все сервисы в Docker (нужен .env, см. .env.example)
	docker compose up -d --build

logs:  ## журналы сервисов в Docker
	docker compose logs -f --tail=100
