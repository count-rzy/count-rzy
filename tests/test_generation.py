import hashlib
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / 'README.md').read_text(encoding='utf-8')
SOURCE = ROOT.parent / 'work' / 'README.md'
SRC_PATTERN = re.compile(r'<img\b[^>]*\bsrc="(https?://[^"]+)"')

class GeneratedReadmeTests(unittest.TestCase):
    def test_original_repo_readme_hash(self):
        if SOURCE.exists():
            blob = SOURCE.read_bytes()
            git_sha = hashlib.sha1(f'blob {len(blob)}\0'.encode() + blob).hexdigest()
            self.assertEqual(git_sha, '337d335c9ecbca04abae45f1df8239f170bf48de')

    def test_icon_sources_preserved(self):
        manifest = json.loads((ROOT / 'scripts/rzy-content.json').read_text())
        refs = [re.search(r'\bsrc="(https?://[^"]+)"', item['tag']).group(1)
                for icons in manifest['logo_groups'].values() for item in icons]
        self.assertEqual(len(refs), 34)
        self.assertEqual(sorted(refs), sorted(SRC_PATTERN.findall(README)))
        self.assertEqual(list(map(len, manifest['logo_groups'].values())), [10,5,9,10])

    def test_preserve_moving_assets_and_links(self):
        for needle in ('./assets/hero-forward.svg', './assets/ai-industrial.svg',
                       './assets/footer.svg', 'https://github.com/count-rzy?tab=repositories',
                       'https://t.me/count_rzy'):
            self.assertIn(needle, README)
        self.assertEqual(README.count('./assets/hero-forward.svg'), 1)
        self.assertEqual(README.count('./assets/ai-industrial.svg'), 1)
        self.assertEqual(README.count('./assets/footer.svg'), 1)

    def test_every_section_has_single_heading(self):
        for n in range(1, 6):
            self.assertEqual(README.count(f'<h2 id="rzy-section-{n:02d}">'), 1)
        self.assertNotIn('| Frontend | Backend | Engineering workflow |', README)
        for text in ('UI components, state, responsive layouts',
                     'Authentication, data models, REST endpoints',
                     'Planning, testing, AI-assisted iteration'):
            self.assertIn(text, README)

    def test_generated_svg_is_self_contained(self):
        paths = sorted((ROOT / 'assets').glob('rzy-*.svg'))
        self.assertEqual(len(paths), 21)
        for path in paths:
            txt = path.read_text()
            ET.fromstring(txt)
            self.assertNotIn('<script', txt)
            self.assertNotIn('http://', txt.replace('http://www.w3.org/2000/svg',''))
            self.assertNotIn('<image ', txt)
            self.assertNotIn('<animate', txt)  # original animation files are untouched

    def test_generator_idempotent(self):
        r = subprocess.run([sys.executable, str(ROOT / 'scripts/generate_rzy_readme.py'),
                            '--root', str(ROOT), '--check'], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

if __name__ == '__main__':
    unittest.main()
