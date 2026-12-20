# Diasporain

**A multilingual directory of services, jobs, housing and events for people living abroad — a Django site with a Telegram bot as its companion.**

[![CI](https://github.com/htaed15/Diaspora/actions/workflows/ci.yml/badge.svg)](https://github.com/htaed15/Diaspora/actions/workflows/ci.yml)
[![Coverage: at least 85 %](https://img.shields.io/badge/coverage-%E2%89%A5%2085%25-brightgreen)](pyproject.toml)
![Python 3.12](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)
![Django 6.1](https://img.shields.io/badge/django-6.1-092E20?logo=django&logoColor=white)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**Live:** [diasporain.com](https://diasporain.com) · **Bot:** [@diasporainbot](https://t.me/diasporainbot) · **Docs:** [architecture](docs/ARCHITECTURE.md) · [roadmap (RU)](docs/ROADMAP.md) · [Russian README](README.ru.md)

Diasporain is a directory for Ukrainian- and Russian-speaking people living abroad, starting with Hungary: where to find a hairdresser, a doctor, a job, a flat or an event in a language you speak. It is a Django website with an admin panel, a Telegram bot and a background worker, available in Ukrainian, Russian and English. I built, deployed and run it on my own (launched in November 2026).

## Screenshots

| Home page | Owner dashboard |
|---|---|
| ![Home page on a desktop](docs/screenshots/desktop-home.png) | ![Owner dashboard with listing statuses and view statistics](docs/screenshots/cabinet.png) |

<img src="docs/screenshots/mobile-listing.png" alt="Listing page on a phone" width="300">

The screenshots show the site running locally with the demo data from `python manage.py seed_hu --demo`; see [docs/screenshots](docs/screenshots/README.md).

## What it does

- **Catalog.** A three-level category tree (8 groups, 60 sections, 341 subcategories) and five listing types — business or service, job, housing, event, tourist place — each with its own form, filters and display period.
- **Listings by owners.** Owners add and edit listings in a dashboard, upload photos and videos, see weekly views and contact clicks, get hints on what a listing lacks, and get a reminder with a "Renew" button before a listing expires.
- **Reviews and trust.** 1–5 star reviews with owner replies, a "Verified" badge, partner listings, complaints, and a rating request a week after a visitor opened a listing's contacts.
- **Moderation.** Optional pre-moderation; admins approve or reject from Telegram with one tap and a reason.
- **Sign-in without passwords.** Telegram login confirmed by one tap in the bot. Google sign-in (OpenID Connect) and a 6-digit email code are implemented and switched on per deployment with configuration keys.
- **Telegram bot.** Site login, owner tools, subscriptions to new listings in a section and city, event reminders, inline search from any chat, and a Mini App that opens the catalog already signed in.
- **Three languages.** Interface in Ukrainian, Russian and English. Listing descriptions and names are translated automatically in the background; in a name only the descriptive part is translated, proper names stay as written.
- **Countries.** 43 European countries and 271 cities are seeded; the catalog shows only countries that have listings, and a map pin must lie inside the listing's country.
- **SEO.** Clean city URLs, canonical and `hreflang` links, schema.org markup, a multilingual sitemap, generated Open Graph images.
- **Interface.** Light and dark theme (the system setting, Telegram's theme inside the Mini App, or the visitor's own choice in the dashboard), line icons for the catalog groups, a contact bar that stays at the bottom of a listing on phones, self-hosted Inter in two 30 KB files. No frontend framework and no build step: one stylesheet, two scripts.

## Architecture

```mermaid
flowchart LR
    visitor([Browser]) -->|HTTPS| caddy
    tguser([Telegram user]) <--> tgapi[Telegram Bot API]

    subgraph compose [Docker Compose on one VPS]
        caddy[caddy<br/>TLS, media files] --> web[web<br/>Django + Gunicorn]
        web --> db[(db<br/>PostgreSQL 16)]
        bot[bot<br/>aiogram 3, long polling] --> db
        worker[worker<br/>background loop] --> db
        migrate[migrate<br/>one-shot: migrations, seed data] --> db
    end

    bot <--> tgapi
    worker --> tgapi
    worker --> llm[Anthropic API<br/>translations]
    web --> osm[OpenStreetMap Nominatim<br/>geocoding]
    worker --> osm
    web --> google[Google<br/>OpenID Connect]
```

The site is the product; the bot is its companion. The catalog, the forms and the reviews live on the site, and the bot does what is more convenient in a messenger: confirms sign-in, sends notifications and lets owners manage listings. Both share one domain layer:

```
core/      settings (everything configured through environment variables)
catalog/   domain: models, admin, accounts, listing types, shared queries, seed data
web/       public site, owner dashboard, sign-in, SEO, media
bot/       Telegram bot (aiogram 3) and the background worker
deploy/    server setup script; Dockerfile, docker-compose.yml and Caddyfile are in the root
scripts/   Windows helpers: setup, update, deploy, backup, server logs
docs/      architecture notes, roadmap, run and deployment guides
```

More in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): why the bot is a companion, how the four sign-in paths end in one account, what the worker does, how listing types and translations are stored.

## Engineering highlights

Everything below is in the code; the links point to where.

- **Passwordless sign-in through Telegram.** The site issues a one-time token (`secrets.token_urlsafe`, 10 minutes, single use), the visitor opens the bot by a deep link, taps "Yes, it's me", and the browser that holds the token is signed in. No passwords are stored anywhere. → [`catalog/models.py`](catalog/models.py) (`SiteLogin`), [`web/views_account.py`](web/views_account.py), [`bot/handlers/auth_only.py`](bot/handlers/auth_only.py)
- **Three more sign-in paths, one account.** Google sign-in is the OpenID Connect authorization-code flow written on the standard library, with issuer, audience, expiry and nonce checks. Email codes live 15 minutes, allow five attempts, are stored only as a salted HMAC, compared in constant time and rate-limited per address, per IP and per day. Telegram Mini App data is verified with HMAC-SHA256 as the Bot API specifies, with an age and size limit. Accounts are merged only when one of the two is empty. → [`web/google.py`](web/google.py), [`web/views_login.py`](web/views_login.py), [`web/telegram.py`](web/telegram.py), [`catalog/accounts.py`](catalog/accounts.py)
- **Strict Content-Security-Policy.** Scripts run only from the site itself and two named hosts; inline scripts need a per-request nonce. The Django admin keeps a softer policy of its own, and the one page that Telegram embeds gets its own `frame-ancestors`. → [`core/settings.py`](core/settings.py) (`SECURE_CSP`), [`web/middleware.py`](web/middleware.py)
- **A listing form that survives a phone connection.** Filling in the form takes minutes, and mobile browsers drop the idle connection. The page keeps the connection warm, downsizes photos before upload, shows progress, and sends an interrupted upload again, up to three attempts, with a submission id, so the server never saves the same listing twice. If the script fails, the form falls back to a plain submit. → [`web/static/web/form.js`](web/static/web/form.js), [`web/views_account.py`](web/views_account.py) (`business_form`)
- **Media pipeline.** Uploads are checked by their first bytes, not only by file name. Photos are rotated by EXIF and then stripped of it (it can carry the location of the shot) and resized to 1600 px with a 640 px thumbnail. A listing without a photo gets a 1200×630 link preview drawn with Pillow, redrawn only when its text changes. → [`catalog/photos.py`](catalog/photos.py), [`web/forms.py`](web/forms.py), [`web/og.py`](web/og.py)
- **A restart-safe worker.** One loop runs every 30 seconds: translations, moderation results, expiry reminders, subscription mailings, event reminders, channel posts, weekly reports. All of its state is in the database, so it can be stopped at any moment and delivers each message once. → [`bot/worker.py`](bot/worker.py), [`catalog/companion.py`](catalog/companion.py)
- **Handlers that never touch the ORM.** Bot handlers are async; database work is synchronous functions wrapped once and returning plain dataclasses. The same domain functions serve the site and the bot. → [`bot/db.py`](bot/db.py), [`bot/store.py`](bot/store.py), [`catalog/services.py`](catalog/services.py)
- **SEO as part of the model.** Job, event and business pages carry schema.org JSON-LD (`JobPosting`, `Event`, `LocalBusiness` with ratings); every page has canonical and `hreflang` links; removed listings answer HTTP 410 with similar ones instead of a bare 404; filtered pages are `noindex`. → [`web/seo.py`](web/seo.py), [`web/views.py`](web/views.py)
- **A palette that is tested.** Every colour is a CSS variable with a second value for the dark theme. A test reads `site.css` and checks each text/background pair the styles use against WCAG AA in both themes, so a new shade cannot quietly become unreadable; CI also runs Lighthouse on real pages and fails below 95 for accessibility.
- **CI that mirrors the real environments.** Tests run on Python 3.12 with PostgreSQL 16 (the server) and Python 3.14 with SQLite (the laptop). The PostgreSQL run caught a bug the SQLite run could not see: the bot closed its database connection inside an open transaction. → [`.github/workflows/ci.yml`](.github/workflows/ci.yml), [`bot/db.py`](bot/db.py) (`close_stale_connections`)

## Tech stack

| | |
|---|---|
| Backend | Python 3.12, Django 6.1, PostgreSQL 16 (SQLite for local development) |
| Bot | aiogram 3 (long polling), Telegram Mini App |
| Frontend | Django templates, plain JavaScript and CSS, Leaflet with OpenStreetMap |
| Background work | a worker process as a Django management command, state in the database |
| Integrations | Telegram Bot API, Anthropic API (translations), Google OpenID Connect, OpenStreetMap Nominatim, Resend (email), Wikimedia Commons |
| Infrastructure | Docker Compose, Gunicorn, WhiteNoise, Caddy (automatic HTTPS), Sentry |
| Quality | Ruff, coverage.py, pre-commit, GitHub Actions |

## Run locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                # the defaults work: SQLite, debug mode
python manage.py migrate
python manage.py seed_hu --demo     # categories, cities and demo listings
python manage.py seed_europe        # countries and cities of Europe
python manage.py runserver          # site and admin at http://127.0.0.1:8000
```

The bot and the worker are optional and need a `TELEGRAM_BOT_TOKEN` in `.env`:

```bash
python manage.py runbot
python manage.py runworker
```

On Windows the same steps are wrapped in `.bat` helpers in `scripts/windows/` — see [docs/run-windows.ru.md](docs/run-windows.ru.md) (in Russian).

## Tests

About 340 Django tests cover the catalog, the site, sign-in flows, country handling, the bot and its outbound calls. Telegram, the translation API and OpenStreetMap are replaced with prepared answers, so the suite needs no network.

```bash
pip install -r requirements-dev.txt
python manage.py test                             # or: make test
coverage run manage.py test && coverage report    # or: make cov
```

Every pull request goes through GitHub Actions ([`ci.yml`](.github/workflows/ci.yml)):

- **Lint** — `ruff check` and `ruff format --check`.
- **Tests** — the suite runs twice, on the two setups the project lives on: Python 3.12 with PostgreSQL 16 and Python 3.14 with SQLite. The same job checks that migrations are committed and that branch coverage stays at 85 % or higher; the coverage table is shown on the run page.
- **Docker image** — builds the image the server builds, runs Django's system check inside it and validates `docker-compose.yml` against `.env.example`.
- **Screenshots and Lighthouse** — starts the site with demo data, photographs five pages on a desktop and a phone in the light and the dark theme, and runs Lighthouse on the home page and a listing. Pictures and reports are attached to the run as the `pages` artifact; the job fails when the accessibility score drops below 95.

Code style is configured in `pyproject.toml`. `make lint` runs the same checks locally, and `pre-commit install` runs them before every commit.

## Deployment

Production is one VPS running Docker Compose: `db`, `migrate`, `web`, `bot`, `worker` and `caddy`. The `migrate` service refuses to start the rest if a migration is missing from the repository, then applies migrations and seeds categories, countries and places.

[`deploy/server_setup.sh`](deploy/server_setup.sh) sets up a fresh Ubuntu server and can be run again at any time: it adds swap on a small machine, installs Docker, opens only SSH, HTTP and HTTPS in the firewall, writes `.env` with generated secrets, starts the services, validates the Caddy configuration and schedules nightly backups (`pg_dump` and a copy of the media files, database dumps kept for 14 days). Caddy obtains and renews the TLS certificate.

A deploy from a workstation is one script that packs the project, uploads it over SSH and runs the setup script; `scripts/windows/deploy_check.bat` lists what would be uploaded without uploading. The full guide is [docs/deploy-server.ru.md](docs/deploy-server.ru.md) (in Russian).

## Project status

As of 16 December 2026:

- Live at [diasporain.com](https://diasporain.com) since November 2026, with Hungary as the first country.
- Sign-in through Telegram is the main path. Google and email sign-in are implemented and covered by tests; each is switched on by adding its keys to the server configuration.
- 451 tests, 89 % branch coverage (CI fails below 85 %), CI on every pull request.
- Both modes of the bot are covered, including the full mode that is switched off in production.
- Next: the optional engineering items. The working checklist is [docs/ROADMAP.md](docs/ROADMAP.md) (in Russian).

## License

[MIT](LICENSE). The Inter font in `web/fonts/` is under the SIL Open Font License (`web/fonts/OFL.txt`).
Photos of tourist places are downloaded from Wikimedia Commons at deploy time and shown with author and
licence credits; they are not part of this repository. Demo pictures are drawn by `tools/make_demo_media.py`.
