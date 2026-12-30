# Bestiarium Artificis

This is a small Python/Jinja static-site generator for collectible agent and skill cards.

This book has its own git repository and GitHub remote. Commit and push from this folder only, and never add it to the parent `bibliotheca` repository.

## Build and export

- Python 3.10+ is required. Dependencies are managed with uv in `pyproject.toml` and `uv.lock`; there is no `requirements.txt`.
- Install dependencies: `uv sync` (optional, `uv run` does it on demand)
- Build and validate the deck: `uv run build.py`
- Create card scaffolds: `uv run build.py new agent "Name"` or `uv run build.py new skill "Name"`
- Export PNG/PDF: `uv run --group export build.py export --size workshop` or `uv run --group export build.py export --size pocket`
- Playwright export setup: `uv run --group export playwright install chromium`
- Add a dependency with `uv add <package>`, and commit `uv.lock` with it.

There is no separate test or lint suite. `uv run build.py` validates every card and is the relevant check. It rebuilds `dist/` from scratch.

- Check: `uv run build.py`

## Architecture

- `build.py` loads `deck.yaml`, validates YAML cards, and renders Jinja templates into `dist/`.
- `cards/agents/*.yaml` and `cards/skills/*.yaml` contain card data.
- `deck.yaml` defines shared classes, elements, slots, supervision rules, and print sizes.
- `templates/_card.html` is the shared card layout; `gallery.html`, `single.html`, and `print.html` provide the output pages.
- `static/cards.css` controls both screen and print rendering.
- `images/` supplies card art; missing images use a placeholder in the build.

## Card conventions

- Add content only to `cards/` and matching `images/`; do not edit generated `dist/` or `export/`.
- Agent YAML must use `type: agent`; skill YAML must use `type: skill`.
- Give every new card a coined, one-word name, as the existing agents have: Pangolint, Specstork, Triager, Weavertest. Blend the animal and the job for an agent, and the pictured object and the job for a skill, such as Proofscale for the MLflow skill. Never use a plain label or the bare name of the tool it wraps; name the real tool in the card text instead. Use the `card-authoring` skill for the details.
- Agent classes and skill elements must match entries in `deck.yaml`.
- Agent moves use element names from `deck.yaml` as `cost` values.
- Skill `step` must be a mapping containing exactly one verb/object pair.
- Preserve `image_alt` for images and use `image_zoom`/`image_position` to crop unwanted signatures.
- Quote YAML text that contains a colon followed by a space.
- Keep card text within the layout limits reported by the build; warnings should be addressed before export.
