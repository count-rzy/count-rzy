#!/usr/bin/env python3
"""RZY Hybrid README SVG generator: works offline, preserves original logo URLs.

Run at repository root: python scripts/generate_rzy_readme.py
Check only:              python scripts/generate_rzy_readme.py --check

No Git operations and no network calls are performed.
"""
from __future__ import annotations
import argparse
import hashlib
import html
import json
import math
import re
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
THEME = HERE / 'rzy-theme.json'
MANIFEST = HERE / 'rzy-content.json'
PREFIX = 'rzy-'
COLORS = {'red': '#F04462', 'blue': '#478FE4', 'gold': '#D9AD48', 'steel': '#6C91C6'}
DARK = '#080F21'
TITLE_RE = re.compile(r'(?m)^(?:## `(0[1-5]) // ([^`]+)`[ \t]*|<h2 id="rzy-section-(0[1-5])"><img[^>]*alt="0[1-5] // [^"]+"[^>]* /></h2>)[ \t]*$')
IMAGE_RE = re.compile(r'<img\b[^>]+/>')
ATTR_RE = re.compile(r'\b([\w-]+)="([^"]*)"')


def attrs(tag: str) -> dict[str, str]:
    return dict(ATTR_RE.findall(tag))


def gear_path(cx: float, cy: float, base: float = 16.0, teeth: int = 12) -> str:
    # Static gear, kept intentionally subtle: active animation already lives in hero/footer.
    pts = []
    for i in range(teeth * 4):
        t = (i * math.pi / (teeth * 2)) - math.pi / 2
        r = base + (3.5 if i % 4 in (1, 2) else -1.5)
        pts.append(f'{cx + math.cos(t)*r:.2f},{cy + math.sin(t)*r:.2f}')
    return 'M' + ' L'.join(pts) + ' Z'


def svg_frame(width: int, height: int, body: str, title: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img" aria-label="{html.escape(title, quote=True)}">\n'
            f'<title>{html.escape(title)}</title>\n{body}\n</svg>\n')


def header_svg(number: str, title: str, color: str, gear: bool = False) -> str:
    width, height = 720, 92
    rim = (f'<rect x="1" y="1" width="718" height="90" rx="8" fill="#0A1630" '
           f'stroke="{color}" stroke-opacity=".65" stroke-width="1.5"/>')
    sections = (f'<path d="M0 11H8V81H0Z" fill="{color}"/>'
                f'<path d="M19 81H162" stroke="{color}" stroke-width="3"/>'
                f'<path d="M559 12H689L706 28" fill="none" stroke="{color}" stroke-opacity=".45" stroke-width="1.6"/>'
                '<path d="M559 19H676" stroke="#345077" stroke-width="1.2"/>')
    text = (f'<text x="30" y="58" fill="#ECF3FF" font-family="Consolas,DejaVu Sans Mono,monospace" '
            f'font-size="31" font-weight="600" letter-spacing=".6">{html.escape(number)} // {html.escape(title)}</text>')
    deco = (f'<rect x="641" y="72" width="12" height="4" fill="{color}"/>'
            f'<rect x="661" y="72" width="12" height="4" fill="{color}" opacity=".52"/>')
    if gear:
        deco += (f'<path d="{gear_path(675,45,15)}" fill="#0E2040" stroke="{color}" stroke-width="2"/>'
                 f'<circle cx="675" cy="45" r="7.5" fill="{DARK}" stroke="{color}" stroke-width="1.5"/>')
    else:
        deco += f'<circle cx="674" cy="46" r="15" fill="none" stroke="{color}" opacity=".52" stroke-width="1.5"/>'
    return svg_frame(width, height, rim + sections + text + deco, f'{number} // {title}')


def category_svg(name: str, color: str, hint: str) -> str:
    width, height = 720, 76
    body = (f'<path d="M1 1H719V75H1Z" fill="{DARK}" stroke="{color}" stroke-width="1.5" stroke-opacity=".67"/>'
            f'<path d="M1 2H108" stroke="{color}" stroke-width="4"/>'
            f'<path d="M14 64H677" stroke="{color}" stroke-width="1" stroke-opacity=".34"/>'
            f'<text x="22" y="48" fill="{color}" font-family="Consolas,DejaVu Sans Mono,monospace" '
            f'font-weight="600" font-size="29" letter-spacing="1">{html.escape(name)}</text>'
            f'<text x="695" y="52" text-anchor="end" fill="#91A9CA" '
            f'font-family="Consolas,DejaVu Sans Mono,monospace" font-size="13" letter-spacing="1">{html.escape(hint)}</text>')
    return svg_frame(width, height, body, name)


