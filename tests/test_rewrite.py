"""Offline checks for independent drafting, protected material and fail-closed review."""
import json
import contextlib
import io
import subprocess
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from slopmonster import rewrite
from slopmonster.meaning import facts, edition_changes
from slopmonster.editorial import differences
from slopmonster.voice import measure


SOURCE = 'Deploy the application to staging before rolling it out to production.'
DRAFTS = {
    'fr': 'Déployez l’application en préproduction avant de la mettre en production.',
    'es': 'Antes de pasar a producción, despliega la aplicación en preproducción.',
    'en': 'Deploy the app to staging first, before the production rollout.',
}


class Rewrite(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / 'article.md'
        self.out = self.root / 'article.rewrites'
        self.path.write_text(SOURCE)
        self.calls = []
        self.language = 'en'
        self.drafts = dict(DRAFTS)
        self.problems = []
        self.claim = 'Preproduction deployment precedes the production rollout'
        self.quote = None
        self.resolution = 'equivalent'
        self.review_quote = None
        capture = contextlib.ExitStack()
        self.addCleanup(capture.close)
        capture.enter_context(contextlib.redirect_stdout(io.StringIO()))
        capture.enter_context(contextlib.redirect_stderr(io.StringIO()))
        for key, value in [('find_codex', 'test-codex'), ('final_reply', self.model)]:
            mocked = patch.object(rewrite, key, return_value=value) if key == 'find_codex' else patch.object(rewrite, key, side_effect=value)
            mocked.start()
            self.addCleanup(mocked.stop)

    def model(self, binary, prompt, timeout, *, schema):
        data = json.loads(prompt.split('\nDATA\n')[1])
        self.calls.append(data)
        if data['stage'] == 'brief':
            return json.dumps(dict(language=self.language, purpose='Give release instructions',
                                   audience='operators', voice='direct', structure='one paragraph',
                                   claims=[dict(meaning=self.claim, quote=self.quote or data['source'])]))
        if data['stage'] == 'write':
            text = self.drafts[data['target']]
            return json.dumps(dict(draft=text.pop(0) if isinstance(text, list) else text))
        result = dict(language=data['target'], issues=self.problems,
                      coverage=[dict(id=1, quote=self.review_quote or data['draft'], status='preserved')])
        if data['signals']:
            result['resolutions'] = {
                key: dict(status=self.resolution, original=data['source'], draft=data['draft'],
                          reason='Checked the order of the two deployments.') for key in data['signals']}
        return json.dumps(result)

    def run_cli(self, *args):
        return rewrite.rewrite_cli([str(self.path), '--to', *args])

    def report(self):
        return json.loads((self.out / 'report.json').read_text())

    def test_independent_editions(self):
        self.assertEqual(self.run_cli('en,fr,es', '--context', 'technical'), 0)
        self.assertEqual(self.path.read_text(), SOURCE)
        self.assertEqual([x['stage'] for x in self.calls], ['brief'] + ['write','verify']*3)
        for data in self.calls:
            if data['stage'] == 'write':
                self.assertNotIn(SOURCE, json.dumps(data))
                self.assertIn(self.claim, data['brief']['claims'])
                self.assertEqual(data['context'], 'technical')
                self.assertFalse(any(text in json.dumps(data) for text in DRAFTS.values()))
            if data['stage'] == 'verify':
                self.assertEqual(data['source'], SOURCE)
        for lang, text in DRAFTS.items():
            self.assertEqual((self.out/f'article.{lang}.md').read_text().strip(), text)

    def test_deploy_is_not_test(self):
        self.drafts['fr'] = ['Testez en préproduction avant la mise en production.', DRAFTS['fr']]
        self.assertEqual(self.run_cli('fr'), 0)
        self.assertEqual(len([c for c in self.calls if c['stage'] == 'write']), 2)
        self.assertIn('test', str(self.calls[-2]['feedback']))
        self.assertEqual(self.report()['editions'][0]['score'], 6)

    def test_model_review_can_block_clean_style(self):
        self.problems = ['Adds a test of the application']
        self.assertEqual(self.run_cli('fr', '--attempts', '1'), 1)
        self.assertFalse((self.out/'article.fr.md').exists())
        self.assertTrue((self.out/'article.fr.review.md').is_file())
        self.assertEqual(self.report()['editions'][0]['score'], 6)

    def test_native_sequence_can_be_expressed_in_reverse_order(self):
        self.drafts['es'] = 'Despliega primero la aplicación en preproducción y solo después en producción.'
        self.assertEqual(self.run_cli('es', '--attempts', '1'), 0)
        first = self.report()['editions'][0]['attempts'][0]
        self.assertEqual(first['signals']['terms'], [['before'], ['after']])
        self.assertEqual(first['resolutions']['terms']['draft'], self.drafts['es'])

    def test_reversed_obligation_is_blocked(self):
        self.resolution = 'changed'
        self.drafts['es'] = 'Despliega la aplicación en preproducción después de pasar a producción.'
        self.assertEqual(self.run_cli('es', '--attempts', '1'), 1)

    def test_french_source(self):
        self.language = 'fr'
        self.path.write_text(DRAFTS['fr'])
        self.assertEqual(self.run_cli('es'), 0)
        self.assertEqual(self.report()['source_language'], 'fr')

    def test_wrong_numbers_cannot_be_approved_by_model(self):
        self.path.write_text('Wait two days.')
        self.drafts['fr'] = 'Attendez dix jours.'
        self.assertEqual(self.run_cli('fr', '--attempts', '1'), 1)
        self.assertEqual([x['stage'] for x in self.calls], ['brief','write'])

    def test_clock_notation_does_not_force_literal_formatting(self):
        source = facts('el viernes a las 18:00', 'es')
        self.assertEqual(source, facts('vendredi à 18 h', 'fr'))
        self.assertEqual(source, facts('Friday at 6 p.m.', 'en'))
        self.assertNotEqual(source, facts('vendredi dans 18 h', 'fr'))
        self.assertNotEqual(source, facts('vendredi à 18 h 30', 'fr'))
        self.assertNotEqual(source, facts('Friday at 6 AM', 'en'))

    def test_compact_french_times(self):
        for fr, en in [('18h', '6pm'), ('18 h', '6 p.m.'), ('21h20', '9:20pm'),
                       ('21\u202fh\u202f20', '9:20 PM'), ('0h', '12 am'), ('12h', '12 pm')]:
            with self.subTest(fr=fr):
                self.assertFalse(edition_changes(en, fr, 'fr'))
                self.assertFalse(differences(fr, en, 'fr'))
        self.assertTrue(differences('Ouverture à 21h20.', 'Ouverture à 21h30.', 'fr'))
        self.assertTrue(edition_changes('6pm', '18h30', 'fr'))
        self.assertEqual(facts('pendant 18h', 'fr'), facts('for 18 hours', 'en'))
        self.assertNotEqual(facts('pendant 18h', 'fr'), facts('à 18h', 'fr'))

    def test_rendezvous(self):
        fixed, relative = 'RDV à 18h', 'RDV dans 2h'
        for wording in ('Appointment at 6pm', 'Appointment at 6:00pm'):
            self.assertFalse(edition_changes(wording, fixed, 'fr'))
        self.assertFalse(edition_changes('Appointment in 2 hours', relative, 'fr'))
        self.assertFalse(edition_changes('Appointment in two hours', 'Cita dentro de dos horas', 'es'))
        self.assertTrue(edition_changes('Appointment at 2 am', relative, 'fr'))
        self.assertTrue(edition_changes('Appointment for two hours', relative, 'fr'))
        self.assertFalse(edition_changes('The appointment lasts two hours.', 'Le rendez-vous dure deux heures.', 'fr'))
        self.assertTrue(differences(relative, 'RDV à 2h', 'fr'))
        self.assertTrue(differences(relative, 'RDV pendant 2h', 'fr'))
        self.language = 'fr'
        self.path.write_text(relative)
        self.drafts['en'] = ['Appointment at 2 pm', 'Appointment in 2 hours']
        self.assertEqual(self.run_cli('en'), 0)
        self.assertEqual(len(self.report()['editions'][0]['attempts']), 2)

    def test_incomplete_review_is_invalid(self):
        def partial(*args, **kwargs):
            payload = json.loads(self.model(*args, **kwargs))
            if 'coverage' in payload:
                payload['coverage'] = []
            return json.dumps(payload)
        with patch.object(rewrite, 'final_reply', side_effect=partial):
            with self.assertRaises(SystemExit) as exc:
                self.run_cli('fr')
        self.assertEqual(exc.exception.code, 2)
        self.assertFalse(self.out.exists())

    def test_style_retry_and_failed_verification(self):
        self.drafts['fr'] = ['Une offre innovante. ' + DRAFTS['fr'], DRAFTS['fr']]
        self.review_quote = 'Fabricated review evidence'
        with self.assertRaises(SystemExit) as exc:
            self.run_cli('fr')
        self.assertEqual(exc.exception.code, 2)
        self.assertEqual([x['stage'] for x in self.calls], ['brief','write','write','verify'])
        self.assertIn('innovante', str(self.calls[2]['feedback']))
        self.assertFalse(self.out.exists())

    def test_protected_material(self):
        text = ('Use `API_URL`, --dry-run, getToken() and AcmeX. [Help](/help) {{name}}.\n'
                '~~~sh\nmake run\n~~~')
        self.path.write_text(text)
        self.drafts['en'] = text.replace('API_URL','URL').replace('/help','/a').replace('make run','make test')
        self.assertEqual(self.run_cli('en', '--attempts', '1', '--keep', 'AcmeX'), 1)
        required = self.calls[1]['protected']
        self.assertEqual(required['identifiers'], ['--dry-run','getToken()'])
        self.assertEqual(required['placeholders'], ['{{name}}'])
        self.assertEqual(required['fixed terms'], ['AcmeX'])
        issues = str(self.report()['editions'][0]['attempts'][0]['issues'])
        for term in ('inline code', 'code blocks', 'link targets'):
            self.assertIn(term, issues)

    def test_preflight(self):
        for args in [('fr,fr',), ('auto',), ('it',), ('fr','--attempts','0'), ('es','--profile','fr=unknown')]:
            with self.assertRaises(SystemExit):
                self.run_cli(*args)
        self.assertEqual(self.calls, [])

    def test_timeout_does_not_save_partial_work(self):
        self.drafts['fr'] = DRAFTS['fr']
        def interrupted(*args, **kwargs):
            if len(self.calls) == 3:
                raise subprocess.TimeoutExpired('codex', 1)
            return self.model(*args, **kwargs)
        with patch.object(rewrite, 'final_reply', side_effect=interrupted):
            with self.assertRaises(SystemExit) as exc:
                self.run_cli('fr,es')
        self.assertEqual(exc.exception.code, 124)
        self.assertFalse(self.out.exists())

    def test_source_can_be_spanish(self):
        self.language = 'es'
        self.path.write_text(DRAFTS['es'])
        self.assertEqual(self.run_cli('fr,en', '--lang', 'es-MX'), 0)
        self.assertEqual(self.report()['source_language'], 'es-MX')

    def test_invalid_evidence(self):
        self.quote = 'Not in the original'
        with self.assertRaises(SystemExit) as exc:
            self.run_cli('en')
        self.assertEqual(exc.exception.code, 2)
        self.assertFalse(self.out.exists())

    def test_qualified_regional_terms_and_voice(self):
        terms = self.root/'terms.toml'
        terms.write_text('[[term]]\nen="staging"\nfr="recette"\nfr-CA="préproduction"\n')
        profile = self.root/'voice.json'
        data = measure([('example.md', DRAFTS['fr'])], 'fr-CA')
        profile.write_text(json.dumps(dict(data, version=1, lang='fr-CA', avoid=['jamais'])))
        self.drafts['fr-CA'] = [DRAFTS['fr'].replace('préproduction','recette'), DRAFTS['fr']]
        self.assertEqual(self.run_cli('fr-CA', '--glossary', str(terms), '--profile', f'fr-CA={profile}'), 0)
        self.assertEqual(self.calls[1]['terms']['staging'], 'préproduction')
        self.assertIn('jamais', self.calls[1]['profile']['avoid'])

    def test_no_overwrites(self):
        self.out.mkdir()
        with self.assertRaises(SystemExit):
            self.run_cli('fr')
        self.assertEqual(self.calls, [])


if __name__ == '__main__':
    unittest.main()
