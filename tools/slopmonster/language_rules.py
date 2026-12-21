"""French and Spanish catalogues for the scorer.

The English catalogue lives in ``deslop.py`` and is unchanged. This module
holds the two added languages in the same shape: vocabulary matched by root,
exact phrases with an ordinary literal sense, constructions, a proof-claim
pattern and rule-of-three shapes. The words are the tells a model reaches
for in French and Spanish marketing copy, not translations of the English
list: ``tirer parti de`` and ``llevar al siguiente nivel`` have no English
counterpart in the catalogue, and ``delve`` has no French one here.

Root entries are stems, matched at a word boundary and allowed to carry
their inflections: ``révolutionn`` catches révolutionne, révolutionner and
révolutionnaire. A stem that would also catch an innocent word is not used;
those words go on the exact list instead, the same split the English
catalogue makes between ``VOCAB`` and ``VOCAB_EXACT``.
"""
import re

# ── French ───────────────────────────────────────────────────────────────────

VOCAB_FR = [
    'révolutionn', 'innovant', 'incontournable', 'technologie de pointe', 'solution de pointe', 'à la pointe',
    'nouvelle génération', 'clé en main', 'tout-en-un', 'solution sur mesure',
    'optimis', 'maximis', 'propuls', 'sublim', 'magnifi', 'débloqu',
    'synergie', 'écosystème', 'holistique', 'paradigme', 'disrupt',
    'scalable', 'game changer', 'game-changer', 'de classe mondiale',
    'sans effort', 'en toute simplicité', 'expérience unique',
    # second tier: fine once in a long page, damning in every section
    'crucial', 'robuste', 'expérience fluide', 'authentique', 'véritable',
]

VOCAB_EXACT_FR = [
    'tirer parti de', 'tirez parti de', 'exploiter le potentiel',
    'libérer le potentiel', 'plongez dans', 'plonger dans', "au cœur de",
    "dans un monde où", "à l'ère de", "à l'ère du", 'découvrez comment',
    "n'attendez plus", 'sans plus attendre', 'en un clin d’œil',
    "en un clin d'œil", 'la solution idéale', 'conçu pour vous',
    'pensé pour vous', 'voyage exceptionnel', 'embrasser le changement',
    'marquer la différence', 'passer au niveau supérieur',
    'passez au niveau supérieur',
]

PHRASES_FR = [
    (r"\bnon seulement\b[^.!?]{0,80}\bmais\b",
     "la construction « non seulement X, mais Y »"),
    (r"\bpas (?:seulement|uniquement)\b[^.!?]{0,80}\bmais\b",
     "la construction « pas seulement X, mais Y »"),
    (r"\bpas (?:seulement|uniquement)\b[^!?]{0,80}?[,.]\s*(?:c'est|il|elle|ils|elles|nous|vous)\b",
     "la construction « pas seulement X, c'est Y »"),
    (r"\bque vous soyez\b[^.!?]{0,40}\bou\b",
     "l'ouverture « que vous soyez X ou Y »"),
    (r"\bque ce soit\b[^.!?]{0,40}\bou\b", "« que ce soit X ou Y »"),
    (r"\bc'est là qu(?:e|')\b[^.!?]{0,30}\b(?:intervient|entre en jeu)\b",
     "« c'est là que X intervient »"),
    (r"\bdites adieu à\b", "« dites adieu à »"),
    (r"\bimaginez (?:un|une|le|la)\b", "l'ouverture « imaginez un… »"),
    (r"\ben conclusion\b|\bpour conclure\b|\ben résumé\b",
     "formulation de résumé scolaire"),
    (r"\bquand il s'agit de\b", "remplissage « quand il s'agit de »"),
    (r"\ben fin de compte\b|\bau bout du compte\b", "« en fin de compte »"),
    (r"\bla clé,? c'est\b|\bla vérité,? c'est\b", "introduction superflue"),
    (r"\bvous aide à\b", "bénéfice atténué (« vous aide à… »)"),
    (r"\bil est important de (?:noter|souligner)\b|\bil convient de souligner\b",
     "« il est important de noter que »"),
    (r"\bdans le paysage actuel\b|\bdans le monde d'aujourd'hui\b",
     "« dans le paysage actuel »"),
    (r"\bprêt à commencer\b|\bcommençons\b", "appel à l'action passe-partout"),
    (r"\ble (?:résultat|secret)\s*\?\s+(?=\S)", "question qui répond à elle-même"),
    (r"\btrès unique\b", "intensificateur de remplissage"),
]

# Numbers in French use a space for thousands and a comma for decimals, and
# the flattering adjective follows the noun: "10 000 clients satisfaits".
PROOF_FR = re.compile(
    r"(\d+(?:[ \u202f\xa0]\d{3})*(?:[.,]\d+)?)\s*\+?\s*"
    r"(?:(?:heureux|heureuses|satisfaits|satisfaites|vérifiés|vérifiées|fidèles|actifs|actives)\s+)?"
    r"(?:\w+\s+){0,1}"
    r"(clients?|utilisateurs?|utilisatrices?|entreprises?|équipes?|membres?"
    r"|étudiants?|étudiantes?|lecteurs?|lectrices?|sites?|projets?|abonnés?"
    r"|abonnées?|patients?|patientes?|commerçants?|professionnels?|professionnelles?)"
    r"(?!\w)",
    re.I)

