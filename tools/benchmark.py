#!/usr/bin/env python3
"""Evaluate aligned JSONL cases. Keep synthetic and independent results separate."""
import argparse
from collections import Counter, defaultdict
from datetime import date
import json
from pathlib import Path
import sys

from deslop import audit
from slopmonster.copy_input import normalise
from slopmonster.editorial import differences
from slopmonster.feedback import CONTEXTS, GROUPS
from slopmonster.languages import LOCALES, base, nfc

LANGS = ('en', 'fr', 'es')
# Aligned templates use literal expected labels, never the rule catalogue.
TEMPLATES = [
    ('technical', '', 'Set the timer for {n} minutes, {a}.', 'Réglez la minuterie sur {n} minutes, {a}.', 'Pon el temporizador en {n} minutos, {a}.'),
    ('blog', '', '{a} saw {n} lights dance on the lake.', '{a} a vu {n} lumières danser sur le lac.', '{a} vio bailar {n} luces en el lago.'),
    ('email', '', '{a}, send {n} copies to {b}.', '{a}, envoie {n} copies à {b}.', '{a}, envía {n} copias a {b}.'),
    ('cv', '', 'I tested {n} sensors with {a}.', 'Avec {a}, j’ai testé {n} capteurs.', 'Probé {n} sensores con {a}.'),
    ('general', '', '{a} pays {b} €{n}.', '{a} verse {n} € à {b}.', '{a} paga {n} € a {b}.'),
    ('marketing', '', '{a}, the price of €{n} includes delivery.', '{a}, le prix de {n} € inclut la livraison.', '{a}, el precio de {n} € incluye el envío.'),
    ('email', '', '{a} must reply within {n} days.', '{a} doit répondre sous {n} jours.', '{a} debe responder en {n} días.'),
    ('general', '', '{a}, the trip takes {word} days.', '{a}, le voyage dure {word} jours.', '{a}, el viaje dura {word} días.'),
    ('technical', '', '{a} set the motor to {n} kW.', '{a} a réglé le moteur sur {n} kW.', '{a} ajustó el motor a {n} kW.'),
    ('blog', '', '{a} waited {n} minutes for the train.', '{a} a attendu le train pendant {n} minutes.', '{a} esperó el tren durante {n} minutos.'),
    ('marketing', 'vocab', '{a} bought {n} game-changing devices.', '{a} a acheté {n} appareils révolutionnaires.', '{a} compró {n} aparatos revolucionarios.'),
    ('technical', 'proof', '{a} served {n} users.', '{a} a aidé {n} utilisateurs.', '{a} atendió a {n} usuarios.'),
    ('marketing', 'phrases', '{a}, click here for {n} files.', '{a}, cliquez ici pour obtenir {n} fichiers.', '{a}, haz clic aquí para ver {n} archivos.'),
    ('email', 'punctuation', '{a} sent the forms — all {n} — yesterday.', '{a} a envoyé les formulaires — les {n} — hier.', '{a} envió los formularios —los {n}— ayer.'),
    ('blog', 'rhythm', '{a} tested {n} tools. Fast, simple and built to last.', '{a} a testé {n} outils. Rapide, simple et conçu pour durer.', '{a} probó {n} herramientas. Rápido, simple y hecho para durar.'),
    ('general', 'pairing', '{a} read {n} pages. Four groups check the form. The fifth is optional.', '{a} a lu {n} pages. Quatre groupes vérifient le formulaire. Le cinquième est facultatif.', '{a} leyó {n} páginas. Cuatro grupos revisan el formulario. El quinto es opcional.'),
    ('cv', 'proof', 'With {a}, I supported {n} customers.', 'Avec {a}, j’ai aidé {n} clients.', 'Con {a} atendí a {n} clientes.'),
    ('marketing', 'vocab', '{a} rated {n} seamless platforms.', '{a} a évalué {n} plateformes innovantes.', '{a} evaluó {n} plataformas innovadoras.'),
    ('general', 'phrases', 'The result? {a} saved {n} days.', 'Le résultat ? {a} a gagné {n} jours.', '¿El resultado? {a} ahorró {n} días.'),
    ('email', 'phrases', '{a}, ready to get started? We have {n} files.', '{a}, prêt à commencer ? Nous avons {n} fichiers.', '{a}, ¿listo para empezar? Tenemos {n} archivos.'),
]
WORDS = ('two four six eight ten twelve', 'deux quatre six huit dix douze', 'dos cuatro seis ocho diez doce')


