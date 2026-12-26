"""RZY Hybrid GitHub README regression tests + deterministic design-lab checks."""
import base64
import hashlib
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
README=(ROOT/'README.md').read_text(encoding='utf-8')
MANIFEST=json.loads((ROOT/'scripts/rzy-content.json').read_text(encoding='utf-8'))
THEME=json.loads((ROOT/'scripts/rzy-theme.json').read_text(encoding='utf-8'))
GROUPS=[('Frontend','frontend'),('Creative Engineering','creative'),
        ('Backend & Data','backend'),('Deployment & CI/CD','deployment'),
        ('Tools','tools'),('AI Tools','ai')]


class ReadmeTests(unittest.TestCase):
    def test_original_icons_preserved_byte_exact(self):
        self.assertEqual([len(MANIFEST['logo_groups'][k]) for k in
                          [name for name, _ in GROUPS]], [9,4,9,4,12,12])
        for group,key in GROUPS:
            for item in MANIFEST['logo_groups'][group]:
                s=re.sub(r'[^a-z0-9]+','-',item['name'].lower()).strip('-')
                badge=ROOT/f'assets/rzy-badge-{key}-{s}.svg'
                png=ROOT/f'assets/rzy-logo-source/{key}-{s}.png.b64'
                original=ROOT/f'assets/rzy-logo-source/{key}-{s}.svg'
                self.assertTrue(badge.exists(),item['name'])
                self.assertTrue(png.exists() or original.exists(),item['name'])
                image=ET.parse(badge).getroot().find('{http://www.w3.org/2000/svg}image')
                data=image.attrib['href']
                self.assertTrue(data.startswith('data:image/'))
                payload=base64.b64decode(data.split('base64,')[1])
                expected=base64.b64decode(png.read_text(encoding='ascii')) if png.exists() else original.read_bytes()
                self.assertEqual(hashlib.sha256(payload).digest(), hashlib.sha256(expected).digest())


    def test_no_placeholder_logos(self):
        for group, key in GROUPS:
            for item in MANIFEST['logo_groups'][group]:
                slug=re.sub(r'[^a-z0-9]+', '-', item['name'].lower()).strip('-')
                prefix=ROOT/'assets/rzy-logo-source'/f'{key}-{slug}'
                png=Path(str(prefix)+'.png.b64')
                vector=Path(str(prefix)+'.svg')
                if png.exists():
                    payload=base64.b64decode(png.read_text(encoding='ascii'),validate=True)
                    self.assertGreater(len(payload),1000,item['name'])
                    self.assertTrue(payload.startswith(b'\x89PNG\r\n\x1a\n'))
                else:
                    raw=vector.read_bytes()
                    self.assertGreater(len(raw),125,item['name'])
                    self.assertNotIn(b'<circle cx="10" cy="10" r="9" fill="red"', raw)

    def test_compact_badges_and_category_header(self):
        self.assertEqual(README.count('rzy-badge-'),50)
        self.assertEqual(README.count('height="30" alt='),50)
        for name in ('HTML5','Django REST Framework','Google Antigravity','Qwen'):
            self.assertIn(f'alt="{name}"',README)
        for file in (ROOT/'assets').glob('rzy-badge-*.svg'):
            svg=ET.parse(file).getroot()
            self.assertEqual(svg.attrib['height'],'32')
            self.assertLessEqual(int(svg.attrib['width']),290)
            outline=svg.find('{http://www.w3.org/2000/svg}path')
            self.assertEqual(outline.attrib['fill'],'#0A152C')
            self.assertIn('31H1V6Z',outline.attrib['d'])
            self.assertEqual(outline.attrib['stroke-width'],'1')
            self.assertEqual(outline.attrib['stroke-opacity'],'.78')
        for group in ('frontend','creative','backend','deployment','tools'):
            self.assertEqual(ET.parse(ROOT/f'assets/rzy-category-{group}.svg').getroot().attrib['height'],'32')

    def test_exact_stack_and_no_duplicates(self):
        expected = {
            'Frontend': ['HTML5','CSS3','Sass','Tailwind CSS','JavaScript','TypeScript','React','Next.js','Vite'],
            'Creative Engineering': ['SVG','WebGL','Three.js','GSAP'],
            'Backend & Data': ['Python','Django','Django REST Framework','REST API','Rust','Node.js','SQL','PostgreSQL','SQLite'],
            'Deployment & CI/CD': ['Docker','GitHub Actions','GitHub Pages','Cloudflare Pages'],
            'Tools': ['Git','GitHub','GitHub CLI','Bash','PowerShell','VS Code','Neovim','npm','ESLint','Postman','Playwright','Figma'],
            'AI Tools': ['ChatGPT','Claude','Gemini','Grok','Kimi','Qwen','Cursor IDE','Google Antigravity','OpenCode','Codex','Claude Code','Grok Build']
        }
        actual = {group: [item['name'] for item in items] for group,items in MANIFEST['logo_groups'].items()}
        self.assertEqual(actual,expected)
        labels = [label for names in actual.values() for label in names]
        self.assertEqual(len(labels),len(set(labels)))
        self.assertEqual(re.findall(r'rzy-badge-[^"]+\.svg" height="30" alt="([^"]+)"',README),labels)
        self.assertEqual(len(list((ROOT/'assets').glob('rzy-badge-*.svg'))),len(labels))
        for group, color in [('creative','violet'),('deployment','teal')]:
            header=(ROOT/f'assets/rzy-category-{group}.svg').read_text()
            self.assertIn(THEME[color],header)
            for badge in (ROOT/'assets').glob(f'rzy-badge-{group}-*.svg'):
                self.assertIn(THEME[color],badge.read_text())
        for old in ('frontend-three-js','tools-docker'):
            self.assertFalse((ROOT/f'assets/rzy-badge-{old}.svg').exists())
            self.assertFalse((ROOT/f'assets/rzy-logo-source/{old}.svg').exists())

    def test_centered_logical_rows(self):
        groups = re.findall(r'<p align="center">\s*(<img src="\./assets/rzy-badge-.*?</p>)', README, re.S)
        self.assertEqual(len(groups), 6)
        expected = [(4,5),(4,),(4,5),(4,),(5,4,3),(6,3,3)]
        self.assertEqual([tuple(row.count('rzy-badge-') for row in group.split('<br />'))
                          for group in groups], expected)
        self.assertNotIn('<p align="left">', README)

    def test_portfolio_and_connect_links(self):
        self.assertIn('https://rzy.is-a.dev/', README)
        self.assertIn('https://www.linkedin.com/in/suren-ayvazyan-rzy/', README)
        self.assertIn('https://t.me/count_rzy', README)
        self.assertEqual(README.count('rzy-connect-'), 5)
        self.assertEqual(README.count('rzy-portfolio-cta.svg'), 1)
        for ref in re.findall(r'src="\./([^"]+\.svg)"', README):
            self.assertTrue((ROOT/ref).is_file(), ref)
        self.assertIn('prefers-reduced-motion', (ROOT/'assets/rzy-portfolio-cta.svg').read_text(encoding='utf-8'))

    def test_hero_role_label_matches_readme(self):
        hero=(ROOT/'assets/hero-forward.svg').read_text(encoding='utf-8')
        ET.fromstring(hero)
        self.assertIn('>AI ENGINEERING</text>',hero)
        self.assertNotIn('AI SPECIALIST',hero)
        self.assertIn('AI engineering',hero)
        self.assertIn('Fullstack Developer / AI Engineering',README)
        self.assertEqual(README.count('hero-forward.svg'),1)

    def test_sections_and_banner_preservation(self):
        self.assertEqual(re.findall(r'<h2 id="rzy-section-(\d\d)">',README),
                         ['01','02','03','04'])
        self.assertNotIn('DEVELOPMENT',README)
        self.assertNotIn('**Stack:**',README)
        self.assertNotIn('### Fullstack Developer · AI Specialist', README)
        self.assertEqual(README.count("I'm driven by"),1)
        self.assertEqual(README.count("I don't want to simply use technology"),1)
        self.assertIn('<strong>curiosity</strong>',README)
        self.assertIn('<strong>challenge my own ideas</strong>',README)
        self.assertIn('<strong>contribute to advancing AI itself</strong>',README)
        self.assertIn('<strong>build things that matter</strong>',README)
        self.assertNotIn('Building web apps end to end',README)
        for name in ('hero-forward.svg','ai-industrial.svg','footer.svg'):
            self.assertEqual(README.count(f'./assets/{name}'),1)
        self.assertIn('https://t.me/count_rzy',README)
        self.assertIn('https://github.com/count-rzy?tab=repositories',README)
        self.assertIn('I remain responsible for the final implementation.',README)

    def test_palette_and_bridge(self):
        self.assertEqual(THEME['red'],'#FF4D73')
        self.assertEqual(THEME['blue'],'#3D8BFF')
        self.assertEqual(THEME['gold'],'#D8B04C')
        for number in ('01','02','03','04'):
            self.assertEqual(ET.parse(ROOT/f'assets/rzy-section-{number}.svg').getroot().attrib['height'],'54')
        h03=(ROOT/'assets/rzy-section-03.svg').read_text(encoding='utf-8')
        self.assertIn(THEME['blue'],h03)
        self.assertIn(THEME['gold'],h03)
        h04=(ROOT/'assets/rzy-section-04.svg').read_text(encoding='utf-8')
        self.assertIn(THEME['blue'],h04)
        self.assertIn(THEME['red'],h04)

    def test_no_stale_development_assets(self):
        self.assertFalse(list((ROOT/'assets').glob('rzy-dev-*.svg')))
        self.assertFalse(list((ROOT/'assets').glob('rzy-ai-label-*.svg')))
        self.assertFalse((ROOT/'assets/rzy-section-05.svg').exists())

    def test_no_external_svg_dependencies_or_scripts(self):
        for file in (ROOT/'assets').glob('rzy-*.svg'):
            contents=file.read_text(encoding='utf-8')
            ET.fromstring(contents)
            for forbidden in ('<script','<animate','href="https:', '<foreignObject'):
                self.assertNotIn(forbidden,contents)

    def test_creative_lab_distinct_geometry_and_consistent_content(self):
        files=[ROOT/f'docs/design-lab/{x}.svg' for x in
               ('control-panel','conveyor','blueprint')]
        self.assertTrue(all(f.exists() for f in files))
        hashes={hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
        self.assertEqual(len(hashes),3)
        for file in files:
            raw=file.read_text(encoding='utf-8')
            ET.fromstring(raw)
            for text in ('React','Django REST Framework','Google Antigravity'):
                self.assertIn(text,raw)
        self.assertIn('stroke-dasharray',files[2].read_text(encoding='utf-8'))
        self.assertIn('MECHANICAL CONVEYOR',files[1].read_text(encoding='utf-8'))
        self.assertIn('CONTROL PANEL',files[0].read_text(encoding='utf-8'))

    def test_deterministic_regeneration(self):
        result=subprocess.run([sys.executable,str(ROOT/'scripts/generate_rzy_readme.py'),
                               '--root',str(ROOT),'--check','--lab'],
                              capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stdout+'\n'+result.stderr)


if __name__=='__main__':
    unittest.main()
