#!/usr/bin/env python3
"""Build a deck of agent and skill cards from YAML files.

    uv run build.py                      check every card and build dist/
    uv run build.py new agent "Name"     create a new agent card to fill in
    uv run build.py new skill "Name"     create a new skill card to fill in
    uv run --group export build.py export
                                         build, then write PNGs and a print PDF

One YAML file in cards/ is one card. Colours, elements, classes and print
sizes live in deck.yaml. Layout lives in templates/ and static/cards.css.
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
import unicodedata
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markupsafe import Markup

ROOT = Path(__file__).resolve().parent
CARDS = ROOT / "cards"
IMAGES = ROOT / "images"
DIST = ROOT / "dist"
EXPORT = ROOT / "export"

# Design size of each card in CSS pixels. Must match static/cards.css.
DESIGN = {"agent": (800, 1120), "skill": (560, 784)}

REQUIRED = {
    "agent": ["name", "role", "class", "autonomy", "trigger", "tools",
              "moves", "strong", "weak", "guardrail"],
    "skill": ["name", "element", "summary", "load_when", "step", "always",
              "watch_out"],
}

# Longest text that fits the layout comfortably, in characters. Going over is
# a warning. `export` measures the real layout and is the final word.
LIMITS = {
    "agent": {"name": 18, "strong": 62, "weak": 62, "guardrail": 60},
    "skill": {"name": 17, "summary": 85, "load_when": 30, "always": 30,
              "watch_out": 50},
}
MOVE_LIMITS = {"name": 20, "text": 95}

PX_PER_MM = 96 / 25.4
A4 = (210, 297)
GAP_MM = 4


class Report:
    """Collects problems so that one run shows all of them."""

    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, where: str, text: str) -> None:
        self.errors.append(f"{where}: {text}")

    def warn(self, where: str, text: str) -> None:
        self.warnings.append(f"{where}: {text}")

    def show(self) -> None:
        for line in self.warnings:
            print(f"  warning  {line}")
        for line in self.errors:
            print(f"  ERROR    {line}")


# ---------------------------------------------------------------- loading

def slugify(name: str) -> str:
    text = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def load_config() -> dict:
    config = yaml.safe_load((ROOT / "deck.yaml").read_text(encoding="utf-8"))
    for name, element in config["elements"].items():
        icon = ROOT / "static" / "icons" / f"{element['icon']}.svg"
        if not icon.is_file():
            sys.exit(f"deck.yaml: element '{name}' needs the icon {icon.relative_to(ROOT)}")
        element["svg"] = Markup(icon.read_text(encoding="utf-8").strip())
    return config


def load_cards(config: dict, report: Report) -> list[dict]:
    cards = []
    for path in sorted(CARDS.rglob("*.yaml")):
        where = str(path.relative_to(ROOT))
        try:
            card = yaml.safe_load(path.read_text(encoding="utf-8"))
        except yaml.YAMLError as exc:
            report.error(where, f"not valid YAML ({' '.join(str(exc).split())})")
            continue
        if not isinstance(card, dict) or card.get("type") not in DESIGN:
            report.error(where, f"'type' must be one of: {', '.join(DESIGN)}")
            continue
        card["slug"] = path.stem
        if check_card(card, where, config, report):
            cards.append(card)

    seen: dict[str, str] = {}
    for card in cards:
        if card["slug"] in seen:
            report.error(card["slug"], "two cards share this file name")
        seen[card["slug"]] = card["name"]

    order = list(DESIGN)
    cards.sort(key=lambda c: (order.index(c["type"]), c.get("number") or 9999, c["slug"]))
    return cards


# --------------------------------------------------------------- checking

def check_card(card: dict, where: str, config: dict, report: Report) -> bool:
    """Check one card and fill in defaults. Returns False if it can't be built."""
    before = len(report.errors)
    kind = card["type"]

    for field in REQUIRED[kind]:
        if card.get(field) in (None, "", []):
            report.error(where, f"'{field}' is missing")
    if len(report.errors) > before:
        return False

    for field, limit in LIMITS[kind].items():
        check_length(where, field, card[field], limit, report)

    card.setdefault("number", None)
    if card["number"] is not None and not isinstance(card["number"], int):
        report.error(where, "'number' must be a whole number, such as 3")
    card.setdefault("copies", 1)
    if not isinstance(card["copies"], int) or card["copies"] < 0:
        report.error(where, "'copies' must be 0 or more")

    if kind == "agent":
        check_agent(card, where, config, report)
    else:
        check_skill(card, where, config, report)
    check_image(card, where, report)
    return len(report.errors) == before


def check_length(where: str, field: str, value: object, limit: int, report: Report) -> None:
    length = len(str(value))
    if length > limit:
        report.warn(where, f"'{field}' has {length} characters, {limit} fit comfortably")


