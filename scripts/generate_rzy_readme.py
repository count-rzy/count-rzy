#!/usr/bin/env python3
"""Rebuild RZY Hybrid's compact, self-contained SVG badges and README offline.

The cache under assets/rzy-logo-source contains the original logo bytes from the
original README URLs (SVG verbatim, PNG encoded as .png.b64). No icon replacement.

    python scripts/generate_rzy_readme.py
    python scripts/generate_rzy_readme.py --check

No network, git, push, workflow or background operations.
"""
from __future__ import annotations

import argparse
import base64
import html
import json
import math
import re
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
COLORS = {'red': '#F04462', 'blue': '#478FE4', 'gold': '#D9AD48', 'steel': '#6C91C6'}
GROUPS = [('Frontend', 'frontend', 'red'),
          ('Backend & Data', 'backend', 'blue'),
          ('Tools', 'tools', 'steel'),
          ('AI Tools', 'ai', 'gold')]
TITLES = [('01', 'TECH ARSENAL', 'red'),
          ('02', 'AI TOOLS', 'gold'),
          ('03', 'AI EXPERTISE', 'gold'),
          ('04', 'DEVELOPMENT', 'blue'),
          ('05', 'CONNECT', 'steel')]
HEADING = re.compile(r'<h2 id="rzy-section-(\d\d)">.*?</h2>', re.S)


def slug(value: str) -> str:
    return re.sub(r'[^a-z0-9]+', '-', value.lower()).strip('-')


def escape(value: str) -> str:
    return html.escape(value, quote=True)


def svg(width: int, height: int, body: str, title: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title)}">\n'
            f'<title>{escape(title)}</title>\n{body}\n</svg>\n')


def gear_path(cx: int, cy: int, rad: int = 12) -> str:
    pts = []
    for i in range(40):
        a = i * math.pi / 20
        r = rad + (3 if i % 4 in (1, 2) else -2)
        pts.append(f'{cx + math.cos(a)*r:.2f},{cy + math.sin(a)*r:.2f}')
    return 'M' + ' L'.join(pts) + ' Z'


def header(n: str, name: str, color: str) -> str:
    # 62px, down from 92px. Preserve the industrial style but give the tech room.
    border = (f'<rect x="1" y="1" width="718" height="60" rx="7" '
              f'fill="#0A1630" stroke="{color}" stroke-opacity=".76" stroke-width="1.4"/>')
    accents = (f'<path d="M1 11V51" stroke="{color}" stroke-width="5"/>'
               f'<path d="M17 53H132" stroke="{color}" stroke-width="2.5"/>'
               f'<path d="M604 10H692L708 25" fill="none" stroke="{color}" stroke-opacity=".45"/>')
    label = (f'<text x="22" y="40" fill="#F1F5FC" '
             f'font-family="DejaVu Sans Mono,monospace" font-size="25" '
             f'letter-spacing=".4">{escape(n)} // {escape(name)}</text>')
    g = (f'<path d="{gear_path(676,32,10)}" stroke="{color}" stroke-width="1.4" fill="#0F2442"/>'
         f'<circle cx="676" cy="32" r="5" stroke="{color}" stroke-width="1" fill="#0B152C"/>')
    return svg(720, 62, border + accents + label + g, f'{n} // {name}')


def category(name: str, color: str, hint: str = '') -> str:
    body = (f'<path d="M1 1H719V48H1Z" stroke="{color}" stroke-width="1.2" '
            f'stroke-opacity=".63" fill="#09152B"/>'
            f'<path d="M1 2H95" stroke="{color}" stroke-width="3"/>'
            f'<text x="18" y="32" font-family="DejaVu Sans Mono,monospace" '
            f'font-size="25" fill="{color}">{escape(name)}</text>')
    if hint:
        body += (f'<text x="695" y="33" font-family="DejaVu Sans Mono,monospace" '
                 f'font-size="12" text-anchor="end" fill="#879BB9">{escape(hint)}</text>')
    return svg(720, 49, body, name)


def source_path(group_key: str, name: str, url: str) -> Path:
    ext = '.png.b64' if url.endswith('.png') else '.svg'
    return ROOT / 'assets' / 'rzy-logo-source' / f'{group_key}-{slug(name)}{ext}'


def badge(name: str, color: str, source: Path, is_ai: bool) -> str:
    # Atomic badge, not a separate icon + label pair. GitHub can wrap whole badges.
    width = 51 + len(name) * 10
    height = 36
    mime = 'image/png' if source.name.endswith('.png.b64') else 'image/svg+xml'
    if mime == 'image/png':
        encoded = ''.join(source.read_text(encoding='ascii').split())
        # Validate source before embedding it in the published SVG.
        if not base64.b64decode(encoded).startswith(b'\x89PNG\r\n\x1a\n'):
            raise ValueError(f'Invalid PNG source: {source}')
    else:
        original = source.read_bytes()
        ET.fromstring(original)
        encoded = base64.b64encode(original).decode('ascii')
    background = '#101C32' if is_ai else '#E4EEF5'
    body = (f'<rect x="1" y="1" width="{width-2}" height="34" rx="5" '
            f'fill="#0A152C" stroke="{color}" stroke-width="1.7"/>'
            f'<path d="M7 2H{min(width-8,73)}" stroke="{color}" stroke-width="2" opacity=".82"/>'
            f'<rect x="5" y="5" width="27" height="26" rx="4" fill="{background}"/>'
            f'<image x="8" y="8" width="21" height="20" '
            f'href="data:{mime};base64,{encoded}"/>'
            f'<text x="40" y="24.5" fill="{color if is_ai else "#EEF3FD"}" '
            f'font-size="15" font-family="DejaVu Sans Mono,monospace">{escape(name)}</text>')
    return svg(width, height, body, name)


