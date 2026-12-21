"""Public behavior across the report formats, editor, Git, catalogue and voice."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from slopmonster.review import review
from slopmonster.reader import QUESTIONS
from slopmonster.server import score, compare, editions


class Workbench(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)

    def cli(self, *args, data='', code=0):
        proc = subprocess.run([sys.executable, ROOT / 'tools/deslop.py', *args], cwd=self.root,
                              input=data, capture_output=True, encoding='utf-8')
        self.assertNotIn('Traceback', proc.stderr)
        self.assertEqual(proc.returncode, code, proc.stderr + proc.stdout)
        return proc.stdout

    def write(self, name, text):
        path = self.root / name
        path.write_text(text, encoding='utf-8')
        return path

    def test_scored_reports(self):
        for lang, line in [('fr','Une offre innovante.'), ('es','Una oferta innovadora.'),
                           ('en','A seamless offer.')]:
            text = '~~~\nrobust\n~~~\n' + line
            out = self.cli('--lang', lang, '--markdown', '--format', 'json', '-', data=text, code=1)
            row, = json.loads(out)
            self.assertEqual(row['score'], 5)
            item, = row['findings']
            self.assertEqual(item['line'], 4)
            self.assertEqual(item['excerpt'], line)
            self.assertTrue(item['message'] and item['suggestion'])
            self.assertNotIn(' .', item['suggestion'])
            self.assertEqual(score(text, lang, markdown=True)['score'], row['score'])
        out = self.cli('review','-', '--format', 'sarif', data='Fine.\nWe leverage logs.', code=1)
        result, = json.loads(out)['runs'][0]['results']
        self.assertEqual(result['locations'][0]['physicalLocation']['region']['startLine'], 2)
        self.assertEqual(result['ruleId'], 'vocab')
        self.assertEqual(self.cli('--format','github','--text','Fine.'), '')
        self.assertFalse(json.loads(self.cli('--format','json','--allow-proof','--text','500 customers.'))[0]['review'])

    def test_document(self):
        sample = ('We test the form after lunch.\n\nWe test the site before lunch.\n\n'
                  'We test the roof each week.\n\nExperts agree this works very well. '
                  'The cats reduce costs today. The cats cut expenses today.')
        row = review(sample)
        groups = {r['group'] for r in row['findings']}
        self.assertTrue({'opening', 'authority', 'conclusion', 'cadence'} <= groups, groups)
        self.assertFalse(row['review'])
        self.assertEqual(row['score'], 6)
        for lang, cue in [('fr','Des études montrent que la terre tourne.'),
                          ('es','Los expertos coinciden en este punto.')]:
            self.assertIn('authority', [f['group'] for f in review(cue, lang=lang)['findings']])
        for audience in ('customer', 'developer', 'executive', 'recruiter', 'job', 'email', 'blog'):
            self.assertGreaterEqual(len(QUESTIONS[audience]), 2)

    def test_config(self):
        config = self.write('.slopmonster.toml','avoid = ["stardust"]\n[allow]\nrobust = "named method"\n')
        row, = json.loads(self.cli('review', '-', '--format', 'json', data='Robust fit.'))
        self.assertEqual(row['findings'][0]['message'], 'named method')
        self.cli('review', '-', data='Stardust.', code=1)
        self.cli('--text', 'Robust fit.', code=1)
        self.cli('review','-', data='500 customers.', code=1)
        for text in ['fake = 1','[allow]\nrobust = ""', 'avoid = ["a"]\n[allow]\na="x"']:
            config.write_text(text)
            self.cli('review', '-', data='Anything.', code=2)

    def test_editor(self):
        path = self.write('draft.txt','We leverage tools.\nWe leverage maps.\n')
        output = self.root/'edited.txt'
        args = ['edit', path, '--output', output]
        self.cli(*args, data='a\nu\na\nr\nu\ne\nWe read maps.\ns\n')
        self.assertEqual(output.read_text(), 'We use tools.\nWe read maps.\n')
        self.assertIn('leverage', path.read_text())
        self.cli(*args, data='s\n', code=2)
        output.unlink()
        self.cli(*args, data='e\nWe need six days.\ns\nno\nq\n')
        self.assertFalse(output.exists())

    def test_voice(self):
        path = self.write('draft.md', 'Read my letter. Read my letter. Read my letter.')
        self.cli('voice', 'learn', '.', '--avoid', 'invoice')
        profile = self.root / '.slopmonster-voice-en.json'
        self.assertEqual(profile.stat().st_mode & 0o777, 0o600)
        self.assertNotIn('Read my letter.', profile.read_text())
        self.cli('voice','learn','.',code=2)
        self.cli('voice','check',path)
        self.cli('voice','check',path,'--profile',profile,'--lang','es',code=2)
        path.write_text('Read my invoice.')
        report = json.loads(self.cli('voice','check',path,code=1))
        self.assertIn('avoid: invoice',report['flags'])

    def test_batch_and_diff(self):
        def git(*args):
            subprocess.run(['git', *args], cwd=self.root, capture_output=True, check=True)
        git('init','-q')
        path = self.write('a, b.md', 'Unlock the door.\nFine.\n')
        self.write('b.html', '<p>Fine.</p><script>leverage()</script>')
        self.write('hidden.py', 'leverage')
        git('add','.')
        git('-c','user.name=Test','-c','user.email=test@example.com','commit','-qm','base')
        path.write_text('Unlock the door.\nWe leverage tools.\n')
        out = self.cli('diff','--format','github', code=1)
        self.assertIn('::warning file=a%2C b.md,line=2', out)
        self.assertNotIn('line=1',out)
        self.assertEqual(len(json.loads(self.cli('scan','.','--format','json',code=1))),2)
        self.cli('diff','--base','--invalid',code=2)

    def test_source(self):
        a = self.write('old.txt','We file travel invoices on Friday. <script>alert("x")</script>')
        b = self.write('new.txt','We leverage travel invoices on Monday.')
        out = self.cli('review', b, '--source', a, '--format', 'html', code=1)
        self.assertIn('&lt;script&gt;', out)
        self.assertNotIn('<script>', out)
        self.assertIn('Before',out)
        row, = json.loads(self.cli('review', b, '--source', a, '--format', 'json',code=1))
        self.assertEqual(row['findings'][0]['source_excerpt'], a.read_text())
        self.assertTrue(compare(a.read_text(),b.read_text())['changes'])

    def test_editions(self):
        paths = [ROOT / f'examples/gate-sample{suffix}.txt' for suffix in ('','.fr','.es')]
        self.cli('multilingual',*paths)
        rows = editions(*(p.read_text() for p in paths))['editions']
        self.assertFalse(any(r['review'] for r in rows))
        es = self.write('es.txt', paths[-1].read_text().replace('Seis','Siete'))
        output = self.cli('multilingual',*paths[:2],es,'--format','json',code=1)
        self.assertEqual(json.loads(output)[2]['edition_changes']['quantities'],[['6'],['7']])

    def test_export(self):
        cmd = [sys.executable, ROOT/'tools/export_rules.py']
        data = subprocess.check_output(cmd,text=True)
        target = self.write('rules.mjs',data)
        subprocess.run([*cmd,'--check', target],check=True)
        target.write_text(data.replace('"maxScore": 6','"maxScore": 7'))
        self.assertEqual(subprocess.run([*cmd,'--check',target],capture_output=True).returncode,1)


if __name__ == '__main__':
    unittest.main()
