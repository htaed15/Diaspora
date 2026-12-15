# Screenshots

The pictures in the main README are taken from the site running locally with demo data, not from production, so they show no real people or businesses.

| File | Page | Viewport |
|---|---|---|
| `desktop-home.png` | `/?lang=en` | 1280×800 |
| `cabinet.png` | `/my/?lang=en`, signed in as an owner of three demo listings | 1280×900 |
| `mobile-listing.png` | a listing page, `/b/<id>/?lang=en` | 390×844 at 2× |

The three pictures were taken before the design refresh of December 2026 (dark theme, icons, two-row header on phones) and are due to be retaken.

How to retake them after a design change:

```bash
python manage.py migrate
python manage.py seed_hu --demo
python manage.py runserver

pip install playwright            # uses the Chrome that is already installed
python scripts/screenshots.py     # writes pages/*.png: five pages, desktop and phone, light and dark
```

The same script runs in CI on every pull request: the pictures are in the `pages` artifact of the run, so a design change can be reviewed without starting the site. `home-desktop.png` and `listing-phone.png` from there replace `desktop-home.png` and `mobile-listing.png` here; the dashboard needs a signed-in owner and is still taken by hand. The files here are reduced to 256 colours to keep the repository small.

Still to add, both taken in Telegram:

- `bot-moderation.png` — a moderation request in the admin chat with the approve and reject buttons;
- `mini-app.png` — the catalog opened inside Telegram from the bot's menu button.
