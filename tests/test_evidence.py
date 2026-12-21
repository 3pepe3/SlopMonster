"""Model boundaries, independent benchmark intake and editorial findings."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from benchmark import checked_cases, evaluate
from slopmonster import reader, suggestions
from slopmonster.meaning import edition_changes
from slopmonster.review import review


class Evidence(unittest.TestCase):
    @patch.object(suggestions, 'find_codex', return_value='codex')
    @patch.object(suggestions, 'final_reply')
    def test_suggestions(self, model, _):
        draft = 'We leverage maps on Friday.'
        original = 'We use maps on Friday.'
        row = review(draft, original=original)
        item = dict(reason='Use a direct verb.', alternative=original, evidence='use maps', question='')
        model.return_value = json.dumps({'item0': item})
        suggestions.suggest(row, draft, original)
        self.assertEqual(row['findings'][0]['editor'], item)
        for override in [dict(evidence='invented'), dict(alternative='We use maps on Tuesday.'),
                         dict(alternative=''), dict(alternative='Line one\nLine two')]:
            model.return_value = json.dumps({'item0': dict(item, **override)})
            with self.assertRaises(ValueError):
                suggestions.suggest(review(draft), draft, original)
        item.update(alternative='', evidence='', question='What is the source?')
        model.return_value = json.dumps({'item0': item})
        suggestions.suggest(review('500 customers.'), '500 customers.')

    @patch.object(reader, 'find_codex', return_value='codex')
    @patch.object(reader, 'final_reply')
    def test_open_questions(self, model, _):
        for audience in ('customer', 'developer', 'executive', 'recruiter', 'blog'):
            questions = reader.QUESTIONS[audience]
            model.return_value = json.dumps({k: dict(status='unclear', answer='Missing.', quote='') for k in questions})
            with patch.object(reader, 'read_input', return_value='Draft.'), patch('builtins.print') as output:
                self.assertEqual(reader.reader_cli([audience, '-']), 1)
                output.assert_any_call('Open questions')

    def test_review_intake(self):
        rows = [dict(pair='A', lang=l, author='A', reviewer='B', permission='approved',
                     reviewed_on='2025-01-01', region='UK', groups=[], changed=False,
                     context='blog', text=t, edited=t) for l, t in zip(('en','fr','es'), ('Today.', 'Ici.', 'Hoy.'))]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'cases.jsonl'
            def load(items):
                path.write_text('\n'.join(map(json.dumps, items)))
                return evaluate(checked_cases(path))
            self.assertEqual(load(rows)['aligned'], 1)
            for items in (rows[:2], rows+rows, [dict(rows[0], reviewer='A')], [dict(rows[0], permission='')]):
                with self.assertRaises(ValueError):
                    load(items)

    def test_contradictions_and_numbers(self):
        for lang, line in [('en','The price includes installation. The price excludes installation.'),
                           ('fr','Le prix inclut la pose. Le prix exclut la pose.'),
                           ('es','El precio incluye la instalación. El precio excluye la instalación.')]:
            row = review(line, lang=lang)
            self.assertTrue(row['review'])
            self.assertEqual(row['score'], 6)
        for lang, translated in [('fr','quatre-vingt-dix-neuf jours, 10 000 €'),
                                 ('es','noventa y nueve días, 10.000 €')]:
            self.assertFalse(edition_changes('ninety-nine days, €10,000', translated, lang))


if __name__ == '__main__':
    unittest.main()
