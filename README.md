# Diasporain

[![CI](https://github.com/htaed15/Diaspora/actions/workflows/ci.yml/badge.svg)](https://github.com/htaed15/Diaspora/actions/workflows/ci.yml)
[![Coverage: at least 75 %](https://img.shields.io/badge/coverage-%E2%89%A5%2075%25-brightgreen)](pyproject.toml)
![Python 3.12](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)
![Django 6.1](https://img.shields.io/badge/django-6.1-092E20?logo=django&logoColor=white)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**Live:** [diasporain.com](https://diasporain.com) · Telegram bot: [@diasporainbot](https://t.me/diasporainbot)

A directory of services, jobs, housing and events for Ukrainian- and Russian-speaking people living abroad, starting with Hungary. It is a Django website with an admin panel, a Telegram bot and a background worker, available in Ukrainian, Russian and English. I built, deployed and run it on my own (launched in November 2026).

[Русская версия с подробной документацией](README.ru.md)

## What it does

- **Catalog:** three-level category tree (8 groups, 60 sections, 341 subcategories), five listing types (business or service, job, housing, event, tourist place), each with its own form, filters and display period.
- **Listings by owners:** business owners add and edit listings on the site or in Telegram, upload photos and videos, see weekly views and contact clicks, and get reminders before a listing expires.
- **Reviews and trust:** 1–5 star reviews with owner replies, a "Verified" badge, partner listings and ad banners with impression and click counters.
- **Moderation:** optional pre-moderation, admin approve/reject buttons in Telegram, complaints, and a list of searches that returned nothing.
- **Sign-in without passwords:** Telegram login confirmed by one tap in the bot. Google sign-in (OpenID Connect) and a 6-digit email code (rate-limited, only a hash is stored) are implemented and switched on per deployment with configuration keys. Accounts with several sign-in methods are merged safely.
- **Telegram bot (aiogram 3):** site login, owner tools, subscriptions to new listings in a section and city, event reminders, rating requests, inline search from any chat, and a Telegram Mini App that opens the catalog already signed in.
- **Background worker:** automatic translation of listings with the Anthropic Claude API, notifications, channel posts, digests, monthly view reports, geocoding of addresses.
- **SEO:** clean city URLs, `hreflang` and canonical links, schema.org markup (JobPosting, Event, LocalBusiness with ratings), multilingual sitemap, `noindex` on filtered pages, HTTP 410 with similar listings for removed ones, generated Open Graph images.
- **Media:** photos are resized and stripped of EXIF location data, thumbnails generated, Wikimedia Commons photos imported with author and licence credits.
- **Security:** strict Content-Security-Policy with per-request nonces, daily listing limits, bot traffic excluded from statistics, hidden admin path.
- **Map:** OpenStreetMap with clustered markers; pins are validated to lie inside the listing's country.

## Stack

Python 3.12, Django 6, PostgreSQL 16, aiogram 3, Pillow, Sentry, Gunicorn, WhiteNoise, Docker Compose, Caddy (automatic HTTPS), Anthropic Claude API, OpenStreetMap / Nominatim, GitHub Actions.

## Architecture

```
core/      Django settings (everything configured through .env)
catalog/   models, admin, accounts, seed data, shared queries
web/       public site: home, sections, search, listing pages, owner dashboard, SEO
bot/       Telegram bot (aiogram 3) and the background worker
deploy/    server setup script; Caddyfile and docker-compose.yml in the root
scripts/   Windows helpers: setup, update, deploy, backup, server logs
docs/      roadmap, run and deployment guides
```

Production runs as Docker Compose services: `db` (PostgreSQL), `migrate` (checks that migrations are committed, applies them and seeds categories, countries and places), `web` (Gunicorn), `bot`, `worker` and `caddy`. Nightly `pg_dump` backups and media copies are scheduled on the server by the deploy script (cron), and `backup.bat` pulls a copy of both to a workstation.

## Tests and CI

About 320 Django tests cover the catalog, the site, sign-in flows, country handling, the bot and its outbound calls. Telegram, the translation API and OpenStreetMap are replaced with prepared answers, so the suite needs no network.

```bash
pip install -r requirements-dev.txt
python manage.py test                             # or: make test
coverage run manage.py test && coverage report    # or: make cov
```

Every pull request goes through GitHub Actions ([`ci.yml`](.github/workflows/ci.yml)):

- **Lint** — `ruff check` and `ruff format --check`.
- **Tests** — the suite runs twice, on the two setups the project lives on: Python 3.12 with PostgreSQL 16 (the server) and Python 3.14 with SQLite (the developer laptop). The same job checks that migrations are committed and that branch coverage stays at 75 % or higher; the coverage table is shown on the run page.
- **Docker image** — builds the image the server builds, runs Django's system check inside it and validates `docker-compose.yml` against `.env.example`.

Code style is configured in `pyproject.toml`. `make lint` runs the same checks locally, and `pre-commit install` runs them before every commit.

## Running locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py seed_hu --demo     # categories plus demo listings
python manage.py runserver          # site and admin at http://127.0.0.1:8000
python manage.py runbot             # Telegram bot (needs TELEGRAM_BOT_TOKEN)
python manage.py runworker          # background worker
```

On Windows the same steps are wrapped in `.bat` helpers in `scripts/windows/` — see [docs/run-windows.ru.md](docs/run-windows.ru.md) and [docs/deploy-server.ru.md](docs/deploy-server.ru.md) (both in Russian).

## License

[MIT](LICENSE). The Inter font in `web/fonts/` is under the SIL Open Font License (`web/fonts/OFL.txt`).
Photos of tourist places are downloaded from Wikimedia Commons at deploy time and shown with author and
licence credits; they are not part of this repository. Demo pictures are drawn by `tools/make_demo_media.py`.