def ai_label_svg(name: str, color: str) -> str:
    # Deliberately keeps the original PNG logo *outside* this SVG, in README HTML.
    width = max(92, min(290, 44 + len(name)*11.5))
    width = int(width)
    height = 48
    body = (f'<path d="M9 1H{width-1}V{height-9}L{width-9} {height-1}H1V9Z" fill="#151A22" '
            f'stroke="{color}" stroke-width="1.8"/>'
            f'<path d="M1 10V1H{min(width//2,100)}" stroke="#FBE3A1" stroke-width="3" fill="none"/>'
            f'<text x="15" y="31" fill="#F5D57A" font-family="Consolas,DejaVu Sans Mono,monospace" '
            f'font-size="19" font-weight="600">{html.escape(name)}</text>')
    return svg_frame(width, height, body, name)


def slug(value: str) -> str:
    return re.sub(r'[^a-z0-9]+', '-', value.lower()).strip('-')


def parse_sections(text: str) -> tuple[str, dict[str, str]]:
    hits = list(TITLE_RE.finditer(text))
    if len(hits) != 5 or [(h.group(1) or h.group(3)) for h in hits] != ['01', '02', '03', '04', '05']:
        raise ValueError('README must have exactly five ordered headings `01` through `05`.')
    before = text[:hits[0].start()]
    sections = {}
    for i, match in enumerate(hits):
        end = hits[i + 1].start() if i + 1 < len(hits) else len(text)
        sections[match.group(1) or match.group(3)] = text[match.end():end]
    return before, sections


def extract_original(section1: str, section2: str, section4: str) -> dict:
    result = {'logo_groups': {}, 'development': []}
    for key, next_key in [('Frontend','Backend & Data'), ('Backend & Data','Tools'), ('Tools',None)]:
        start = section1.find(f'**{key}**')
        if start < 0:
            raise ValueError(f'Missing original logo group: {key}')
        remainder = section1[start:]
        m = re.search(r'<p\b[^>]*>(.*?)</p>', remainder, re.S)
        if not m:
            raise ValueError(f'Missing icon paragraph for {key}')
        tags = IMAGE_RE.findall(m.group(1))
        if not tags:
            raise ValueError(f'No icons found in {key}')
        result['logo_groups'][key] = [{'name': attrs(tag).get('alt',''), 'tag': tag} for tag in tags]
    ai_tags = IMAGE_RE.findall(section2)
    if len(ai_tags) < 1:
        raise ValueError('AI tools must contain original logos')
    result['logo_groups']['AI Tools'] = [{'name': attrs(tag).get('alt',''), 'tag': tag} for tag in ai_tags]
    rows = [line.strip() for line in section4.splitlines() if line.strip().startswith('|')]
    if len(rows) != 4:
        raise ValueError('Development table must have 1 header, 1 separator and 2 body rows')
    hdr = [t.strip() for t in rows[0].strip('|').split('|')]
    stack = [t.strip() for t in rows[2].strip('|').split('|')]
    focus = [t.strip() for t in rows[3].strip('|').split('|')]
    if not(len(hdr) == len(stack) == len(focus) == 3):
        raise ValueError('Unexpected Development table dimensions')
    result['development'] = [{'name':h, 'stack':s, 'focus':f} for h,s,f in zip(hdr,stack,focus)]
    return result


def section_header(number: str, title: str) -> str:
    # A single semantic h2: do not display a Markdown heading AND duplicate its text in SVG.
    return (f'<h2 id="rzy-section-{number}"><img '
            f'src="./assets/rzy-section-{number}.svg" width="100%" '
            f'alt="{number} // {title}" /></h2>\n\n')


def remove_old_generated_header(body: str, number: str) -> str:
    pat = rf'^\s*<img src="\./assets/rzy-section-{number}\.svg"[^\n]*/>\s*'
    return re.sub(pat, '\n\n', body, count=1)


