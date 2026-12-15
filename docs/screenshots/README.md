# Screenshots

The pictures in the main README are taken from the site running locally with demo data, not from production, so they show no real people or businesses.

| File | Page | Viewport |
|---|---|---|
| `desktop-home.png` | `/?lang=en` | 1280×800 |
| `cabinet.png` | `/my/?lang=en`, signed in as an owner of three demo listings | 1280×900 |
| `mobile-listing.png` | a listing page, `/b/<id>/?lang=en` | 390×844 at 2× |

How to retake them after a design change:

```bash
python manage.py migrate
python manage.py seed_hu --demo
python manage.py runserver
```

Open the pages in a browser at the viewport sizes above (the device toolbar in the developer tools) and save the visible area as PNG. The files here are reduced to 256 colours to keep the repository small.

Still to add, both taken in Telegram:

- `bot-moderation.png` — a moderation request in the admin chat with the approve and reject buttons;
- `mini-app.png` — the catalog opened inside Telegram from the bot's menu button.
