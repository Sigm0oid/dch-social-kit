# dch-social-kit

Social media post generator for **Dublin City Handball**. One JSON (or one command line) in, a 1080px PNG out.
Six "street grit" styles, seven post types, zero Python dependencies.

```
python dch.py quick match-men --opponent Kelvinside --date "SAT 21.02" --time 10:00 \
    --venue Glasgow --photo photos/sample-player.jpg --style spray --png
```

→ `out/match-men--spray.png`

## Setup

- Python 3.8+ (standard library only).
- Google Chrome or Chromium for PNG export (auto-detected on macOS, Linux, Windows; or `export CHROME=/path/to/chrome`).
  Without Chrome you still get `.html` files you can open in any browser and screenshot.
- Optional: drop `Anton-Regular.ttf` (free, Google Fonts) into `assets/fonts/` for the exact poster font.
  Fallback order is Anton → Impact (already on macOS/Windows) → bundled Roboto Condensed Bold.

## Styles

| style      | one-liner                                                                                     |
|------------|-----------------------------------------------------------------------------------------------|
| `torn`     | the original Street Grit: torn yellow paper, halftone, skewed type, B&W photo sunk into navy   |
| `spray`    | stencil letters, yellow overspray, drips, tape; photo as a navy duotone glow                   |
| `zine`     | photocopy collage on paper, photo taped in at an angle, marker highlights, typewriter captions |
| `riso`     | risograph print: navy + yellow inks, misregistered overprint, grain                            |
| `concrete` | brutalist: concrete wall, outlined type, hazard stripe, photo bolted on in a yellow frame      |
| `xerox`    | two-ink flyer: yellow paper, blown-out threshold photo, navy band, scan lines                  |

`python dch.py styles` prints the same list. Open `out/gallery.html` after `python dch.py gallery` to see every example post in every style.

### Samples (`samples/`, same post, six styles)

| torn | spray | zine |
|---|---|---|
| ![](samples/match-men--torn.png) | ![](samples/match-men--spray.png) | ![](samples/match-men--zine.png) |

| riso | concrete | xerox |
|---|---|---|
| ![](samples/match-men--riso.png) | ![](samples/match-men--concrete.png) | ![](samples/match-men--xerox.png) |

| result (torn) | result (riso) | hiring (zine) |
|---|---|---|
| ![](samples/result-women--torn.png) | ![](samples/result-women--riso.png) | ![](samples/hiring-players-men--zine.png) |


## Post types

| type           | required               | optional                                                 |
|----------------|------------------------|----------------------------------------------------------|
| `announcement` | `title`                | `body`, `date`, `time`, `place`, `cta`                   |
| `match-men`    | `opponent`             | `competition`, `stage`, `date`, `time`, `venue`, `note`  |
| `match-women`  | `opponent`             | same as above                                            |
| `result-men`   | `opponent`, `score`    | `outcome` (WIN/LOSS/DRAW), `competition`, `date`, `venue`, `note` |
| `result-women` | `opponent`, `score`    | same as above                                            |
| `hiring`       | `role`, `team`         | `body`, `requirements` (list), `contact`, `cta`          |
| `post`         | `title`                | `body`, `meta` (list), `cta`                             |

Common optional fields on every post: `style`, `photo`, `focus` (`center` / `top` / `bottom` / `"60% 20%"`),
`size` (`feed` 1080×1350 default, `square`, `story` 1080×1920), `kicker` (small top label), `tag` (overrides MEN/WOMEN), `name` (output filename).
`\n` in `title`/`role` forces a line break. `python dch.py types` prints this with hints.

## Usage

```bash
python dch.py render posts/match-men.json                  # default style (torn) → out/match-men--torn.html
python dch.py render posts/*.json --style riso --png       # all example posts, one style, PNGs
python dch.py render posts/result-women.json --style all   # one post, every style (compare)
python dch.py quick result-men --opponent DIHC --score 27-35 --outcome LOSS --photo photos/x.jpg --png
python dch.py quick hiring --role COACH --team "WOMEN'S TEAM" --body "Two sessions a week." --contact "DM us" --png
python dch.py new hiring > posts/hiring-gk.json            # skeleton to fill in
python dch.py gallery --png                                # everything → out/gallery.html
```

From Python:

```python
from dch import render
render({"type": "match-women", "opponent": "EDINBURGH", "date": "SAT 21.02", "time": "16:00",
        "venue": "GLASGOW", "photo": "photos/team.jpg"}, style="zine", png=True)
```

## Photos

- Put photos in `photos/`. Portrait or square works best; landscape is fine with `focus`.
- Every style re-processes the photo (B&W, duotone, threshold, halftone, tint) so a phone snap and a pro shot end up looking like the same campaign. You do not need to edit photos first.
- `focus` moves the crop: `top` for a face/jump shot, `center` for team photos, or any CSS `object-position` like `"30% 20%"`.
- No photo? Every style has a photo-less layout (`no-photo`) that fills the space with its own texture.

## Prompt-friendly

Paste this into any LLM together with what you want to post:

> Return only a JSON object for dch-social-kit. Fields: `type` (announcement | match-men | match-women | result-men | result-women | hiring | post),
> `style` (torn | spray | zine | riso | concrete | xerox), `photo` (path or empty), `focus` (top | center | bottom), `size` (feed | square | story),
> plus the type's fields: announcement → title, body, date, time, place, cta · match-* → opponent, competition, stage, date, time, venue · result-* → opponent, score "DCH-THEM", outcome, competition, note · hiring → role, team, body, requirements[], contact · post → title, body, meta[]. All text uppercase, short. Use `\n` in title for line breaks.

Save the answer as `posts/whatever.json` and run `python dch.py render posts/whatever.json --png`.

## Customising

- Colours, fonts and spacing live in `kit/base.css` (`--navy`, `--yellow`, `--sky`, `--paper`). Club name, handle and logo are the `CLUB` dict at the top of `dch.py`.
- A style is one CSS file in `kit/styles/`. Copy one, rename it, change what you like; it shows up in `dch.py styles` automatically. Styles only re-skin these classes: `.photo`, `.fx1/.fx2/.fx3` (texture layers), `.kicker`, `.tag`, `.title`, `.vs`, `.score`, `.meta`, `.text`, `.cta`, `.top`, `.bottom`.
- A post type is a small Python function in `dch.py` decorated with `@post_type(...)`; it returns HTML using the same classes.

## Layout

```
dch.py            CLI + Python API (single file)
kit/base.css      shared skeleton (fonts, sizes, photo plumbing)
kit/styles/*.css  one file per style
assets/           logo + bundled open-licence fonts (Roboto Condensed, Liberation Mono)
posts/            example JSON posts (one per type)
photos/           your photos (two AI-generated samples included; replace them)
out/              rendered html/png (git-ignored)
```

## Inspiration

Street Grit family: PSG Handball and NBA matchday hype graphics (torn paper, halftone), terrace / street-art posters (stencil, spray),
fanzine and risograph matchday prints, brutalist type-first scorelines, punk photocopy flyers. Trend write-ups on It's Nice That
and sports-design communities were used as reference for the 2024–25 "digital grunge" look.