def check_agent(card: dict, where: str, config: dict, report: Report) -> None:
    if card["class"] not in config["classes"]:
        report.error(where, f"unknown class '{card['class']}', "
                            f"use one of: {', '.join(config['classes'])}")
    else:
        card["accent"] = config["classes"][card["class"]]

    top = config["max_autonomy"]
    if not isinstance(card["autonomy"], int) or not 0 <= card["autonomy"] <= top:
        report.error(where, f"'autonomy' must be a whole number from 0 to {top}")

    if isinstance(card["tools"], str):
        card["tools"] = [card["tools"]]
    if not isinstance(card["moves"], list) or not all(isinstance(m, dict) for m in card["moves"]):
        report.error(where, "'moves' must be a list, each with name, cost, text and power")
        return

    need: dict[str, int] = {}
    valid = True
    for number, move in enumerate(card["moves"], 1):
        label = f"{where}, move {number}"
        for field in ("name", "cost", "text", "power"):
            if move.get(field) in (None, "", []):
                report.error(label, f"'{field}' is missing")
                valid = False
        if not valid:
            continue
        for field, limit in MOVE_LIMITS.items():
            check_length(label, field, move[field], limit, report)
        if isinstance(move["cost"], str):
            move["cost"] = [move["cost"]]
        for element in move["cost"]:
            if element not in config["elements"]:
                report.error(label, f"unknown element '{element}', "
                                    f"use: {', '.join(config['elements'])}")
                valid = False
        for element in set(move["cost"]):
            need[element] = max(need.get(element, 0), move["cost"].count(element))
    if not valid:
        return

    # Skills stay attached, so an agent needs the most expensive use of each
    # element, not the sum over its moves.
    total = sum(need.values())
    if total > config["slots"]:
        detail = ", ".join(f"{n} {e}" for e, n in need.items())
        report.warn(where, f"needs {total} skills to play every move ({detail}), "
                           f"but an agent has {config['slots']} slots")
    rule = config.get("supervision") or {}
    if need.get(rule.get("element")) and not any(need.get(e) for e in rule["needs_one_of"]):
        report.warn(where, f"has {rule['element']} but no "
                           f"{' or '.join(rule['needs_one_of'])}: nobody supervises it")


def check_skill(card: dict, where: str, config: dict, report: Report) -> None:
    if card["element"] not in config["elements"]:
        report.error(where, f"unknown element '{card['element']}', "
                            f"use one of: {', '.join(config['elements'])}")
    else:
        card["accent"] = config["elements"][card["element"]]["color"]
    step = card["step"]
    if not isinstance(step, dict) or len(step) != 1:
        report.error(where, "'step' must be one verb and its object, such as  read: docs/x.md")
    else:
        card["step_verb"], card["step_text"] = next(iter(step.items()))
        check_length(where, "step", card["step_text"], 30, report)


def check_image(card: dict, where: str, report: Report) -> None:
    card.setdefault("image_alt", "")
    card.setdefault("image_zoom", 1)
    card.setdefault("image_position", "50% 50%")
    name = card.get("image")
    if name and not (IMAGES / name).is_file():
        report.warn(where, f"images/{name} not found, using a placeholder")
        name = None
    elif name and not card["image_alt"]:
        report.warn(where, "'image_alt' is empty, describe the picture for screen readers")
    card["image"] = name


# --------------------------------------------------------------- building

