"""Check every page before it publishes. Usage: python3 _scripts/check.py"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PARTS = ("problem", "people", "system", "five-rs", "maps", "together", "trying", "organization", "cases")
BANNED = [
    r"\bdelv\w*", r"\bdiv(?:e|es|ing) in(?:to)?\b", r"\bleverag(?!e points?\b)\w*", r"\bcrucial\w*",
    r"\brobust\w*", r"\bseamless\w*", r"\bempower\w*", r"\bstreamlin\w*", r"\bhere[’']s why\b",
    r"\bnot just\b[^.]*\bbut\b", r"\bthink of it as\b",
]
SECTIONS = ["What you'll get out of this", "To write or talk about", "Sources", "Where this shows up"]
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF]")


def prose(text):
    text = re.sub(r"```\{=html\}.*?```", "", text, flags=re.S)
    text = re.sub(r"^---\n.*?\n---\n", "", text, count=1, flags=re.S)
    return text


def check(path):
    raw = path.read_text(encoding="utf-8")
    body = prose(raw)
    out = []
    words_only = re.sub(r"\]\([^)]*\)", "]", body)
    for pat in BANNED:
        out += [f"banned phrase: {m.group(0)!r}" for m in re.finditer(pat, words_only, re.I)]
    if EMOJI.search(body):
        out.append("emoji")
    if re.search(r"!(?!\[)", words_only):
        out.append("exclamation mark")
    for block in re.findall(r"(?:^(?:- |\d+\. ).*(?:\n(?!\n|- |\d+\. ).*)*\n?)+", body, re.M):
        items = re.findall(r"^(?:- |\d+\. )(.*)", block, re.M)
        if len(items) > 1 and all(i.startswith("**") for i in items):
            out.append(f"every item opens in bold: {items[0][:40]}")
    for target in re.findall(r"\]\((?!https?:|#|mailto:)([^)#]+)", raw):
        if not (path.parent / target).resolve().exists():
            out.append(f"broken link: {target}")
    if path.parent.name in PARTS and path.stem != "index":
        out += [f"missing section: {s}" for s in SECTIONS if f"## {s}" not in body]
        m = re.search(r"## To write or talk about\n(.*?)\n:::", body, re.S)
        n = len(re.findall(r"^- ", m.group(1), re.M)) if m else 0
        if not 2 <= n <= 3:
            out.append(f"{n} prompts, expected 2 or 3")
        if f"`{path.relative_to(ROOT)}`" not in (ROOT / "SOURCES.md").read_text(encoding="utf-8"):
            out.append("no entry in SOURCES.md")
    return out


bad = 0
pages = sorted(p for p in ROOT.rglob("*.qmd") if "_site" not in p.parts)
for page in pages:
    for problem in check(page):
        bad += 1
        print(f"{page.relative_to(ROOT)}: {problem}")
print(f"{len(pages)} pages checked, {bad} problems")
sys.exit(bool(bad))
