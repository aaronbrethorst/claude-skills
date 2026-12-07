#!/usr/bin/env python3
"""List candidate UI smells in front-end source or plain text.

Usage:
    smell_scan.py <path> [<path> ...] [--json] [--text]

Each path is a file or a directory. Directories are walked for front-end
source files; node_modules, build output and lockfiles are skipped.

--text  Treat every file as rendered page text (for example the innerText
        of a built page). Only the copy checks run, and they run on every
        line, with no attempt to tell code from prose.
--json  Print machine-readable results.

Every hit is a candidate for a person or model to judge. A clean scan does
not mean the interface is good: this script cannot see layout or meaning.
"""

import argparse
import json
import re
import sys
from pathlib import Path

SOURCE_EXT = {
    ".jsx", ".tsx", ".js", ".ts", ".mjs", ".html", ".htm", ".css", ".scss",
    ".vue", ".svelte", ".astro", ".erb", ".md", ".mdx",
}
SKIP_DIRS = {
    "node_modules", "dist", "build", ".next", ".git", ".vite", "coverage",
    "out", ".turbo", ".cache", "vendor",
}
STYLE_EXT = {".css", ".scss"}

EMOJI = re.compile(
    "[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F000-\U0001F2FF"
    "\U00002B50\U00002B06\U00002705\U0000231A\U0000231B\U000023E9-\U000023F3]"
)

I = re.IGNORECASE

# (smell id, label, regex, where) where is "style", "copy" or "any".
# "copy" checks skip stylesheet files in source mode and are the only checks
# run in --text mode.
CHECKS = [
    ("eyebrow", "decorative // or numbered label",
     re.compile(r"(>|['\"`])\s*//\s*\w|(>|['\"`])\s*0\d\s*[—–/·|]\s*\w"), "copy"),
    ("eyebrow", "uppercase + letter-spacing label",
     re.compile(r"\buppercase\b.*\btracking-(wide|wider|widest|\[)|"
                r"\btracking-(wide|wider|widest|\[).*\buppercase\b"), "any"),
    ("eyebrow", "text-transform: uppercase",
     re.compile(r"text-?transform\s*:\s*['\"]?uppercase", I), "any"),

    ("leakage", "names the tech stack or architecture",
     re.compile(r"\b(built with|powered by|made with|client[- ]side|server[- ]side|"
                r"in (your|the|this) browser|browser only|on this device only|locally in|local storage|"
                r"no backend|no server|no database|webassembly|wasm\b|"
                r"react hooks?|vite\b|tailwind|next\.js|typescript)", I), "copy"),
    ("leakage", "localStorage named in copy",
     re.compile(r"(?<![.\w])localStorage(?!\s*[.\[(),;=:])"), "copy"),
    ("leakage", "announces what it left out",
     re.compile(r"\bno (fluff|gimmicks|bloat|clutter|nonsense|bs|bullshit|buzzwords|"
                r"dark patterns)\b|\bjust (your )?tasks\b", I), "copy"),

    ("telemetry", "status word that is probably always true",
     re.compile(r"\b(LIVE|SYNCED|VERIFIED|ONLINE|ACTIVE|OPERATIONAL|SYSTEM READY)\b|"
                r"\ball systems (operational|normal|go)\b", 0), "copy"),
    ("telemetry", "pulsing or pinging animation",
     re.compile(r"\banimate-(pulse|ping)\b|@keyframes\s+[\w-]*(pulse|ping|glow|blink|"
                r"breathe)|animation(Name)?\s*:\s*['\"]?[\w-]*(pulse|ping|glow|blink)", I),
     "any"),

    ("purple", "indigo / violet / purple hue",
     re.compile(r"#(6366f1|4f46e5|4338ca|818cf8|8b5cf6|7c3aed|6d28d9|a78bfa|a855f7|"
                r"9333ea|c084fc|d946ef)\b|"
                r"\b(indigo|violet|purple|fuchsia)-(\d{2,3})\b", I), "any"),
    ("gradient", "gradient",
     re.compile(r"\b(linear|radial|conic)-gradient\(|\bbg-(gradient|linear|radial|conic)-|"
                r"\bbg-clip-text\b|background-clip\s*:\s*text", I), "any"),
    ("gradient", "blur / glass effect",
     re.compile(r"backdrop-?filter|\bbackdrop-blur|\bblur-(2xl|3xl)\b|"
                r"filter\s*:\s*['\"]?blur\(", I), "any"),

    ("cards", "auto-fit card grid",
     re.compile(r"repeat\(\s*auto-(fit|fill)\s*,\s*minmax\(", I), "any"),

    ("copy", "marketing verb or adjective",
     re.compile(r"\b(elevate[sd]?|supercharge[sd]?|unleash(es|ed)?|streamline[sd]?|"
                r"empower(s|ed|ing)?|unlock(s|ed)?|transform(s|ed|ing)?|seamless(ly)?|"
                r"effortless(ly)?|intuitive|cutting[- ]edge|next[- ]gen(eration)?|"
                r"revolutioni[sz]e[sd]?|game[- ]chang\w+|world[- ]class|blazing(ly)?|"
                r"reimagine[sd]?|delightful(ly)?|frictionless|turbocharge[sd]?)\b"
                r"(?!\s*[:=(.])", I), "copy"),
    ("copy", "empty formula",
     re.compile(r"\b(it'?s )?not just (a|an|another)\b|\bmore than (just )?(a|an)\b|"
                r"\bsay goodbye to\b|\bwelcome back\b|\btake control of\b|"
                r"\bthe (future|power) of\b|\byour (command center|second brain)\b", I),
     "copy"),
    ("copy", "unverifiable social proof",
     re.compile(r"\btrusted by\b|\bloved by\b|\bjoin (over )?[\d,]+\+?|"
                r"\b[\d,.]+[km]?\+ (teams|users|customers|companies)\b", I), "copy"),

    ("tasteful", "editorial serif / mono pairing",
     re.compile(r"\b(Fraunces|Playfair|Cormorant|Instrument Serif|DM Serif|Newsreader|"
                r"EB Garamond|JetBrains Mono)\b", I), "any"),
    ("tasteful", "cream paper / terracotta / sage naming or hex",
     re.compile(r"#(fbf9f5|faf7f2|f9f6f0|f8f5ee|faf9f6|f5f1e8|fdfbf7|f7f3ec)\b|"
                r"\b(terracotta|oatmeal|parchment|sage|clay)\b", I), "any"),
]

