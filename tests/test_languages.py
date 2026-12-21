#!/usr/bin/env python3
"""Regression tests for French and Spanish scoring.

Run: python3 tests/test_languages.py

Same two directions as test_deslop.py: every widening is paired with a
must-stay-clean case. English is covered there; the checks here also pin
that the default, with no --lang, still scores English exactly as before.
"""
import contextlib
import io
import os
import re
import subprocess
import sys

here = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'tools'))
sys.path.insert(0, here)
from deslop import audit, report, MAX_SCORE
from slopmonster.clause_pairing import clause_pairing
from slopmonster.language_rules import LANGUAGES, root_pattern
from slopmonster.languages import detect_language

fails = []


def check(name, cond, detail=''):
    if not cond:
        fails.append(f'{name}: {detail}')


def groups(text, lang):
    return {k for k, v in audit(text, lang=lang).items() if v} - {'echo', 'advice'}


def score(text, lang):
    with contextlib.redirect_stdout(io.StringIO()):
        return report(audit(text, lang=lang))


def pairing(text, lang):
    scored, advisory = clause_pairing(text, lang=lang)
    return [label for label, _ in scored]


# ── every catalogue stem still fires in its own base form ───────────────────
for lang, rules in LANGUAGES.items():
    for word in rules['vocab']:
        check(f'{lang} base form "{word}"', re.search(root_pattern(word), word),
              'root pattern no longer matches its own base word')
    for word in rules['vocab_exact']:
        check(f'{lang} exact form "{word}"',
              'vocab' in groups(f'Nous {word} ici.' if lang == 'fr'
                                else f'Nosotros {word} aquí.', lang),
              'not detected')

# ── inflections fire too ────────────────────────────────────────────────────
for word in ('innovante', 'révolutionnaire', 'optimiser', 'robustesse'):
    check(f'fr inflection "{word}"',
          'vocab' in groups(f'Acme mise sur une approche {word}.', 'fr'), 'missed')
for word in ('innovadora', 'revolucionario', 'optimizar', 'robusta'):
    check(f'es inflection "{word}"',
          'vocab' in groups(f'Acme apuesta por un enfoque {word}.', 'es'), 'missed')

# ── constructions ───────────────────────────────────────────────────────────
for bad in ("Ce n'est pas seulement un outil, c'est une plateforme.",
            'Que vous soyez débutant ou expert, commencez ici.',
            "C'est là que Acme intervient.",
            'Le résultat? Les équipes livrent plus vite.',
            'Prêt à commencer?'):
    check('fr construction caught', 'phrases' in groups(bad, 'fr'), bad)
for bad in ('No es solo una herramienta, es una plataforma.',
            'Ya seas principiante o experto, empieza aquí.',
            'Ahí es donde entra Acme.',
            '¿El resultado? Los equipos entregan antes.',
            '¿Listo para empezar?'):
    check('es construction caught', 'phrases' in groups(bad, 'es'), bad)

check('fr plain "que vous soyez" is clean',
      'phrases' not in groups('Vérifiez que vous soyez sur la dernière version.', 'fr'))
check('es plain "ya seas" is clean',
      'phrases' not in groups('Ya seas cliente, tu versión se actualiza sola.', 'es'))

# ── rhythm, with the service-list discriminator in both languages ──────────
check('fr tricolon', 'rhythm' in groups('Fiable, rapide et conçu pour durer.', 'fr'))
check('fr Oxford tricolon', 'rhythm' in groups('Rapide, simple, et fiable.', 'fr'))
check('fr service list is not a tricolon',
      'rhythm' not in groups(
          'Inspection, réparation et remplacement pour les maisons et les bâtiments commerciaux.', 'fr'))
check('es tricolon', 'rhythm' in groups('Fiable, rápida y pensada para durar.', 'es'))
check('es Oxford tricolon', 'rhythm' in groups('Rápida, simple, y fiable.', 'es'))
check('es service list is not a tricolon',
      'rhythm' not in groups(
          'Inspección, reparación y reemplazo para casas y edificios comerciales.', 'es'))

# ── proof: local number formats, adjective after the noun ──────────────────
for hit in ('Aimé par 10 000 clients satisfaits.', 'Plus de 500 équipes.',
            '2 000 utilisateurs vérifiés'):
    check('fr proof caught', 'proof' in groups(hit, 'fr'), hit)
for hit in ('Querido por 10.000 clientes satisfechos.', 'Más de 500 equipos.',
            '2.000 usuarios verificados'):
    check('es proof caught', 'proof' in groups(hit, 'es'), hit)
check('fr proof does not reach across a full stop',
      'proof' not in groups('Paru en 2000. Les lecteurs décident vite.', 'fr'))
check('es proof does not reach across a full stop',
      'proof' not in groups('Publicado en 2000. Los lectores deciden rápido.', 'es'))
check('fr proof noun does not match inside a longer word',
      'proof' not in groups('Nous avons généré 12 sitemaps ce trimestre.', 'fr'))

# ── clean human copy scores full marks in both languages ───────────────────
FR_CLEAN = ('Six clous par bardeau, chaque bardeau. Vous recevez un devis écrit '
            'et un prix fixe avant que quiconque monte sur une échelle. '
            'Nous ne posons pas de surcouche. Si le toit doit être refait, on le dépose.')
ES_CLEAN = ('Seis clavos por teja, cada teja. Recibes un presupuesto escrito '
            'y un precio fijo antes de que nadie suba una escalera. '
            'No hacemos sobrecubiertas. Si el techo hay que rehacerlo, se retira.')
