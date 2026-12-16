# Architecture

How Diasporain is put together and why. Every statement here can be checked in the file named next to it.

- [Processes](#processes)
- [Code layout](#code-layout)
- [Why the bot is a companion and not a second catalog](#why-the-bot-is-a-companion-and-not-a-second-catalog)
- [Sign-in: four paths, one account](#sign-in-four-paths-one-account)
- [The worker](#the-worker)
- [Languages and translations](#languages-and-translations)
- [The catalog tree and listing types](#the-catalog-tree-and-listing-types)
- [Countries, cities and the map](#countries-cities-and-the-map)
- [Media](#media)
- [Security](#security)
- [Deployment](#deployment)
- [Testing](#testing)

## Processes

Production is six Docker Compose services on one server ([`docker-compose.yml`](../docker-compose.yml)).

| Service | What it runs | Notes |
|---|---|---|
| `db` | PostgreSQL 16 | data in a named volume, health-checked |
| `migrate` | `makemigrations --check`, `migrate`, seed commands | runs once per deploy; the other services wait for it to finish successfully |
| `web` | Gunicorn with the Django site and admin | 2 workers × 6 threads |
| `bot` | `manage.py runbot` — aiogram 3, long polling | needs no public webhook |
| `worker` | `manage.py runworker` — a loop every 30 seconds | all state in the database |
| `caddy` | reverse proxy, TLS, static media files | the only service with open ports |

The site, the bot and the worker never call each other. They meet in the database: the site writes "this listing was approved", and the worker finds it on its next pass and notifies the owner. That keeps each process restartable on its own and is why the bot can use long polling instead of a webhook.

## Code layout

```
core/      settings and root URLs
catalog/   the domain: models, admin, shared queries and actions
web/       the public site, the owner dashboard, sign-in, SEO
bot/       the Telegram bot and the worker
```

`catalog/` knows nothing about HTTP or Telegram. The rules that both the site and the bot follow live there:

- [`catalog/models.py`](../catalog/models.py) — the data and the listing lifecycle (`Business.submit`, `approve`, `reject`, `refresh_expiry`);
- [`catalog/queries.py`](../catalog/queries.py) and [`catalog/services.py`](../catalog/services.py) — what "published" means, text search, adding a review, finding or creating a city;
- [`catalog/companion.py`](../catalog/companion.py) — subscriptions, event reminders, rating requests, complaints, the admin summary;
- [`catalog/accounts.py`](../catalog/accounts.py) — finding, creating and merging accounts;
- [`catalog/kinds.py`](../catalog/kinds.py) — the extra fields of each listing type.

The bot is asynchronous and the Django ORM is not. All database access for the bot is in two modules, [`bot/db.py`](../bot/db.py) and [`bot/store.py`](../bot/store.py): synchronous functions wrapped with `sync_to_async` that return plain dataclasses and lists. Handlers never import a model, which keeps them short and lets the tests drive them with a fake bot.

## Why the bot is a companion and not a second catalog

The bot has two modes, chosen with `BOT_MODE` in the environment.

In the full mode (`BOT_MODE=full`) the bot carries the whole catalog itself: browsing, search, an 11-step form to add a business, reviews ([`bot/handlers/`](../bot/handlers/): `menu`, `search`, `add_business`, `my_business`, `reviews`).

The default, and what runs in production, is `BOT_MODE=auth`: the catalog, the forms and the reviews live on the site, and the bot does only what is more convenient in a messenger ([`bot/handlers/auth_only.py`](../bot/handlers/auth_only.py)).

| Who | What the bot does |
|---|---|
| Visitor | confirms sign-in with one tap; subscriptions to new listings in a section and city; a reminder the day before an event; a rating request a week after opening a listing's contacts |
| Owner | "My listings" with status, renew and hide; the result of moderation with the reason; a reminder before a listing expires |
| Admin | approve and reject buttons under each new listing; complaints; requests for the "Verified" badge and partnership; a weekly summary and `/stats` |
| Anyone | inline search from any chat (`@bot hairdresser Budapest`) that sends a card with a link to the site; a Mini App that opens the site inside Telegram already signed in |

One catalog instead of two means one form, one set of validation rules and one place where a listing looks right. The bot keeps no conversations between clients and owners, no payments and no mass mailings.

## Sign-in: four paths, one account

A site user is a `TelegramUser` row ([`catalog/models.py`](../catalog/models.py)). The name is historical: a person can have a Telegram id, a Google id and an email in any combination, and empty ones are stored as `NULL` so that uniqueness does not get in the way. Django's own `auth.User` is used only for the admin panel. A signed-in session is marked by one key, the user id ([`web/auth.py`](../web/auth.py)).

**Telegram, from a browser.** No password and no widget script from Telegram:

```mermaid
sequenceDiagram
    participant B as Browser
    participant S as Site
    participant T as Bot
    B->>S: GET /login/
    S->>B: page with a link t.me/bot?start=login_TOKEN
    Note over S: SiteLogin row: random token, 10 minutes, single use
    B->>T: the visitor opens the bot and taps "Yes, it's me"
    T->>S: (through the database) token confirmed by this Telegram user
    loop every 2 seconds
        B->>S: GET /login/check/
    end
    S->>B: signed in, redirect to the page the visitor came from
```

The token is in the browser's session, so a confirmed token is useful only to the browser that asked for it ([`web/views_account.py`](../web/views_account.py): `login_view`, `login_check`; `SiteLogin` in the models).

**Telegram Mini App.** The bot's menu button opens `/app/` inside Telegram. Telegram passes signed `initData`; the site checks the HMAC-SHA256 signature with the bot token, the age (one hour) and the size, and signs the person in without a single tap ([`web/telegram.py`](../web/telegram.py): `check_init_data`).

**Google.** The OpenID Connect authorization-code flow, written on the standard library. The browser returns with a one-time code; the server exchanges it for an ID token over HTTPS with the client secret and checks issuer, audience, expiry and the nonce it issued to this browser ([`web/google.py`](../web/google.py)).

**Email code.** Six digits, valid for 15 minutes, five attempts. Only a salted HMAC of the code is stored, and it is compared in constant time. New codes are limited per address (one a minute, five an hour), per IP address (fifteen an hour) and per day for the whole site ([`web/views_login.py`](../web/views_login.py), `EmailLogin` in the models).

Google and email sign-in are switched on by configuration: without their keys in the environment the buttons are not shown and the URLs answer 404.

**Linking.** A signed-in person can add another sign-in method in the dashboard. If that method already belongs to another account, the two are merged only when one of them is empty (no listings, reviews, subscriptions or requests). If both have content, the link is refused and an admin sorts it out ([`catalog/accounts.py`](../catalog/accounts.py)).

## The worker

[`bot/worker.py`](../bot/worker.py) is one loop. Every `WORKER_INTERVAL_SECONDS` (30 by default) it:

1. translates the descriptions and names of published listings;
2. tells owners about moderation results, new reviews and listings about to expire;
3. queues posts about new listings and a weekly digest for the country's Telegram channels, then sends the queue;
4. sends new listings to section subscribers, event reminders and rating requests;
5. sends admins new listings to moderate, complaints, promotion requests and the weekly summary;
6. geocodes addresses that have no coordinates yet.

There is no queue server. Each job reads "what is not done yet" from the database — a flag on the row (`owner_notified`, `admin_notified`, `expiry_notified`), a status (`translation_status`), or a small key-value table for once-a-day and once-a-week marks (`BotState`). The flag is set after the message is delivered. A worker that is stopped in the middle of a pass picks up where it left off, and a decision made in the admin panel is delivered the same way as one made with a button in the bot.

Delivery goes through one object, `Postman` ([`bot/sender.py`](../bot/sender.py)). A person with Telegram gets a Telegram message; a person who signed in with Google or email gets the same text by email, with link buttons turned into links. The jobs do not know the difference.

Telegram's flood limits are respected: on `RetryAfter` the worker waits as long as Telegram asks, and a temporary failure to reach any admin is retried on the next pass instead of being marked as done.

## Languages and translations

The platform has three languages: Ukrainian, Russian and English ([`catalog/i18n.py`](../catalog/i18n.py)).

- **Interface texts** are plain dictionaries in [`web/texts.py`](../web/texts.py) and [`bot/texts.py`](../bot/texts.py): one key, three languages side by side. Django's gettext is not used.
- **Names of categories, cities and countries** are stored in three columns (`name_uk`, `name_ru`, `name_en`).
- **Listing descriptions** are written by the owner in one language. `source_language` remembers which one; the other two columns are filled in by the worker through the Anthropic Messages API ([`bot/translation.py`](../bot/translation.py)). When the owner edits the description, the old translations are dropped and the listing is queued for translation again when it is published.

- **Listing names** are kept as the owner wrote them (`name`) next to three optional columns (`name_uk`, `name_ru`, `name_en`) that the worker fills in. Only the descriptive part is translated — «Салон красоты „Оксана“» becomes «Beauty salon „Оксана“» — and proper names stay as written and are not transliterated; the prompt says so. `Business.get_name(lang)` returns the translation or, while there is none, the original. An admin can correct a translation and the worker will not overwrite it; renaming a listing drops the translations of the old name; search matches every variant. Owners and admins always see the original name. Tourist places are the exception: a rule that keeps proper names untouched turns landmark names into a mix of languages, so their names in the three languages come from a hand-written list ([`catalog/places_hu.py`](../catalog/places_hu.py), `NAMES`) and the translator never sees them.

Reading a description always goes through `localized(obj, field, lang)`: the requested language first, then the others. A listing that is not translated yet is shown in its original language, never empty.

The translator is optional. Without an API key listings stay in their original language. A failed translation is marked `failed` with the reason shown in the admin panel and retried once a day.

The site language is chosen from `?lang=`, then a cookie, then the browser's language, then the default ([`web/middleware.py`](../web/middleware.py)). Every page has `hreflang` links to its three versions ([`web/seo.py`](../web/seo.py)).

## The catalog tree and listing types

```
CategoryGroup          8 groups        e.g. "Specialists"        has a kind
└── Category           60 sections     e.g. "Beauty"             parent is empty
    └── Category       341 subcats     e.g. "Hairdressers"       parent is a section
```

A listing (`Business`) belongs to one category, normally a subcategory, and may add up to two more subcategories of the same section.

The group defines the listing's **kind**: business or service, job, housing, event, tourist place. The kind decides:

- which extra questions the form asks and how the answers are shown — [`catalog/kinds.py`](../catalog/kinds.py). The common fields (name, description, address, contacts, photos) are columns; the kind-specific ones (salary, rent, rooms, event date, entry fee) are a validated JSON field, `Business.details`. Adding a field to a kind needs no migration;
- which filters and sort orders a list has — [`web/listing_filters.py`](../web/listing_filters.py);
- how long the listing is shown — jobs and housing for 30 days with a renewal, an event until the day after it starts, businesses and places without a limit (`Business.refresh_expiry`);
- which schema.org type the page declares — `JobPosting`, `Event` or `LocalBusiness` ([`web/seo.py`](../web/seo.py)).

Lifecycle: `pending` → `approved` or `rejected`, plus `hidden` by the owner. With `PREMODERATION` off a new listing is published at once and admins see it afterwards; a rejected listing always goes back to moderation after an edit, so a refusal cannot be undone by saving again (`Business.submit`). A removed or expired listing answers HTTP 410 with similar listings below it.

## Countries, cities and the map

43 European countries and their main cities are seeded ([`catalog/europe.py`](../catalog/europe.py)); the catalog menu shows only the countries that have published listings.

The chosen country and city come from the section URL (`/c/hairdressers/budapest/`), from `?country=` and `?city=` (remembered in a cookie), or from the cookie. One `Place` object per request serves the page, the header and the catalog menu, and is computed lazily, so pages without the site header make no queries for it ([`web/location.py`](../web/location.py)).

A map pin must lie inside the listing's country. The exact answer comes from OpenStreetMap's reverse geocoding; if the service is off or does not answer, a bounding-box check of the country is used ([`web/pins.py`](../web/pins.py)).

## Media

- Photos uploaded on the site are checked by their first bytes, rotated by EXIF, stripped of EXIF, resized to 1600 px and given a 640 px thumbnail ([`catalog/photos.py`](../catalog/photos.py), [`web/forms.py`](../web/forms.py)).
- Photos and videos sent through the bot stay in Telegram as `file_id`. The site downloads such a file once through the Bot API, stores it under `media/tg/` with a name derived from a hash, and serves it as a plain file from then on ([`web/telegram.py`](../web/telegram.py)).
- In the other direction, a file uploaded on the site is sent to Telegram once; the `file_id` Telegram returns is saved and reused ([`bot/sender.py`](../bot/sender.py)).
- Link previews (`og:image`) are the listing's photo or, without one, a 1200×630 card drawn with Pillow and cached until its text changes ([`web/og.py`](../web/og.py)).

Caddy serves `/media/` directly from a volume shared with the application.

## Interface: one stylesheet, two themes

There is no frontend framework and no build step: [`site.css`](../web/static/web/site.css), `site.js` and `form.js` are served as written.

- **Tokens.** Colours, corner radii, shadows and the spacing step are CSS variables in `:root`. Outside the palette the stylesheet names no colour except black and white for the photo viewer and the map markers, and a test keeps it that way. `--brand` is a fill under white text, `--link` is text on a surface: the two are the same blue in the light theme and different in the dark one.
- **Dark theme.** The second palette applies on `prefers-color-scheme: dark`. A signed-in visitor can pick a theme in the dashboard; the choice is kept in `localStorage`, so it needs no migration and no request. Inside the Telegram Mini App the theme of Telegram wins over the theme of the phone: `/app/` stores `tg.colorScheme` in `sessionStorage`. A one-line script in `<head>` (with the CSP nonce) reads the two in that order and puts the result on `<html data-theme>` before the first paint. The palette is therefore written twice, under the media query and under the attribute; a test checks that the two copies are identical.
- **Contrast.** [`web/tests_design.py`](../web/tests_design.py) reads the palette from the stylesheet and checks every text/background pair the styles use against WCAG AA (4.5) in both themes.
- **Icons.** The eight catalog groups have line icons in one inline SVG sprite ([`_icons.html`](../web/templates/web/_icons.html)); pages reference them with `<use>`. A group without a drawing gets a spare icon, and a test names the group.
- **Fonts.** Inter is self-hosted in two woff2 files of about 30 KB, cut from the full files by [`scripts/build_fonts.py`](../scripts/build_fonts.py) to Latin with Hungarian letters, Cyrillic and punctuation. They are preloaded and declared with `font-display: swap`.
- **Phones.** The sticky header is two rows; things to tap are at least 44 px tall; on a listing the call and messenger buttons stay at the bottom of the screen and are counted by the same handler as the contacts block.

## Security

- **Content-Security-Policy** with per-request nonces for the site; a softer policy for the Django admin; `frame-ancestors 'none'` everywhere except the Mini App page ([`core/settings.py`](../core/settings.py), [`web/middleware.py`](../web/middleware.py)).
- **HTTPS only** in production: HSTS, secure session and CSRF cookies, a strict referrer policy.
- **No passwords** for site users; one-time tokens and codes are single-use, short-lived and rate-limited.
- **Open redirects** are closed: a return address after sign-in must be on the same host (`safe_next` in [`web/auth.py`](../web/auth.py)).
- **Spam limits**: a daily cap on new listings per person, a cap on subscriptions, searches that found nothing are stored without the searcher.
- **Statistics** ignore requests from crawlers, and the admin panel can live under a non-default path set in the environment.
- **Secrets** come only from environment variables; the repository has an `.env.example` with placeholders.

## Deployment

[`deploy/server_setup.sh`](../deploy/server_setup.sh) turns a fresh Ubuntu server into a running installation and is safe to run again: swap on a small machine, Docker, the firewall, `.env` with generated secrets, `docker compose up --build`, a Caddy configuration check, the first admin user, and cron jobs for a nightly `pg_dump` and a copy of the media files.

The image is built on the server from the uploaded sources ([`Dockerfile`](../Dockerfile)); static files are collected at build time and served by WhiteNoise; the application runs as a non-root user.

## Testing

About 440 tests, all runnable without a network: Telegram, the translation API, Google and OpenStreetMap are replaced with prepared answers.

- **Site** — Django's test client against real templates and a seeded catalog ([`web/tests.py`](../web/tests.py), `tests_site.py`, `tests_countries.py`, `tests_login.py`, `tests_telegram.py`).
- **Bot** — handlers are called directly with a recording fake bot; a second set of tests feeds real Telegram updates through the aiogram dispatcher to check routing ([`bot/tests_companion.py`](../bot/tests_companion.py), [`bot/tests_routing.py`](../bot/tests_routing.py)). The full mode has its own module, [`bot/tests_full.py`](../bot/tests_full.py): the listing form step by step, search, reviews and the owner's edits; [`bot/tests_start.py`](../bot/tests_start.py) covers the first screen of both modes and what the bot tells Telegram about itself.
- **Outbound calls** — the translator, message delivery and geocoding against fake transports ([`bot/tests_outbound.py`](../bot/tests_outbound.py)).

CI runs the suite on PostgreSQL 16 and on SQLite, because the two behave differently: a connection closed inside a transaction went unnoticed on in-memory SQLite and broke 23 tests on PostgreSQL. See [`.github/workflows/ci.yml`](../.github/workflows/ci.yml).