TRICOLON_FR = (
    r'\b(\w{4,}),\s+(\w{4,}),\s+et\s+(\w{4,})\b',
    r'\b(\w{4,}),\s+(\w{4,})\s+et\s+((?:\w+\s+){1,2}\w+)\s*[.!?,;:]',
)

# ── Spanish ──────────────────────────────────────────────────────────────────

VOCAB_ES = [
    'revolucion', 'innovador', 'imprescindible', 'de vanguardia',
    'última generación', 'llave en mano', 'todo en uno', 'solución a medida', 'servicio a medida',
    'optimiz', 'optimic', 'maximiz', 'potenciar', 'potencia tu', 'potencia su', 'desbloque', 'sinergia', 'ecosistema',
    'holístic', 'paradigma', 'disruptiv', 'escalable', 'game changer',
    'game-changer', 'de clase mundial', 'sin esfuerzo', 'experiencia única',
    'lleva al siguiente nivel', 'sin fricciones',
    # second tier: fine once in a long page, damning in every section
    'crucial', 'robust', 'experiencia fluida', 'auténtico', 'verdaderamente',
]

VOCAB_EXACT_ES = [
    'aprovechar al máximo', 'aprovecha al máximo', 'liberar el potencial',
    'sumérgete en', 'sumergirse en', 'en el corazón de',
    'en un mundo donde', 'en la era de', 'descubre cómo',
    'no esperes más', 'en un abrir y cerrar de ojos', 'la solución ideal',
    'diseñado para ti', 'pensado para ti', 'viaje excepcional', 'abrazar el cambio',
    'marcar la diferencia', 'llevar al siguiente nivel',
]

PHRASES_ES = [
    (r"\bno (?:es )?solo\b[^.!?]{0,80}\bsino\b",
     "la construcción « no solo X, sino Y »"),
    (r"\bno (?:es )?solo\b[^!?]{0,80}?[,.]\s*(?:es|esto|eso|ellos|ellas|nosotros|tú)\b",
     "la construcción « no es solo X, es Y »"),
    (r"\bya seas\b[^.!?]{0,40}\bo\b", "la apertura « ya seas X o Y »"),
    (r"\btanto si\b[^.!?]{0,40}\bcomo si\b", "« tanto si X como si Y »"),
    (r"\b(?:ahí|aquí) es donde\b[^.!?]{0,30}\bentra\b",
     "« ahí es donde entra X »"),
    (r"\bdi adiós a\b|\bdile adiós a\b", "« di adiós a »"),
    (r"\bimagina (?:un|una|el|la)\b", "la apertura « imagina un… »"),
    (r"\ben conclusión\b|\ben resumen\b|\bpara concluir\b",
     "fórmula de cierre escolar"),
    (r"\bcuando se trata de\b", "relleno « cuando se trata de »"),
    (r"\bal final del día\b", "« al final del día »"),
    (r"\bla clave es\b|\bla verdad es\b", "introducción innecesaria"),
    (r"\bte ayuda a\b", "beneficio atenuado (« te ayuda a… »)"),
    (r"\bes importante (?:destacar|señalar|mencionar)\b|\bcabe destacar\b",
     "« es importante destacar que »"),
    (r"\ben el panorama actual\b|\ben el mundo actual\b",
     "« en el panorama actual »"),
    (r"\blisto para empezar\b|\bempecemos\b", "llamada a la acción genérica"),
    (r"¿el (?:resultado|secreto)\?\s", "pregunta que se responde sola"),
    (r"\bmuy único\b", "intensificador de relleno"),
]

# Spanish thousands take a dot and decimals a comma: "10.000 clientes".
# The flattering adjective follows the noun, as in French.
PROOF_ES = re.compile(
    r"(\d+(?:[., \u202f\xa0]\d{3})*(?:[.,]\d+)?)\s*\+?\s*"
    r"(?:(?:felices|satisfechos|satisfechas|verificados|verificadas|fieles|activos|activas)\s+)?"
    r"(?:\w+\s+){0,1}"
    r"(clientes?|usuarios?|usuarias?|empresas?|equipos?|miembros?"
    r"|estudiantes?|lectores?|lectoras?|sitios?|proyectos?|suscriptores?"
    r"|suscriptoras?|pacientes?|comerciantes?|profesionales?)"
    r"(?!\w)",
    re.I)

TRICOLON_ES = (
    r'\b(\w{4,}),\s+(\w{4,}),\s+(?:y|e)\s+(\w{4,})\b',
    r'\b(\w{4,}),\s+(\w{4,})\s+(?:y|e)\s+((?:\w+\s+){1,2}\w+)\s*[.!?,;:]',
)

LANGUAGES = {
    'fr': {'vocab': VOCAB_FR, 'vocab_exact': VOCAB_EXACT_FR,
           'phrases': PHRASES_FR, 'proof': PROOF_FR, 'tricolon': TRICOLON_FR},
    'es': {'vocab': VOCAB_ES, 'vocab_exact': VOCAB_EXACT_ES,
           'phrases': PHRASES_ES, 'proof': PROOF_ES, 'tricolon': TRICOLON_ES},
}


def root_pattern(word):
    """A regex matching a French or Spanish stem and its inflections.

    The catalogue stores stems (``révolutionn``), so the pattern is the stem
    at a word boundary plus any run of word characters: the inflection is
    whatever the language puts there. Multi-word entries require a complete final word or plural.
    """
    ending = r"s?(?!\w)" if ' ' in word else r"\w*"
    return rf"(?<!\w){re.escape(word)}{ending}"