SMELL_TITLES = {
    "eyebrow": "1. Monospace eyebrows and tactical furniture",
    "leakage": "2. Context leakage in copy",
    "telemetry": "3. Pulsing badges and fake telemetry",
    "purple": "4. Purple monoculture",
    "gradient": "4. Gradients, aurora blobs and glass",
    "cards": "5. Card grids",
    "emoji": "6. Emoji as icons",
    "copy": "7. Performative marketing copy",
    "tasteful": "8. The 'tasteful AI' look",
}

CODE_LINE = re.compile(r"^\s*(import |export \{|//|/\*|\*|const \w+ = require)")


def iter_files(paths):
    for raw in paths:
        p = Path(raw)
        if p.is_file():
            yield p
        elif p.is_dir():
            for f in sorted(p.rglob("*")):
                if not f.is_file() or f.suffix.lower() not in SOURCE_EXT:
                    continue
                if SKIP_DIRS.intersection(f.relative_to(p).parts):
                    continue
                if f.name.endswith(".min.js") or f.name.startswith("package-lock"):
                    continue
                yield f
        else:
            print(f"warning: {raw} not found", file=sys.stderr)


def scan_file(path, text_mode):
    hits = []
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError as exc:
        print(f"warning: {path}: {exc}", file=sys.stderr)
        return hits
    is_style = path.suffix.lower() in STYLE_EXT
    for n, line in enumerate(lines, 1):
        if len(line) > 2000:
            continue
        snippet = line.strip()[:160]

        def add(smell, label, match):
            hits.append({"smell": smell, "label": label, "file": str(path),
                         "line": n, "match": match, "snippet": snippet})

        m = EMOJI.search(line)
        if m:
            add("emoji", "emoji", m.group(0))
        for smell, label, rx, where in CHECKS:
            if text_mode and where != "copy":
                continue
            if not text_mode and where == "copy":
                if is_style or CODE_LINE.match(line):
                    continue
            m = rx.search(line)
            if m:
                add(smell, label, m.group(0).strip())
    return hits


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--text", action="store_true")
    args = ap.parse_args()

    hits = []
    count = 0
    for f in iter_files(args.paths):
        count += 1
        hits.extend(scan_file(f, args.text))

    by_smell = {}
    for h in hits:
        by_smell.setdefault(h["smell"], []).append(h)

    if args.json:
        json.dump({"files_scanned": count,
                   "counts": {k: len(v) for k, v in by_smell.items()},
                   "hits": hits}, sys.stdout, indent=2, ensure_ascii=False)
        print()
        return

    print(f"Scanned {count} file(s): {len(hits)} candidate(s).")
    for smell, title in SMELL_TITLES.items():
        group = by_smell.get(smell)
        if not group:
            continue
        print(f"\n{title} ({len(group)})")
        for h in group:
            print(f"  {h['file']}:{h['line']}  [{h['label']}: {h['match']}]")
            print(f"      {h['snippet']}")
    if hits:
        print("\nEach hit is a candidate. Keep the ones with a motive, fix the rest.")
    else:
        print("No candidates. The scanner cannot see layout or meaning, "
              "so still go through the checklist.")


if __name__ == "__main__":
    main()
