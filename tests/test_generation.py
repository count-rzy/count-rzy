"""Regression checks for GitHub mobile-safe RZY Hybrid generated assets."""
import hashlib
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / 'README.md').read_text(encoding='utf-8')
MANIFEST = json.loads((ROOT / 'scripts/rzy-content.json').read_text(encoding='utf-8'))


class ReadmeTests(unittest.TestCase):
    def test_original_logos_are_copied_exactly(self):
        icons = MANIFEST['logo_groups']
        self.assertEqual([len(icons[key]) for key in
                          ['Frontend', 'Backend & Data', 'Tools', 'AI Tools']], [10, 5, 9, 10])
        for key, prefix in [('Frontend','frontend'), ('Backend & Data','backend'),
                            ('Tools','tools'), ('AI Tools','ai')]:
            for it in icons[key]:
                slug = re.sub(r'[^a-z0-9]+', '-', it['name'].lower()).strip('-')
                badge = ROOT / f'assets/rzy-badge-{prefix}-{slug}.svg'
                source = ROOT / f'assets/rzy-logo-source/{prefix}-{slug}'
                path = source.with_suffix('.svg')
                png = Path(str(source) + '.png.b64')
                self.assertTrue(path.exists() or png.exists(), it['name'])
                self.assertTrue(badge.exists(), it['name'])
                contents = badge.read_text(encoding='utf-8')
                self.assertIn('data:image/', contents)
                self.assertIn('base64,', contents)
                self.assertIn('aria-label=', contents)
                self.assertNotIn('href="https://', contents)
                ET.fromstring(contents)

    def test_logo_and_label_are_one_atomic_badge(self):
        self.assertEqual(README.count('rzy-badge-'), 34)
        self.assertNotIn('rzy-ai-label-', README)
        for label in ('HTML5','Django REST Framework','Google Antigravity', 'Qwen'):
            self.assertIn(f'alt="{label}"', README)
        self.assertNotIn('&nbsp;&nbsp;', README)
        self.assertNotIn('<span>', README)

    def test_keep_current_sections_and_animations(self):
        for n in range(1, 6):
            self.assertEqual(README.count(f'<h2 id="rzy-section-{n:02d}">'), 1)
        for resource in ('hero-forward.svg', 'ai-industrial.svg', 'footer.svg'):
            self.assertEqual(README.count(f'./assets/{resource}'), 1)
        for link in ('https://github.com/count-rzy?tab=repositories', 'https://t.me/count_rzy'):
            self.assertIn(link, README)
        for focus in ('UI components, state, responsive layouts',
                      'Authentication, data models, REST endpoints',
                      'Planning, testing, AI-assisted iteration'):
            self.assertIn(focus, README)

    def test_mobile_compact_svg_sizes(self):
        for path in (ROOT / 'assets').glob('rzy-badge-*.svg'):
            root = ET.fromstring(path.read_text(encoding='utf-8'))
            self.assertEqual(root.attrib['height'], '36')
            self.assertLessEqual(int(root.attrib['width']), 270)
        for n in range(1, 6):
            root = ET.parse(ROOT / f'assets/rzy-section-{n:02d}.svg').getroot()
            self.assertEqual(root.attrib['height'], '62')

    def test_assets_do_not_have_scripts(self):
        for path in (ROOT / 'assets').glob('rzy-*.svg'):
            content = path.read_text(encoding='utf-8')
            ET.fromstring(content)
            self.assertNotIn('<script', content)
            self.assertNotIn('<animate', content)
            self.assertNotIn('href="https:', content)

    def test_idempotence(self):
        result = subprocess.run([sys.executable, str(ROOT / 'scripts/generate_rzy_readme.py'),
                                 '--root', str(ROOT), '--check'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + '\n' + result.stderr)


if __name__ == '__main__':
    unittest.main()