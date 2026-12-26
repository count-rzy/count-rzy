#!/usr/bin/env python3
"""Build RZY Hybrid GitHub-safe SVG badges and design-lab concepts offline.

Production: python scripts/generate_rzy_readme.py
Validation: python scripts/generate_rzy_readme.py --check
Optional concepts: python scripts/generate_rzy_readme.py --lab

Deterministic renderer, not an AI model. Concept diversity is assessed separately
by contrasting layout structure and human review, not by random colour changes.
Original logo bytes remain embedded unchanged in each resulting SVG badge.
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
DEFAULT_COLORS = {'red': '#FF4D73', 'blue': '#3D8BFF', 'gold': '#D8B04C', 'steel': '#7596C2', 'violet': '#B77AFF', 'teal': '#36D6C0'}
COLORS = DEFAULT_COLORS.copy()
GROUPS = [('Frontend', 'frontend', 'red'),
          ('Creative Engineering', 'creative', 'violet'),
          ('Backend & Data', 'backend', 'blue'),
          ('Deployment & CI/CD', 'deployment', 'teal'),
          ('Tools', 'tools', 'steel'),
          ('AI Tools', 'ai', 'gold')]
BADGE_HEIGHT = 30
# Intentional line groups: related tools stay together; narrow screens naturally wrap.
BADGE_ROWS = {
    'Frontend': (4, 5),
    'Creative Engineering': (4,),
    'Backend & Data': (4, 5),
    'Deployment & CI/CD': (4,),
    'Tools': (5, 4, 3),
    'AI Tools': (6, 3, 3),
}
TITLES = [('01', 'TECH ARSENAL', 'red'),
          ('02', 'AI TOOLS', 'gold'),
          ('03', 'AI EXPERTISE', 'blue'),
          ('04', 'CONNECT', 'blue')]
HEADING = re.compile(r'<h2 id="rzy-section-(\d\d)">.*?</h2>', re.S)
STALE = [f'assets/rzy-ai-label-{label}.svg' for label in
         ('cursor-ide','chatgpt','codex','claude','claude-code','grok',
          'gemini','google-antigravity','kimi','qwen')]
STALE += ['assets/rzy-section-05.svg',
          'assets/rzy-dev-frontend.svg', 'assets/rzy-dev-backend.svg',
          'assets/rzy-dev-engineering-workflow.svg',
          'assets/rzy-badge-frontend-three-js.svg', 'assets/rzy-badge-tools-docker.svg']
AI_BODY = ('**AI-assisted engineering:** I use multiple models for planning, implementation, '
           'debugging and code review, then validate outputs with tests and security-minded '
           'checks. I remain responsible for the final implementation.\n\n'
           '**Workflow:** context design · model comparison · code review · test planning '
           '· automation.\n\n'
           '**Applied to:** React / Next.js · Django REST APIs · PostgreSQL-backed apps.\n')


INTRO = "<p align=\"center\"><sub>I'm driven by <strong>curiosity</strong>, especially about AI and how things work beneath the surface. I <strong>question assumptions</strong>, <strong>challenge my own ideas</strong>, and change my mind when evidence demands it.</sub></p>\n\n<p align=\"center\"><sub>I don't want to simply use technology - I want to <strong>understand it</strong>, push its boundaries, and eventually <strong>contribute to advancing AI itself</strong>. My goal is to <strong>build things that matter</strong>, not just look impressive.</sub></p>"

def slug(value: str) -> str:
    return re.sub(r'[^a-z0-9]+', '-', value.lower()).strip('-')


def esc(value: str) -> str:
    return html.escape(value, quote=True)


def svg(width: int, height: int, body: str, title: str, extra: str = '') -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img" aria-label="{esc(title)}"{extra}>\n'
            f'<title>{esc(title)}</title>\n{body}\n</svg>\n')


def gear(cx: int, cy: int, radius: int = 10) -> str:
    pts = []
    for i in range(40):
        a = i * math.pi / 20
        r = radius + (2.3 if i % 4 in (1, 2) else -1.6)
        pts.append(f'{cx + math.cos(a)*r:.2f},{cy + math.sin(a)*r:.2f}')
    return 'M' + ' L'.join(pts) + ' Z'


def header(n: str, name: str, key: str) -> str:
    # 01 bridges red and blue; 03 bridges gold into blue; 04 ends blue/crimson.
    left = COLORS[key]
    secondary = (COLORS['blue'] if n == '01' else
                 COLORS['gold'] if n == '03' else
                 COLORS['red'] if n == '04' else COLORS['gold'])
    body = (f'<rect x="1" y="1" width="718" height="52" rx="6" fill="#0B1833" '
            f'stroke="{left}" stroke-opacity=".65" stroke-width="1.25"/>'
            f'<path d="M1 9V45" stroke="{left}" stroke-width="4"/>'
            f'<path d="M17 46H116" stroke="{secondary}" stroke-width="2.4"/>'
            f'<path d="M613 9H692L707 24" fill="none" stroke="{secondary}" stroke-opacity=".65"/>'
            f'<path d="M629 15H672" stroke="{left}" opacity=".45"/>'
            f'<text x="19" y="35" fill="#EAF1FF" font-family="DejaVu Sans Mono,monospace" '
            f'font-size="23">{esc(n)} // {esc(name)}</text>'
            f'<path d="{gear(676,28,9)}" stroke="{secondary}" stroke-width="1.45" fill="#0F2342"/>'
            f'<circle cx="676" cy="28" r="4.7" stroke="{left}" stroke-width="1" fill="#0B1833"/>')
    return svg(720, 54, body, f'{n} // {name}')


def category(name: str, color: str) -> str:
    body = (f'<path d="M1 1H719V31H1Z" stroke="{color}" stroke-width="1.1" '
            f'stroke-opacity=".60" fill="#0A1730"/>'
            f'<path d="M1 2H96" stroke="{color}" stroke-width="2"/>'
            f'<text x="18" y="23" font-family="DejaVu Sans Mono,monospace" '
            f'font-size="20" fill="{color}">{esc(name)}</text>')
    return svg(720, 32, body, name)


def source_path(root: Path, key: str, name: str, url: str) -> Path:
    ext = '.png.b64' if url.endswith('.png') else '.svg'
    return root / 'assets' / 'rzy-logo-source' / f'{key}-{slug(name)}{ext}'


def badge(name: str, color: str, source: Path, is_ai: bool) -> str:
    """Compact cut-corner tech badge: original icon + label in one SVG.

    Inspired by small outlined tech chips, not a copy of another profile's SVG.
    All original logo bytes are embedded; a pale micro-plate is reserved only
    for dark logos that would disappear against the background.
    """
    width = math.ceil(55 + len(name) * 10.8)
    height = 32
    mime = 'image/png' if source.name.endswith('.png.b64') else 'image/svg+xml'
    if mime == 'image/png':
        encoded = ''.join(source.read_text(encoding='ascii').split())
        decoded = base64.b64decode(encoded, validate=True)
        if not decoded.startswith(b'\x89PNG\r\n\x1a\n') or len(decoded) < 1000:
            raise ValueError(f'Invalid or placeholder PNG logo: {source}')
    else:
        original = source.read_bytes()
        if b'<circle cx="10" cy="10" r="9" fill="red"' in original or len(original) < 125:
            raise ValueError(f'Placeholder SVG logo: {source}')
        ET.fromstring(original)
        encoded = base64.b64encode(original).decode('ascii')

    plate = ('<rect x="8" y="5" width="24" height="22" rx="2" fill="#DCE6EF"/>'
             if name in ('Next.js', 'GitHub', 'Three.js', 'Django',
                         'Django REST Framework', 'Bash', 'GSAP', 'SVG',
                         'GitHub Pages', 'Cloudflare Pages', 'OpenCode', 'WebGL', 'Rust') else '')
    text = color if is_ai else '#EAF1FF'
    body = (f'<path d="M6 1H{width-1}V25L{width-7} 31H1V6Z" '
            f'fill="#0A152C" stroke="{color}" stroke-width="1" stroke-opacity=".78"/>'
            f'{plate}'
            f'<image x="10" y="6" width="20" height="20" '
            f'href="data:{mime};base64,{encoded}"/>'
            f'<text x="40" y="22.8" fill="{text}" font-size="16.8" '
            f'font-family="DejaVu Sans Mono,monospace">{esc(name)}</text>')
    return svg(width, height, body, name)

def heading(n: str, name: str) -> str:
    return (f'<h2 id="rzy-section-{n}"><img src="./assets/rzy-section-{n}.svg" '
            f'width="100%" alt="{n} // {name}" /></h2>\n\n')


def sections(readme: str) -> tuple[str, dict[str,str]]:
    hits = list(HEADING.finditer(readme))
    ids = [x.group(1) for x in hits]
    if ids not in (['01','02','03','04','05'], ['01','02','03','05'], ['01','02','03','04']):
        raise ValueError(f'Unexpected section IDs: {ids}')
    prefix = readme[:hits[0].start()]
    body = {}
    for i, hit in enumerate(hits):
        body[hit.group(1)] = readme[hit.end():(hits[i+1].start() if i+1<len(hits) else len(readme))]
    return prefix, body


def badge_group(name: str, key: str, manifest: dict) -> str:
    items = manifest['logo_groups'][name]
    sizes = BADGE_ROWS[name]
    if sum(sizes) != len(items):
        raise ValueError(f'Row layout does not match {name}')
    rows = []
    offset = 0
    for size in sizes:
        rows.append('\n'.join(
            f'<img src="./assets/rzy-badge-{key}-{slug(it["name"])}.svg" '
            f'height="{BADGE_HEIGHT}" alt="{esc(it["name"])}" title="{esc(it["name"])}" />'
            for it in items[offset:offset+size]))
        offset += size
    return '<p align="center">\n' + '\n<br />\n'.join(rows) + '\n</p>\n\n'


def compose(readme: str, manifest: dict) -> str:
    intro, old = sections(readme)
    # Keep the reviewed introduction and portfolio link unchanged.
    parts = [intro.rstrip() + '\n\n', heading('01','TECH ARSENAL')]
    for name, key, _ in GROUPS[:-1]:
        parts.append(f'<img src="./assets/rzy-category-{key}.svg" width="100%" alt="{esc(name)}" />\n\n')
        parts.append(badge_group(name, key, manifest))
    parts.append(heading('02','AI TOOLS'))
    parts.append(badge_group('AI Tools', 'ai', manifest))
    parts.append(heading('03','AI EXPERTISE'))
    # Preserve the exact existing animated illustration markup, not its long prose.
    match = re.search(r'<div align="center">\s*<img src="\./assets/ai-industrial\.svg".*?</div>', old['03'], re.S)
    if not match:
        raise ValueError('Cannot find original ai-industrial.svg banner')
    parts.append(match.group(0) + '\n\n' + AI_BODY + '\n')
    # Legacy Development removed; Connect follows AI Expertise as section 04.
    parts.append(heading('04','CONNECT'))
    connect = old.get('05', old.get('04'))
    if connect is None:
        raise ValueError('Missing Connect section')
    parts.append(connect.strip() + '\n')
    return ''.join(parts)


def generate(root: Path, readme: str, manifest: dict) -> dict[str,str]:
    result = {}
    for n, name, key in TITLES:
        result[f'assets/rzy-section-{n}.svg'] = header(n, name, key)
    for name, key, color in GROUPS[:-1]:
        result[f'assets/rzy-category-{key}.svg'] = category(name.upper(), COLORS[color])
    for name, key, color in GROUPS:
        for it in manifest['logo_groups'][name]:
            src = re.search(r'\bsrc="([^"]+)"', it['tag']).group(1)
            path = source_path(root, key, it['name'], src)
            if not path.exists():
                raise FileNotFoundError(f'Original logo cache missing: {path}')
            result[f'assets/rzy-badge-{key}-{slug(it["name"])}.svg'] = badge(it['name'], COLORS[color], path, key == 'ai')
    result['README.md'] = compose(readme, manifest)
    for name, content in result.items():
        if name.endswith('.svg'):
            ET.fromstring(content)
    return result


def concept_svg(concept: str) -> str:
    """Three different layouts, identical demo labels and colour roles.

    These are intentionally hand-designed concepts. Not AI-generated or random.
    """
    labels = ['React', 'Django REST Framework', 'Google Antigravity']
    red, blue, gold = COLORS['red'], COLORS['blue'], COLORS['gold']
    base = '<rect width="720" height="318" rx="9" fill="#071329"/>'
    if concept == 'control-panel':
        body = base + f'<path d="M13 44H707" stroke="{blue}"/>'
        body += '<text x="24" y="31" fill="#EAF1FF" font-size="18" font-family="monospace">A // CONTROL PANEL</text>'
        for i,(label,color) in enumerate(zip(labels,(red,blue,gold))):
            y=64+i*78
            body += (f'<rect x="24" y="{y}" width="673" height="62" rx="4" fill="#0B2040" stroke="{color}"/>'
                     f'<circle cx="53" cy="{y+31}" r="14" fill="none" stroke="{color}" stroke-width="3"/>'
                     f'<circle cx="53" cy="{y+31}" r="4" fill="{color}"/>'
                     f'<text x="84" y="{y+38}" fill="#EFF5FF" font-size="19" font-family="monospace">{esc(label)}</text>'
                     f'<path d="M510 {y+31}H650" stroke="{color}" stroke-width="3"/>'
                     f'<text x="653" y="{y+23}" fill="{color}" font-size="9">{i+1:02d}</text>')
    elif concept == 'conveyor':
        body=base
        body += '<text x="24" y="31" fill="#EAF1FF" font-size="18" font-family="monospace">B // MECHANICAL CONVEYOR</text>'
        body += f'<path d="M20 207H700M20 224H700" stroke="{blue}" stroke-width="3"/>'
        for x in range(35,705,42):
            body+=f'<circle cx="{x}" cy="215" r="6" stroke="{blue}" fill="#0A1F39"/>'
        positions=[(23,red,labels[0]),(206,blue,labels[1]),(470,gold,labels[2])]
        for x,color,label in positions:
            w=155 if label=='React' else (248 if label==labels[1] else 218)
            body+=(f'<path d="M{x} 80H{x+w-18}L{x+w} 98V169H{x}Z" fill="#0D2648" stroke="{color}" stroke-width="2"/>'
                   f'<path d="M{x+12} 99H{x+48}" stroke="{color}" stroke-width="4"/>'
                   f'<text x="{x+12}" y="134" fill="#EFF5FF" font-size="{14 if w<220 else 12}" font-family="monospace">{esc(label)}</text>'
                   f'<path d="M{x+w//2} 169V205" stroke="{color}" stroke-width="3"/>'
                   f'<rect x="{x+w//2-9}" y="186" width="18" height="18" fill="#0C1A33" stroke="{color}"/>')
        body+=f'<text x="25" y="268" fill="{gold}" font-size="12" font-family="monospace">INPUT  →  ASSEMBLY LINE  →  OUTPUT</text>'
    elif concept == 'blueprint':
        body = base
        for x in range(0,721,25):
            body+=f'<path d="M{x} 0V318" stroke="{blue}" opacity=".09"/>'
        for y in range(0,319,25):
            body+=f'<path d="M0 {y}H720" stroke="{blue}" opacity=".09"/>'
        body+='<text x="24" y="31" fill="#EAF1FF" font-size="18" font-family="monospace">C // ENGINEERING BLUEPRINT</text>'
        body+=f'<circle cx="355" cy="164" r="43" fill="#071329" stroke="{gold}" stroke-width="2"/>'
        body+='<text x="327" y="170" fill="#EAF1FF" font-size="17" font-family="monospace">RZY</text>'
        items=[(24,76,red,labels[0]),(410,71,blue,labels[1]),(410,234,gold,labels[2])]
        for x,y,color,label in items:
            width=195 if x==24 else 282
            body+=(f'<rect x="{x}" y="{y}" width="{width}" height="51" fill="#091B35" '
                   f'stroke="{color}" stroke-dasharray="4 4"/>'
                   f'<text x="{x+12}" y="{y+31}" fill="{color}" font-size="15" font-family="monospace">{esc(label)}</text>')
        body+=f'<path d="M219 101L310 141M398 149L410 101M389 190L410 259" fill="none" stroke="{gold}" stroke-width="1.5"/>'
        body+='<text x="25" y="287" fill="#A1BCD9" font-size="11" font-family="monospace">SCHEMATIC / REV A      SCALE 1:1      NODE LINKS</text>'
    else:
        raise ValueError(f'Unknown concept: {concept}')
    for label in labels:
        if label not in body:
            raise AssertionError(f'Concept {concept} omits {label}')
    return svg(720,318,body,concept, f' data-concept="{concept}"')


def lab_files() -> dict[str,str]:
    variants=('control-panel','conveyor','blueprint')
    samples={f'docs/design-lab/{key}.svg':concept_svg(key) for key in variants}
    samples['docs/design-lab/README.md'] = '''# RZY Hybrid — design variation lab

This generator is **deterministic Python**, not a generative AI model.
Five identical runs correctly produce the same bytes. The lab tests layout diversity,
not random outputs or autonomous creative reasoning.

The three concepts show the **same three technologies** and semantic colours:
React (red), Django REST Framework (blue), Google Antigravity (gold).

1. [A — Control panel](./control-panel.svg): stacked status modules and gauges.
2. [B — Conveyor](./conveyor.svg): horizontal assembly stations and a mechanical belt.
3. [C — Blueprint](./blueprint.svg): schematics, a grid and connected nodes.

## Review protocol

Open each SVG on mobile and desktop. Rate **layout originality, hierarchy,
readability, mobile legibility, and RZY identity** from 1–5. Reject any option
whose text is clipped, whose concept only changes colours, or whose actual GitHub
render differs materially. The demo layouts do not replace any production badge.

Commands from repo root:

```sh
python scripts/generate_rzy_readme.py --lab
python scripts/generate_rzy_readme.py --check --lab
python -m unittest discover -s tests -v
```
'''
    return samples


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--lab', action='store_true', help='include 3 unrelated layout concepts')
    args=parser.parse_args()
    root=args.root.resolve()
    theme=json.loads((root/'scripts/rzy-theme.json').read_text(encoding='utf-8'))
    for key in COLORS:
        c=theme.get(key,DEFAULT_COLORS[key])
        if not re.fullmatch(r'#[0-9A-Fa-f]{6}',c):
            raise ValueError(f'Invalid palette {key}: {c}')
        COLORS[key]=c
    manifest=json.loads((root/'scripts/rzy-content.json').read_text(encoding='utf-8'))
    current=(root/'README.md').read_text(encoding='utf-8')
    generated=generate(root,current,manifest)
    if args.lab:
        generated.update(lab_files())
    dirty=[]
    for rel,content in generated.items():
        target=root/rel
        if not target.exists() or target.read_text(encoding='utf-8')!=content:
            dirty.append(rel)
            if not args.check:
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_text(content,encoding='utf-8')
    for rel in STALE:
        target=root/rel
        if target.exists():
            dirty.append(rel+' (obsolete)')
            if not args.check:
                target.unlink()
    print(f'{"Outdated" if args.check else "Updated"}: {len(dirty)} file(s)')
    if args.check and dirty:
        raise SystemExit(1)


if __name__=='__main__':
    main()
