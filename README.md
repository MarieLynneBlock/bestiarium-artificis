# ![Bestiarium Artificis. Mostly tame.](.github/assets/banner.png)

A bestiary of AI agents: collectible cards for the agents and the skills they
carry. One YAML file is one card. A Python script checks the cards and builds
HTML, PNGs and print sheets.

## Start

Needs [uv](https://docs.astral.sh/uv/). It installs Python 3.10 or newer and
the dependencies on the first run.

```bash
uv run build.py
```

Open `dist/index.html` to see the deck.

## Add a card

```bash
uv run build.py new agent "Incident Owl"
uv run build.py new skill "Glossglobe"
```

1. Fill in the new file in `cards/`.
2. Save its picture in `images/` under the name the file gives.
3. Run `uv run build.py`.

No picture yet? The card builds with a placeholder.

If a text contains a colon followed by a space, put the whole text in quotes:
`weak: "One thing: this"`.

## Export PNG and PDF

This needs a browser engine, installed once:

```bash
uv run --group export playwright install chromium
```

```bash
uv run --group export build.py export                 # workshop size, readable across a table
uv run --group export build.py export --size pocket   # skills are 63 x 88 mm, standard sleeves
```

Files land in `export/`: the PDF, and one PNG per card in `export/png/agents/`
and `export/png/skills/`. That PNG folder is rebuilt on every export. Print at 100%, not "fit to page". Without Playwright,
open `dist/print.html` in Chrome or Edge and print it with background graphics on.

`copies` in a card's file sets how many are printed. Use 0 to leave it out.

## What the script checks

Errors stop the build:

- missing fields
- unknown classes or elements
- invalid YAML

Warnings do not:

- text that is probably too long
- a missing picture or picture description
- an agent that needs more skills than it has slots
- an agent with Action but no Check or Human, so nobody supervises it

`export` also measures each finished card and warns if the text crowds the picture.

## Where things are

| Change | File |
|---|---|
| Card content | `cards/agents/*.yaml`, `cards/skills/*.yaml` |
| Colours, classes, elements, slots, print sizes | `deck.yaml` |
| Fonts, spacing, sizes | `static/cards.css` |
| Card layout | `templates/_card.html` |
| Element icons | `static/icons/*.svg` |

`dist/` is rebuilt from scratch on every run, so do not edit files there.

## Picture prompts (Midjourney)

Keep the second half identical for every card, so the deck stays one family.

Agent, a creature:

```
[creature and what it is doing], [one prop], a tiny copper beetle [where it is]. [Three words] expression. Dark blue-grey night workshop, faint horizontal bands of light in the background, warm amber rim light on the face. Full body, side view, centred with space around it. Detailed storybook creature illustration, painterly texture, crisp silhouette, cinematic lighting --ar 12:5 --style raw --stylize 250 --sref [Pangolint image URL] --no text, letters, numbers, logo, watermark, border, card frame
```

Skill, an object and never a creature:

```
[object on a wooden workbench], glowing [element colour], a tiny copper beetle [where it is]. Dark blue-grey night workshop, faint horizontal bands of light in the background, warm amber rim light. Single object centred, no characters. Detailed storybook illustration, ink outlines, painterly texture, crisp silhouette, cinematic lighting --ar 13:8 --style raw --stylize 250 --sref [Pangolint image URL] --no text, letters, numbers, logo, watermark, border, people
```

If a picture has a fake signature in a corner, crop it with `image_zoom` and
`image_position`. `cards/skills/testwork.yaml` shows how.
