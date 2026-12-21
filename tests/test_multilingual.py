"""Public CLI and cross-command regressions for the multilingual review."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from slopmonster.resume_export import reference_checks


def cli(*args, stdin=''):
    r = subprocess.run([sys.executable, ROOT / 'tools/deslop.py', *args], input=stdin,
                       encoding='utf-8', capture_output=True, cwd=ROOT)
    if 'Traceback' in r.stderr:
        raise AssertionError(r.stderr)
    return r


class Multilingual(unittest.TestCase):
    def test_exact_english_output(self):
        cases = [
            (['examples/gate-sample.txt'], 0, '33 words of visible copy\n\n\n  score 6/6  CLEAN\n'),
            (['--text', 'Four teams work on Project M. The fifth is on leave.'], 1,
             '11 words of visible copy\n\n  aphoristic clause-pairing:\n'
             '    · ordinal-drumbeat  (Four teams work on Project M. … The fifth is on leave.)\n'
             '\n  score 5/6  needs a cleanse\n'),
            (['--text', 'Our seamless platform leverages robust tooling.'], 1,
             '6 words of visible copy\n\n  AI vocabulary:\n    · leverage  (1)\n'
             '    · seamless  (1)\n    · robust  (1)\n\n  score 5/6  needs a cleanse\n'),
        ]
        for args, code, output in cases:
            for opts in ([], ['--lang', 'en']):
                r = cli(*opts, *args)
                self.assertEqual((r.returncode, r.stdout, r.stderr), (code, output, ''))

    def test_shipped_translations(self):
        for lang in ('fr', 'es'):
            for flag in (lang, 'auto'):
                r = cli('--lang', flag, f'examples/gate-sample.{lang}.txt')
                self.assertEqual(r.returncode, 0, r.stdout)
                self.assertIn('6/6', r.stdout)
                if flag == 'auto':
                    self.assertIn(f'auto → {lang}', r.stderr)

    def test_detection(self):
        for text, lang, explanation in [
                ('La solución ideal.', 'en', 'tie'), ('Acme 2000.', 'en', 'no signal'),
                ('Le devis est pour vous.', 'fr', 'highest'),
                ('El precio es para los dos.', 'es', 'highest'),
                ('The price is fixed. Le devis est pour vous.', 'fr', 'auto'),
                ('Une solution.', 'fr', 'weak signal')]:
            r = cli('--lang', 'auto', '--text', text)
            self.assertIn(f'auto → {lang}', r.stderr)
            self.assertIn(explanation, r.stderr)
            self.assertEqual(r.stdout, cli('--lang', lang, '--text', text).stdout)

    def test_regional_advice(self):
        for lang, text, tip in [
                ('fr-CA', 'Le week-end arrive.', 'fin de semaine'),
                ('fr-FR', 'En fin de semaine.', 'week-end'),
                ('es-ES', 'Usa la computadora.', 'ordenador'),
                ('es-419', 'Abre el ordenador.', 'computador'),
                ('es-MX', 'Usa el móvil.', 'celular'),
                ('fr', 'Ce bouton vous permet de télécharger le reçu.', 'Vous pouvez'),
                ('es', 'Este botón te permite descargar el recibo.', 'Puedes')]:
            r = cli('--lang', lang, '--text', text)
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertIn(tip, r.stdout)
            self.assertIn('6/6', r.stdout)
        for lang, text in [('fr', 'Ce guide vous aide à choisir.'), ('es', 'La guía te ayuda a elegir.')]:
            self.assertEqual(cli('--lang', lang, '--text', text).returncode, 1)
            self.assertEqual(cli('--lang', lang, '--context', 'email', '--text', text).returncode, 0)

    def test_typography_and_locations(self):
        for space in ['', ' ', '\u202f', '\xa0']:
            r = cli('--lang', 'fr', '--text', f'Le résultat{space}? Nous gagnons du temps.')
            self.assertEqual(r.returncode, 1, r.stdout)
        self.assertEqual(cli('--lang', 'fr', '--text', 'Le résultat ?').returncode, 0)
        md = '~~~\ninnovante\n~~~\n\n' + unicodedata.normalize('NFD', 'Une offre révolutionnaire.')
        r = cli('--lang', 'fr', '--markdown', '--lines', '-', stdin=md)
        self.assertIn('<stdin>:5 [révolutionnaire]', r.stdout)
        self.assertNotIn('<stdin>:2', r.stdout)
        with tempfile.TemporaryDirectory() as work:
            page = Path(work) / 'page.html'
            page.write_text('<p>Innovador</p>\n<section id="s"><b hidden>Innovadora</b>\n'
                            'Más de 10.000 clientes.</section>', encoding='utf-8')
            for extra, code in [([], 1), (['--allow-proof'], 0)]:
                r = cli('--lang', 'es', '--view', 's', '--lines', *extra, page)
                self.assertEqual(r.returncode, code, r.stdout)
                self.assertIn(f'{page}:3', r.stdout)
                self.assertIn('10.000 clientes', r.stdout)
                self.assertNotIn('Innovador', r.stdout)

    def test_commitments(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / 'old.txt'
            for lang, before, after in [
                ('fr', 'Livraison vendredi.', 'Livraison lundi.'),
                ('es', 'Entrega el viernes.', 'Entrega el lunes.'),
                ('es', 'Entrega el viernes.', 'No entrega el viernes.'),
                ('fr', 'Nous pouvons livrer.', 'Nous ne pouvons pas livrer.'),
                ('es', 'Cuesta 45 USD.', 'Cuesta 45 MXN.'),
                ('fr', 'Le tarif est de 45 €.', 'Le tarif est de 45 $.'),
                ('es', 'Entrega en 3 días.', 'Entrega en 3 semanas.'),
                ('fr', 'Tu recevras le colis.', 'Vous recevrez le colis.'),
                ('es', 'Puedes venir tú.', 'Puede venir usted.'),
                ('fr', 'Nous livrerons demain.', 'Nous livrons demain.'),
                ('es', 'Podría llegar hoy.', 'Llegará hoy.'),
                ('fr', 'Nous avons aidé au prototype.', 'J’ai dirigé la mise en production.'),
                ('es', 'Nuestro equipo apoyó el piloto.', 'Yo lideré el paso a producción.'),
            ]:
                path.write_text(before, encoding='utf-8')
                r = cli('compare', '--lang', lang, path, '-', stdin=after)
                self.assertEqual(r.returncode, 1, (before, after, r.stdout))
                self.assertIn(before, r.stdout)
                self.assertIn(after, r.stdout)
                if 'production' in after or 'producción' in after:
                    self.assertEqual(r.stdout.count('→'), 3, r.stdout)
                self.assertEqual(cli('compare', '--lang', lang, path, '-', stdin=before).returncode, 0)
            path.write_text('Merci de confirmer vendredi.', encoding='utf-8')
            self.assertEqual(cli('compare', '--lang', 'fr', path, '-', stdin='Merci de répondre vendredi.').returncode, 0)

    def test_keyword_workflows(self):
        r = cli('seo', '--lang', 'fr', '--format', 'markdown', '--keyword', 'emploi', '-',
                stdin="# L’emploi\n\nLe taux d’emploi dans les villes.")
        self.assertIn('emploi (2)', r.stdout)
        self.assertIn('2 occurrences', r.stdout)
        self.assertIn('H1: présent', r.stdout)
        self.assertNotRegex(r.stdout, r'\bles \(')
        r = cli('seo', '--lang', 'es-MX', '--keyword', 'café', '-', stdin='El café y el cafe\u0301.')
        self.assertIn('café (2)', r.stdout)
        self.assertIn('40.00%', r.stdout)
        self.assertNotRegex(r.stdout, r'\bel \(')
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / 'posting.md'
            path.write_text('Analyse de données et gestion d’équipe.', encoding='utf-8')
            r = cli('align', '--lang', 'fr', path, '-', '--keyword', 'équipe', stdin='Équipe de trois personnes.')
            self.assertIn('demande: Analyse', r.stdout)
            self.assertIn('texte: Équipe', r.stdout)
            path.write_text('Gestión de proyectos.', encoding='utf-8')
            r = cli('align', '--lang', 'es', path, '-', '--keyword', 'gestión', stdin='Desarrollo de programas.')
            self.assertIn('borrador: sin coincidencia exacta', r.stdout)
        for name in ['Expérience professionnelle', 'Formación académica', 'Idiomas', 'Compétences']:
            self.assertTrue(reference_checks('SQL', '# ' + name, []))
            self.assertFalse(reference_checks(name, '# ' + name, []))


if __name__ == '__main__':
    unittest.main()
