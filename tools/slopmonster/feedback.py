"""Reader-facing advice. Context can soften a style cue, never a proof claim."""
import re

CONTEXTS = ('general', 'marketing', 'email', 'cv', 'technical', 'blog')

# These substitutions illustrate a change in wording. They never edit the input.
ADVICE = {
    'fr': [
        (r"\btire[rz] parti de\b", "Si le sens reste le même, essayez « utiliser » ou « utilisez »."),
        (r"\ben toute simplicité\b", "Essayez la phrase sans « en toute simplicité »."),
        (r"\bvous permet (?:de\b|d')", "Si l’action est certaine, essayez « Vous pouvez… »."),
        (r"\bte permet (?:de\b|d')", "Si l’action est certaine, essayez « Tu peux… »."),
    ],
    'es': [
        (r"\baprovecha(?:r)? al máximo\b", "Si conserva el sentido, prueba «usa» o «usar»."),
        (r"\bsin esfuerzo\b", "Prueba a quitar «sin esfuerzo» si no hay pruebas."),
        (r'\bte permite\b', 'Si la acción es segura, prueba «Puedes…» o «Podés…» según el trato.'),
        (r'\ble permite\b', 'Si se dirige a usted, pruebe «Puede…».'),
    ],
}
REGIONAL = {
    'fr-FR': [(r'\bfin de semaine\b', 'Pour préciser les jours de repos, envisagez « week-end ».')],
    'fr-CA': [(r'\bweek[- ]end\b', 'Au Québec, « fin de semaine » peut mieux convenir.'),
              (r'\be-?mail\b', 'Envisagez « courriel » pour ce public.')],
    'es-ES': [(r'\bcomputadora\b', 'En España también se usa «ordenador».')],
    'es-419': [(r'\bordenador\b', 'Según el país, puede encajar «computadora» o «computador».'),
               (r'\bvosotros\b', 'Para un público latinoamericano, revisa «ustedes» y el verbo.')],
    'es-MX': [(r'\bordenador\b', 'En México suele usarse «computadora».'),
              (r'\bmóvil\b', 'Si se trata de un teléfono, considera «celular».')],
}

# Scope exceptions to the specific wording that can serve a literal purpose.
SOFTEN = {
    'email': {'en': r'can help you', 'fr': r'vous aide à', 'es': r'te ayuda a'},
    'technical': {'en': r'robust|unlock\w*', 'fr': r'robuste\w*|optimis\w*|débloqu\w*',
                  'es': r'robust\w*|optimi[zc]\w*|desbloque\w*'},
    'cv': {'en': r'leverage[ds]?|streamlin\w*', 'fr': r'optimis\w*', 'es': r'optimi[zc]\w*'},
    'blog': {'en': r'in conclusion|to sum up', 'fr': r'en conclusion|pour conclure|en résumé',
             'es': r'en conclusión|en resumen|para concluir'},
}
MARKETING = {
    'en': (r'\b(?:click here|learn more)\b', 'generic call to action, name the destination'),
    'fr': (r'\b(?:cliquez ici|en savoir plus)\b', 'appel vague, précisez la destination'),
    'es': (r'\b(?:haz clic aquí|haga clic aquí|más información)\b', 'llamada imprecisa, indica el destino'),
}


def softened(context, lang, match):
    pattern = SOFTEN.get(context, {}).get(lang)
    return pattern and re.fullmatch(pattern, match, re.I)


def advice(text, locale, lang):
    for pattern, suggestion in ADVICE.get(lang, []) + REGIONAL.get(locale, []):
        for match in re.finditer(pattern, text, re.I):
            yield match.start(), match[0], suggestion


TITLES = {
    'en': ('AI vocabulary', 'AI constructions', 'punctuation cadence', 'rule-of-three rhythm',
           'possible invented proof', 'aphoristic clause-pairing', 'clause echo and flat splice (advisory)',
           'editorial suggestions (advisory)'),
    'fr': ('Vocabulaire promotionnel', 'Formules toutes faites', 'Ponctuation', 'Rythme ternaire',
           'Chiffres à vérifier', 'Parallélisme', 'Échos et juxtaposition (conseil)', 'Suggestions sans pénalité'),
    'es': ('Vocabulario promocional', 'Fórmulas repetidas', 'Puntuación', 'Ritmo ternario',
           'Cifras por verificar', 'Paralelismo', 'Ecos y yuxtaposición (aviso)', 'Sugerencias sin penalización'),
}
GROUPS = ('vocab', 'phrases', 'punctuation', 'rhythm', 'proof', 'pairing', 'echo', 'advice')
TIPS = {
    'fr': {
        'vocab': 'Remplacez le terme vague par un fait vérifiable ou retirez-le.',
        'phrases': 'Commencez par le fait ou la demande. Gardez les réserves utiles.',
        'punctuation': 'Séparez les idées par un point si le sens reste intact.',
        'rhythm': 'Gardez les éléments utiles. Retirez les répétitions.',
        'proof': 'Vérifiez le chiffre et sa source avant publication.',
        'pairing': 'Exprimez la différence concrète en une phrase si possible.',
        'echo': 'Vérifiez si la deuxième phrase ajoute un fait.',
    },
    'es': {
        'vocab': 'Sustituye el término vago por un dato comprobable o elimínalo.',
        'phrases': 'Empieza por el hecho o la petición. Conserva los matices.',
        'punctuation': 'Separa las ideas con un punto si se mantiene el sentido.',
        'rhythm': 'Conserva los elementos útiles y elimina las repeticiones.',
        'proof': 'Comprueba la cifra y su fuente antes de publicar.',
        'pairing': 'Explica la diferencia concreta en una frase si es posible.',
        'echo': 'Revisa si la segunda frase aporta información.',
    },
}
LABELS = {
    'rule-of-three list': ('énumération ternaire', 'enumeración ternaria'),
    'possible invented proof': ('chiffre à vérifier', 'cifra por verificar'),
    'two or more em-dashes in one sentence': ('plusieurs tirets longs', 'varias rayas en una frase'),
    'semicolon-heavy for web copy': ('nombreux points-virgules', 'exceso de puntos y coma'),
    'relabel-pairing': ('double désignation', 'doble denominación'),
    'ordinal-drumbeat': ('enchaînement ordinal', 'secuencia ordinal'),
    'noun-chiasmus on': ('chiasme sur', 'quiasmo con'),
    'echo-pairing on': ('répétition de', 'repetición de'),
    'flat-splice': ('juxtaposition', 'yuxtaposición'),
    ' (advisory)': (' (conseil)', ' (aviso)'),
    'hyphenated compounds stacked in one sentence': ('mots composés dans la même phrase', 'palabras con guion en una frase'),
}


def translate(label, lang):
    if lang != 'en':
        for term, translations in LABELS.items():
            label = label.replace(term, translations[lang == 'es'])
    return label