def synthetic():
    names = 'Ana Leo Ada Tom Eva Pablo Inés Nora Hugo Max'.split()
    for index, (context, group, *drafts) in enumerate(TEMPLATES):
        for i, name in enumerate(names):
            other = names[(i + 1) % len(names)]
            for j in range(5):
                for lang, template, numbers in zip(LANGS, drafts, WORDS):
                    params = dict(a=name, b=other, n=(j+1)*12, word=numbers.split()[j])
                    text = template.format(**params)
                    if index == 4:
                        edited = template.format(**dict(params, a=other, b=name))
                    elif index == 5:
                        edited = text.replace('includes', 'excludes').replace('inclut', 'exclut').replace('incluye', 'excluye')
                    elif index == 7:
                        edited = template.format(**dict(params, word=numbers.split()[j+1]))
                    elif index % 2:
                        edited = template.format(**dict(params, n=params['n']+1))
                    else:
                        edited = text.replace('.', '!')
                    yield dict(pair=f'{index}-{i}-{j}', lang=lang, text=text, edited=edited,
                               context=context, groups=[group] if group else [],
                               changed=bool(index % 2 or index == 4))


def checked_cases(path):
    for line in path.read_text(encoding='utf-8').splitlines():
        row = json.loads(line)
        if not isinstance(row, dict):
            raise ValueError('each case must be an object')
        for field in ('author', 'reviewer', 'region', 'permission', 'reviewed_on'):
            if not isinstance(row.get(field), str) or not row[field].strip():
                raise ValueError(f'missing review metadata: {field}')
        if row['author'].strip().casefold() == row['reviewer'].strip().casefold():
            raise ValueError('author and reviewer must differ')
        if date.fromisoformat(row['reviewed_on']) > date.today():
            raise ValueError('future review date')
        yield row


def evaluate(rows):
    counts, parity, seen = defaultdict(Counter), defaultdict(dict), set()
    for row in rows:
        locale, context, pair = row['lang'], row['context'], row['pair']
        if (locale not in LOCALES[:-1] or context not in CONTEXTS or not isinstance(row['groups'], list)
                or set(row['groups']) - set(GROUPS[:6]) or not isinstance(row['changed'], bool)
                or not all(isinstance(s, str) and s.strip() for s in [pair, row['text'], row['edited']])):
            raise ValueError('invalid case')
        lang = base(locale)
        text, edit = nfc(row['text']), nfc(row['edited'])
        key = (locale, normalise(text), normalise(edit))
        if key in seen or lang in parity[pair]:
            raise ValueError(f'duplicate case in {pair}')
        seen.add(key)
        expected = set(row['groups'])
        hits = audit(normalise(text), lang=locale, context=context)
        actual = {g for g in GROUPS[:6] if hits[g]}
        detected = bool(differences(text, edit, lang))
        parity[pair][lang] = (actual, detected)
        c = counts[locale]
        c['cases'] += 1
        c['clean'] += not expected
        c['false_positives'] += bool(not expected and actual)
        c['flagged'] += bool(expected)
        c['misses'] += bool(expected - actual)
        c['extra_groups'] += len(actual - expected)
        c['changed'] += row['changed']
        c['missed_changes'] += row['changed'] and not detected
        c['false_change_alerts'] += not row['changed'] and detected
    if not seen or any(set(p) != set(LANGS) for p in parity.values()):
        raise ValueError('each pair needs all three languages')
    for c in counts.values():
        for key, n in [('false_positives', c['clean']), ('misses', c['flagged']),
                       ('missed_changes', c['changed']), ('false_change_alerts', c['cases'] - c['changed'])]:
            c[key + '_rate'] = round(c[key]/n, 5) if n else None
    return dict(cases=len(seen), aligned=len(parity), by_locale=dict(counts),
                parity_disagreements=sum(any(v != p['en'] for v in p.values()) for p in parity.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reviewed', type=Path, help='evaluate a separate JSONL set with review metadata')
    args = parser.parse_args()
    try:
        results = evaluate(checked_cases(args.reviewed) if args.reviewed else synthetic())
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.exit(2, f'benchmark: {error}\n')
    results['source'] = 'reviewer-supplied metadata' if args.reviewed else 'generated regression cases'
    print(json.dumps(results, indent=2, sort_keys=True))
    return int(any(c[k] for c in results['by_locale'].values() for k in
                   ('false_positives', 'misses', 'extra_groups', 'missed_changes', 'false_change_alerts')))


if __name__ == '__main__':
    sys.exit(main())