check('fr clean copy stays clean', not groups(FR_CLEAN, 'fr'), groups(FR_CLEAN, 'fr'))
check('fr clean copy scores full marks', score(FR_CLEAN, 'fr') == MAX_SCORE)
check('es clean copy stays clean', not groups(ES_CLEAN, 'es'), groups(ES_CLEAN, 'es'))
check('es clean copy scores full marks', score(ES_CLEAN, 'es') == MAX_SCORE)

# ── slop scores low in both languages ───────────────────────────────────────
FR_SLOP = ("Notre plateforme innovante et robuste vous permet de tirer parti de "
           "vos données. Ce n'est pas seulement un outil, c'est un voyage. "
           "Fiable, rapide et conçu pour durer, déjà choisi par 10 000 clients satisfaits.")
ES_SLOP = ("Nuestra plataforma innovadora y robusta te permite aprovechar al máximo "
           "tus datos. No es solo una herramienta, es un viaje. "
           "Fiable, rápida y pensada para durar, ya elegida por 10.000 clientes satisfechos.")
check('fr slop loses exactly four points', score(FR_SLOP, 'fr') == 2, score(FR_SLOP, 'fr'))
check('es slop loses exactly four points', score(ES_SLOP, 'es') == 2, score(ES_SLOP, 'es'))

for language, sample in [('fr', FR_SLOP), ('es', ES_SLOP)]:
    check(f'{language} expected four groups',
          groups(sample, language) == {'vocab', 'phrases', 'rhythm', 'proof'}, groups(sample, language))

# ── rule six in both languages, with definite-identity negatives ───────────
check('fr relabel-pairing', 'relabel-pairing' in pairing(
    "Les développeurs appellent ça un linter. Les autres l'appellent un garde-fou.", 'fr'))
check('es relabel-pairing', 'relabel-pairing' in pairing(
    'Los desarrolladores lo llaman un linter. Los demás lo llaman un filtro.', 'es'))
check('fr ordinal-drumbeat', 'ordinal-drumbeat' in pairing(
    "Quatre groupes retirent l'accent. Le cinquième demande si la phrase vend.", 'fr'))
check('es ordinal-drumbeat', 'ordinal-drumbeat' in pairing(
    'Cuatro grupos quitan el acento. El quinto pregunta si la frase vende.', 'es'))
check('fr noun-chiasmus', any('noun-chiasmus' in label for label in pairing(
    "Une page qui sent la machine est une page qu'on cesse de lire.", 'fr')))
check('es noun-chiasmus', any('noun-chiasmus' in label for label in pairing(
    'Una página que huele a máquina es una página que dejas de leer.', 'es')))
check('fr definite identity is not a chiasmus', not pairing(
    'La branche par défaut du dépôt est la branche que le flux récupère.', 'fr'))
check('es definite identity is not a chiasmus', not pairing(
    'La rama por defecto del repo es la rama que el flujo recupera.', 'es'))
check('fr imperative call is not a relabel', not pairing(
    'Appelez le bureau avant neuf heures. Rappelez si personne ne répond.', 'fr'))
check('es imperative call is not a relabel', not pairing(
    'Llama a la oficina antes de las nueve. Vuelve a llamar si nadie contesta.', 'es'))

# ── detection and the CLI ───────────────────────────────────────────────────
check('detect fr', detect_language(FR_CLEAN) == 'fr', detect_language(FR_CLEAN))
check('detect es', detect_language(ES_CLEAN) == 'es', detect_language(ES_CLEAN))
check('detect en', detect_language(
    'You get a written scope and a fixed number before anyone climbs a ladder.') == 'en')
check('detect falls back to en on no signal', detect_language('Acme 2000.') == 'en')


def cli(*args, stdin=None):
    return subprocess.run([sys.executable, f'{here}/deslop.py', *args], input=stdin,
                          capture_output=True, text=True, encoding='utf-8')


result = cli('--lang', 'fr', '--text', FR_CLEAN)
check('cli fr clean exits 0', result.returncode == 0 and '6/6  AUCUN SIGNAL BLOQUANT' in result.stdout,
      result.stdout)
result = cli('--lang', 'es', '--text', ES_SLOP)
check('cli es slop exits 1', result.returncode == 1 and '2/6  REVISAR' in result.stdout,
      result.stdout)
result = cli('--lang', 'auto', '--text', FR_SLOP)
check('cli auto detects fr slop', result.returncode == 1, result.stdout)
result = cli('--lang', 'de', '--text', 'Hallo.')
check('cli rejects an unknown language', result.returncode == 2
      and 'Traceback' not in result.stderr, result.stderr[:120])

# The full byte comparisons live in test_multilingual.py.
result = cli('--text', 'Six nails per shingle, every shingle.')
check('default language is still English clean',
      result.returncode == 0 and 'score 6/6  CLEAN' in result.stdout, result.stdout)
result = cli('--text', 'Our seamless platform leverages robust tooling.')
check('default language still flags English vocab', result.returncode == 1, result.stdout)
# The same text under --lang fr must fire on the French construction.
check('fr slop under fr fires where en would not see the constructions',
      'phrases' in groups(FR_SLOP, 'fr') and 'phrases' not in groups(FR_SLOP, 'en'))

if fails:
    print(f'{len(fails)} FAILED\n')
    for f in fails:
        print(f'  · {f}')
    sys.exit(1)
print('all language tests passed')