def print_sheets(cards: list[dict], config: dict, size: str) -> list[dict]:
    """Lay cards out on A4, one kind of card per page, at the chosen size."""
    sheets = []
    for kind, (px_w, px_h) in DESIGN.items():
        w = config["print_sizes"][size] * px_w / DESIGN["agent"][0]
        h = w * px_h / px_w

        def fit(page: tuple[int, int]) -> tuple[int, int]:
            return (int((page[0] - 10 + GAP_MM) // (w + GAP_MM)),
                    int((page[1] - 10 + GAP_MM) // (h + GAP_MM)))

        portrait, landscape = fit(A4), fit(A4[::-1])
        wide = landscape[0] * landscape[1] > portrait[0] * portrait[1]
        cols, rows = landscape if wide else portrait
        if cols * rows == 0:
            sys.exit(f"deck.yaml: print size '{size}' does not fit on A4")
        queue = [c for c in cards if c["type"] == kind for _ in range(c["copies"])]
        for start in range(0, len(queue), cols * rows):
            sheets.append({
                "cards": queue[start:start + cols * rows], "cols": cols,
                "page": "landscape" if wide else "portrait",
                "w": round(w, 3), "h": round(h, 3),
                "scale": round(w * PX_PER_MM / px_w, 5),
            })
    return sheets


def build(size: str) -> tuple[list[dict], dict]:
    report = Report()
    config = load_config()
    if size not in config["print_sizes"]:
        sys.exit(f"Unknown print size '{size}', use: {', '.join(config['print_sizes'])}")
    cards = load_cards(config, report)
    report.show()
    if report.errors:
        sys.exit(f"\nNothing built: fix {len(report.errors)} error(s) first.")
    if not cards:
        sys.exit("No cards found in cards/.")

    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=True,
                      undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)
    env.globals.update(deck=config, design=DESIGN)

    shutil.rmtree(DIST, ignore_errors=True)
    (DIST / "cards").mkdir(parents=True)
    (DIST / "images").mkdir()
    shutil.copy(ROOT / "static" / "cards.css", DIST / "cards.css")
    for name in {c["image"] for c in cards if c["image"]}:
        target = DIST / "images" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(IMAGES / name, target)

    def write(path: str, template: str, **data: object) -> None:
        (DIST / path).write_text(env.get_template(template).render(**data), encoding="utf-8")

    write("index.html", "gallery.html", cards=cards, root="")
    write("print.html", "print.html", sheets=print_sheets(cards, config, size), root="")
    for card in cards:
        write(f"cards/{card['slug']}.html", "single.html", card=card, root="../")

    counts = ", ".join(f"{sum(c['type'] == k for c in cards)} {k}" for k in DESIGN)
    print(f"Built {len(cards)} cards ({counts}). Open dist/index.html")
    return cards, config


# -------------------------------------------------------------- exporting

def export(cards: list[dict], size: str) -> None:
    try:
        from playwright.sync_api import Error, sync_playwright
    except ImportError:
        sys.exit("Export needs a browser engine:\n"
                 "  uv run --group export playwright install chromium\n"
                 "  uv run --group export build.py export")

    # One folder per kind of card, rebuilt each time so renamed cards leave nothing behind.
    shutil.rmtree(EXPORT / "png", ignore_errors=True)
    for kind in DESIGN:
        (EXPORT / "png" / f"{kind}s").mkdir(parents=True)
    too_full = []
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Error as exc:
            sys.exit(f"Could not start the browser. Try: uv run --group export playwright install chromium\n{exc}")
        page = browser.new_page(device_scale_factor=2, viewport={"width": 900, "height": 1200})
        for card in cards:
            page.goto((DIST / "cards" / f"{card['slug']}.html").as_uri())
            page.wait_for_load_state("networkidle")
            element = page.locator(".card")
            # Text pushes the picture smaller first, then spills off the card.
            full = element.evaluate(
                "c => c.scrollHeight > c.clientHeight + 1 || c.scrollWidth > c.clientWidth + 1"
                " || c.querySelector('.art').clientHeight < c.clientHeight * 0.2")
            if full:
                too_full.append(card["slug"])
            element.screenshot(path=EXPORT / "png" / f"{card['type']}s" / f"{card['slug']}.png", omit_background=True)
        page.goto((DIST / "print.html").as_uri())
        page.wait_for_load_state("networkidle")
        pdf = EXPORT / f"deck-{size}.pdf"
        page.pdf(path=pdf, prefer_css_page_size=True, print_background=True)
        browser.close()

    for slug in too_full:
        print(f"  warning  {slug}: too much text, shorten it")
    print(f"Exported {len(cards)} PNGs and {pdf.relative_to(ROOT)}")


# --------------------------------------------------------------- new card

def new_card(kind: str, name: str) -> None:
    slug = slugify(name)
    if not slug:
        sys.exit("The name needs at least one letter or digit.")
    path = CARDS / f"{kind}s" / f"{slug}.yaml"
    if any(p.stem == slug for p in CARDS.rglob("*.yaml")):
        sys.exit(f"A card called {slug} already exists.")
    numbers = []
    for other in path.parent.glob("*.yaml"):
        number = (yaml.safe_load(other.read_text(encoding="utf-8")) or {}).get("number")
        if isinstance(number, int):
            numbers.append(number)
    text = (ROOT / "templates" / f"new-{kind}.yaml").read_text(encoding="utf-8")
    quoted = '"' + name.replace("\\", "\\\\").replace('"', '\\"') + '"'
    text = (text.replace("__NAME__", quoted).replace("__SLUG__", slug)
                .replace("__NUMBER__", str(max(numbers, default=0) + 1)))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    print(f"Created {path.relative_to(ROOT)}\n"
          f"Edit it, save a picture as images/{slug}.jpg, then run: uv run build.py")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a deck of agent and skill cards.")
    sub = parser.add_subparsers(dest="command")
    for name, text in (("build", "check the cards and build dist/ (the default)"),
                       ("export", "build, then write PNGs and a print PDF")):
        command = sub.add_parser(name, help=text)
        command.add_argument("--size", default="workshop",
                             help="print size from deck.yaml (default: workshop)")
    command = sub.add_parser("new", help="create a new card to fill in")
    command.add_argument("kind", choices=list(DESIGN))
    command.add_argument("name")
    args = parser.parse_args()

    if args.command == "new":
        new_card(args.kind, args.name)
        return
    size = getattr(args, "size", "workshop")
    cards, _ = build(size)
    if args.command == "export":
        export(cards, size)


if __name__ == "__main__":
    main()