def heading(n: str, name: str) -> str:
    return (f'<h2 id="rzy-section-{n}"><img src="./assets/rzy-section-{n}.svg" '
            f'width="100%" alt="{n} // {name}" /></h2>\n\n')


def section_content(readme: str) -> tuple[str, dict[str, str]]:
    hits = list(HEADING.finditer(readme))
    if [m.group(1) for m in hits] != [row[0] for row in TITLES]:
        raise ValueError('Expected current five-section README in order 01..05')
    prefix = readme[:hits[0].start()]
    out = {}
    for idx, m in enumerate(hits):
        end = hits[idx+1].start() if idx + 1 < len(hits) else len(readme)
        out[m.group(1)] = readme[m.end():end]
    return prefix, out


def compose(readme: str, manifest: dict) -> str:
    intro, old = section_content(readme)
    parts = [intro.rstrip() + '\n\n', heading('01', 'TECH ARSENAL')]
    for name, key, _color in GROUPS[:3]:
        parts.append(f'<img src="./assets/rzy-category-{key}.svg" width="100%" alt="{escape(name)}" />\n\n')
        parts.append('<p align="left">\n')
        parts.append('\n'.join(f'<img src="./assets/rzy-badge-{key}-{slug(it["name"])}.svg" '
                               f'height="36" alt="{escape(it["name"])}" title="{escape(it["name"])}" />'
                               for it in manifest['logo_groups'][name]))
        parts.append('\n</p>\n\n')
    parts.append(heading('02', 'AI TOOLS'))
    parts.append('<p align="left">\n')
    parts.append('\n'.join(f'<img src="./assets/rzy-badge-ai-{slug(it["name"])}.svg" '
                           f'height="36" alt="{escape(it["name"])}" title="{escape(it["name"])}" />'
                           for it in manifest['logo_groups']['AI Tools']))
    parts.append('\n</p>\n\n')
    parts.append(heading('03', 'AI EXPERTISE'))
    parts.append(old['03'].strip() + '\n\n')
    parts.append(heading('04', 'DEVELOPMENT'))
    for i, item in enumerate(manifest['development']):
        key = ['frontend','backend','engineering-workflow'][i]
        parts.append(f'<img src="./assets/rzy-dev-{key}.svg" width="100%" '
                     f'alt="{escape(item["name"])}" />\n\n')
        parts.append(f'**Stack:** {item["stack"]}\n\n')
        parts.append(f'**Focus:** {item["focus"]}\n\n')
    parts.append(heading('05', 'CONNECT'))
    parts.append(old['05'].strip() + '\n')
    return ''.join(parts)


def generate(root: Path, readme: str, manifest: dict) -> dict[str, str]:
    global ROOT
    ROOT = root
    result = {}
    for n, name, color in TITLES:
        result[f'assets/rzy-section-{n}.svg'] = header(n, name, COLORS[color])
    for name, key, color in GROUPS[:3]:
        result[f'assets/rzy-category-{key}.svg'] = category(name.upper(), COLORS[color])
    for name, key, color in GROUPS:
        for it in manifest['logo_groups'][name]:
            src = re.search(r'\bsrc="([^"]+)"', it['tag']).group(1)
            file = source_path(key, it['name'], src)
            if not file.exists():
                raise FileNotFoundError(f'Missing original logo cache: {file}')
            out_path = f'assets/rzy-badge-{key}-{slug(it["name"])}.svg'
            result[out_path] = badge(it['name'], COLORS[color], file, key == 'ai')
    for i, it in enumerate(manifest['development']):
        key = ['frontend','backend','engineering-workflow'][i]
        result[f'assets/rzy-dev-{key}.svg'] = category(it['name'].upper(), COLORS['blue'])
    result['README.md'] = compose(readme, manifest)
    for key, contents in result.items():
        if key.endswith('.svg'):
            ET.fromstring(contents)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    root = args.root.resolve()
    theme = json.loads((root / 'scripts/rzy-theme.json').read_text(encoding='utf-8'))
    for key in COLORS:
        color = theme.get(key, COLORS[key])
        if not re.fullmatch(r'#[A-Fa-f0-9]{6}', color):
            raise ValueError(f'Invalid color: {key}')
        COLORS[key] = color
    manifest = json.loads((root / 'scripts/rzy-content.json').read_text(encoding='utf-8'))
    readme = (root / 'README.md').read_text(encoding='utf-8')
    generated = generate(root, readme, manifest)
    dirty = []
    for rel, content in generated.items():
        target = root / rel
        if not target.exists() or target.read_text(encoding='utf-8') != content:
            dirty.append(rel)
            if not args.check:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding='utf-8')
    print(f'{"Outdated" if args.check else "Updated"}: {len(dirty)} file(s)')
    if args.check and dirty:
        raise SystemExit(1)


if __name__ == '__main__':
    main()