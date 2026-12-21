"""Reproduce the v0.3.0 blind spots and guard against literal translation tests."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from slopmonster.editorial import differences
from slopmonster.meaning import edition_changes


class Meaning(unittest.TestCase):
    def test_examples(self):
        for lang, suffix, old, new in [('en', '', 'Six', 'Seven'), ('fr', '.fr', 'Six', 'Sept'),
                                       ('es', '.es', 'Seis', 'Siete')]:
            draft = (ROOT / f'examples/gate-sample{suffix}.txt').read_text()
            self.assertTrue(differences(draft, draft.replace(old, new), lang))
            self.assertFalse(differences(draft, draft, lang))

    def test_contract(self):
        for lang, original, edit in [
            ('en', 'Ana pays Luis €500 on Friday.', 'Luis pays Ana €500 on Friday.'),
            ('fr', 'Ana verse 500 € à Luis vendredi.', 'Luis verse 500 € à Ana vendredi.'),
            ('es', 'Ana paga 500 € a Luis el viernes.', 'Luis paga 500 € a Ana el viernes.'),
            ('en', 'We ship in two working days.', 'We ship in ten working days.'),
            ('fr', 'Nous livrons sous deux jours.', 'Nous livrons sous dix jours.'),
            ('es', 'Entregamos en dos días.', 'Entregamos en diez días.'),
            ('en', 'The price includes installation.', 'The price excludes installation.'),
            ('fr', 'La pose est comprise dans le prix.', 'La pose est facturée en supplément.'),
            ('es', 'El precio incluye la instalación.', 'El precio excluye la instalación.'),
            ('en', 'Ana must sign.', 'Luis must sign.'),
            ('fr', 'Ana doit signer.', 'Luis doit signer.'),
            ('es', 'Ana debe firmar.', 'Luis debe firmar.'),
        ]:
            with self.subTest(original):
                self.assertTrue(differences(original, edit, lang))
        self.assertFalse(differences('Ana pays Luis €500 on Friday.', 'On Friday, Ana pays Luis €500.', 'en'))

    def test_editions(self):
        source = 'Ana pays Luis €500 on Friday. Delivery in two days. [Terms](/terms)'
        translated = 'Ana verse 500 € à Luis vendredi. Livraison sous 2 jours. [Conditions](/terms)'
        self.assertFalse(edition_changes(source, translated, 'fr'))
        for old, new in [('500', '550'), ('vendredi', 'lundi'), ('2 jours', '2 mois'), ('/terms', '/a'),
                         ('Ana verse 500 € à Luis', 'Luis verse 500 € à Ana')]:
            self.assertTrue(edition_changes(source, translated.replace(old, new), 'fr'), new)
        self.assertFalse(edition_changes('We may wait.', 'Podemos esperar.', 'es'))
        self.assertTrue(edition_changes('We may wait.', 'Debemos esperar.', 'es'))


if __name__ == '__main__':
    unittest.main()
