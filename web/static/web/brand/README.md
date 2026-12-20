# Sign-in button icons

The sign-in page puts an icon on a provider's button when the provider's file is in this folder.
The logos are trademarks of their owners; the files here are the providers' own, byte for byte.

| File | What it is | Source |
|---|---|---|
| `google.png` | `Android + Web/PNG @4x/Light/Theme=Light, Show text=No, Shape=Square, Platform=Android+Web@4x.png` from Google's sign-in assets bundle | <https://developers.google.com/identity/branding-guidelines> |
| `telegram.svg` | `Logo.svg` from the Telegram logos archive | <https://telegram.org/tour/screenshots> |

Google publishes its "G" only inside a ready-made 40 × 40 button, with the 20 × 20 mark in the middle. The page
does not edit or scale that file: it shows the middle of it at its natural size, on the white the file itself
provides (`.btn__brand--google` in `site.css`). So `google.png` (or `google.svg`) must be an icon-only button
from that bundle. The Telegram logo is shown whole, at 24 px.

To replace a logo, download the current official file and put it here under the same name; do not redraw,
recolour or edit it. Without a file the button keeps its text only. The server reads this folder once at
start, so a change appears after the next deploy.
