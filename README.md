# Gothic Unity website

The website of [Gothic Unity](https://github.com/Gothic-Unity-Project/Gothic-Unity):
https://gothic-unity-project.github.io

Every push to `main` builds and publishes it. Pull requests are only built, not published.

## What to change where

| I want to change | File |
|---|---|
| A text or a translation | `src/i18n/<language>.json` (you can edit it right on GitHub) |
| The Chronicle | `src/chronicle.json`, all languages side by side |
| The page itself, e.g. the mod list | `src/template.html`, `{{name}}` inserts the text with that name |
| Look and behaviour | `static/css/site.css`, `static/js/site.js` |
| Web address, languages | `src/config.json` |
| Imprint and privacy policy | `src/legal/`, in English and German |

Every text must exist in every language, otherwise the build stops and names the missing ones.

## Imprint and privacy policy

Name, address and email are repository secrets, so they don't end up in the git history:
Settings > Secrets and variables > Actions.

- `OPERATOR_ADDRESS`: name, street, city and country, one per line
- `OPERATOR_EMAIL`

Both pages and their links in the footer only appear when both secrets are set. After changing them, run the
workflow "Publish website" once by hand.

## Try it on your computer

You only need Python 3.12 or newer:

    python3 build.py --serve

Then open http://localhost:8000.

## Licences

- Fonts: Alegreya, MedievalSharp and Underdog, SIL Open Font License (`static/fonts/`).
- Profile pictures, video thumbnails and game footage belong to their respective owners.