def compose(original: str, manifest: dict) -> str:
    before, sec = parse_sections(original)
    data = manifest['logo_groups']
    content = [before.rstrip() + '\n\n']
    content.append(section_header('01', 'TECH ARSENAL'))
    for key, label in [('Frontend','frontend'),('Backend & Data','backend'),('Tools','tools')]:
        content.append(f'<img src="./assets/rzy-category-{label}.svg" width="100%" alt="{html.escape(key)}" />\n\n')
        content.append('<p align="left">\n')
        content.append(' &nbsp; '.join(item['tag'] for item in data[key]))
        content.append('\n</p>\n\n')
    content.append(section_header('02', 'AI TOOLS'))
    content.append('<p align="left">\n')
    pairs = []
    for item in data['AI Tools']:
        name = item['name']
        pair = (f'<span>{item["tag"]}&#8239;'
                f'<img alt="{html.escape(name, quote=True)} label" height="42" '
                f'src="./assets/rzy-ai-label-{slug(name)}.svg" /></span>')
        pairs.append(pair)
    content.append(' &nbsp;&nbsp;\n'.join(pairs))
    content.append('\n</p>\n\n')
    content.append(section_header('03', 'AI EXPERTISE'))
    content.append(remove_old_generated_header(sec['03'], '03').strip() + '\n\n')
    content.append(section_header('04', 'DEVELOPMENT'))
    for i, item in enumerate(manifest['development']):
        key = ['frontend','backend','engineering-workflow'][i]
        content.append(f'<img src="./assets/rzy-dev-{key}.svg" width="100%" '
                       f'alt="{html.escape(item["name"],quote=True)}" />\n\n')
        content.append(f'**Stack:** {item["stack"]}\n\n')
        content.append(f'**Focus:** {item["focus"]}\n\n')
    content.append(section_header('05', 'CONNECT'))
    content.append(remove_old_generated_header(sec['05'], '05').strip() + '\n')
    return ''.join(content)


def make_assets(manifest: dict, folder: Path) -> dict[str, str]:
    assets = {}
    sections = [('01','TECH ARSENAL',COLORS['red'],True),
                ('02','AI TOOLS',COLORS['gold'],False),
                ('03','AI EXPERTISE',COLORS['gold'],False),
                ('04','DEVELOPMENT',COLORS['blue'],True),
                ('05','CONNECT',COLORS['steel'],True)]
    for n,title,color,gear in sections:
        assets[f'rzy-section-{n}.svg'] = header_svg(n,title,color,gear)
    assets['rzy-category-frontend.svg'] = category_svg('FRONTEND',COLORS['red'],'ATTENTION / UI')
    assets['rzy-category-backend.svg'] = category_svg('BACKEND & DATA',COLORS['blue'],'CORE / DATA')
    assets['rzy-category-tools.svg'] = category_svg('TOOLS',COLORS['steel'],'WORKBENCH')
    for item in manifest['logo_groups']['AI Tools']:
        assets[f'rzy-ai-label-{slug(item["name"])}.svg'] = ai_label_svg(item['name'],COLORS['gold'])
    for i,item in enumerate(manifest['development']):
        name = ['frontend','backend','engineering-workflow'][i]
        assets[f'rzy-dev-{name}.svg'] = category_svg(item['name'].upper(),COLORS['blue'], f'0{i+1} / WORKFLOW')
    for name, content in assets.items():
        ET.fromstring(content)
    return assets


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=HERE.parent, help='repository root (default: parent of scripts)')
    parser.add_argument('--check', action='store_true', help='fail if generated files differ; do not write')
    args = parser.parse_args()
    root = args.root.resolve()
    if THEME.exists():
        theme = json.loads(THEME.read_text(encoding='utf-8'))
        for name in COLORS:
            candidate = theme.get(name, COLORS[name])
            if not re.fullmatch(r'#[0-9a-fA-F]{6}', candidate):
                raise ValueError(f'Invalid hex color for {name}: {candidate}')
            COLORS[name] = candidate
    readme_path = root / 'README.md'
    original = readme_path.read_text(encoding='utf-8')
    _before, sec = parse_sections(original)
    if MANIFEST.exists():
        manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
    else:
        manifest = extract_original(sec['01'],sec['02'],sec['04'])
    # preserve actual original URL set instead of relying on icon replacements
    expected_original = sorted(attrs(x['tag'])['src'] for group in manifest['logo_groups'].values() for x in group)
    updated = compose(original,manifest)
    actual_updated = sorted(attrs(tag)['src'] for tag in IMAGE_RE.findall(updated)
                            if 'http' in attrs(tag).get('src', ''))
    if expected_original != actual_updated:
        raise AssertionError('Image URL inventory changed; refuse to overwrite README')
    assets = make_assets(manifest, root / 'assets')
    changes = []
    target = {'README.md': updated,
              'scripts/rzy-content.json': json.dumps(manifest, ensure_ascii=False, indent=2) + '\n',
              'scripts/rzy-theme.json': json.dumps(COLORS, indent=2) + '\n'}
    target.update({f'assets/{name}':content for name,content in assets.items()})
    for name, content in target.items():
        p = root / name
        if not p.exists() or p.read_text(encoding='utf-8') != content:
            changes.append(name)
            if not args.check:
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content, encoding='utf-8')
    if changes:
        print(('OUTDATED: ' if args.check else 'UPDATED: ') + ', '.join(changes))
    else:
        print('Everything up to date.')
    if args.check and changes:
        raise SystemExit(1)
    print(f'Preserved {len(expected_original)} external logo references; generated {len(assets)} standalone SVGs.')

if __name__ == '__main__':
    main()
