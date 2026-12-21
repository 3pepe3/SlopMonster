"""Each reason is paired with an action. Only literal edits or quoted alternatives are proposed."""
import re
from .editorial import WORD
from .languages import COMMON_WORDS

# A finding is a prompt for the editor. The original source remains authoritative.
NOTES = {
    'contradiction': ('These terms conflict. Check the original agreement.',
                      'Ces clauses se contredisent. Vérifiez le contrat.',
                      'Estas condiciones se contradicen. Comprueba el acuerdo.'),
    'vocab': ('This wording can hide the action. Name what happens or remove the modifier.',
              'Ce terme peut masquer l’action. Nommez le geste ou retirez le qualificatif.',
              'Esta expresión puede ocultar la acción. Nómbrala o quita el adjetivo.'),
    'phrases': ('The opening delays the point. Try starting with the request or result.',
                'La formule retarde le propos. Commencez par la demande ou le résultat.',
                'La fórmula retrasa el mensaje. Empieza por la petición o el resultado.'),
    'proof': ('The figure needs a source. Verify the count, period and population.',
              'Vérifiez le chiffre, la période et le groupe dans la source.',
              'Comprueba la cifra, el periodo y el grupo en la fuente.'),
    'punctuation': ('The punctuation interrupts the sentence. Try two shorter sentences.',
                    'La ponctuation coupe la phrase. Essayez deux phrases.',
                    'La puntuación corta la frase. Prueba con dos oraciones.'),
    'rhythm': ('The list sounds rehearsed. Keep every real requirement and group by purpose.',
               'La liste semble récitée. Regroupez les exigences par fonction sans en perdre.',
               'La lista suena ensayada. Agrupa los requisitos por función sin perder ninguno.'),
    'pairing': ('The clauses mirror each other. Explain their connection directly.',
                'Ces propositions se répètent. Précisez le lien entre elles.',
                'Las frases se reflejan. Explica la relación entre ellas.'),
    'echo': ('The sentences echo. Keep the second if it adds information.',
             'Les phrases se ressemblent. Gardez la seconde si elle apporte un détail.',
             'Las frases se parecen. Conserva la segunda si aporta algo.'),
    'opening': ('Repeated paragraph opening. Lead with the new detail.', 'Début répété. Ouvrez sur le détail nouveau.', 'Inicio repetido. Abre con el dato nuevo.'),
    'cadence': ('Similar sentence lengths. Vary the pace at a change of idea.', 'Longueurs proches. Variez le rythme entre idées.', 'Longitudes similares. Cambia el ritmo entre ideas.'),
    'symmetry': ('Uniform paragraphs. Give harder points more room.', 'Paragraphes uniformes. Développez les points difficiles.', 'Párrafos uniformes. Amplía los puntos difíciles.'),
    'argument': ('Possible repeated point. Merge it or give new evidence.', 'Idée répétée. Fusionnez ou ajoutez une preuve.', 'Posible repetición. Combina las ideas o añade pruebas.'),
    'conclusion': ('The ending may repeat an earlier point. Close with a consequence.', 'La fin se répète. Terminez par une conséquence.', 'El cierre se repite. Termina con una consecuencia.'),
    'authority': ('Unnamed authority. Cite the study or remove the attribution.', 'Source vague. Citez l’étude ou retirez la référence.', 'Fuente imprecisa. Cita el estudio o elimina la atribución.'),
    'anecdote': ('Generic recollection. Ask the author for the specific event.', 'Souvenir vague. Demandez à l’auteur quel événement.', 'Recuerdo vago. Pregunta al autor qué pasó.'),
    'obvious': ('The reader may already know this. Try cutting the preamble.', 'Préambule superflu. Essayez de le couper.', 'Preámbulo superfluo. Prueba a quitarlo.'),
    'formatting': ('Too much emphasis can hide priorities. Reserve it for key points.', 'Trop de gras. Réservez-le aux points clés.', 'Demasiado énfasis. Resérvalo para lo esencial.'),
    'advice': ('Check literal usage in context.', 'Vérifiez le sens en contexte.', 'Comprueba el sentido en contexto.'),
}
SUBSTITUTIONS = {
    'en': {'leverage': 'use', 'leverages': 'uses', 'leveraged': 'used', 'leveraging': 'using',
           'streamline': 'simplify', 'seamless': '', 'very unique': 'unique', 'may potentially': 'may'},
    'fr': {'optimiser': 'améliorer', 'innovante': '', 'innovant': '', 'révolutionnaire': ''},
    'es': {'optimizar': 'mejorar', 'innovadora': '', 'innovador': '', 'revolucionario': '', 'revolucionaria': ''},
}


def guidance(group, quote, tip, lang, line, evidence):
    message = tip or NOTES[group][('en', 'fr', 'es').index(lang)]
    details = dict(message=message, confidence='review')
    if group not in ('vocab', 'phrases'):
        return details
    replacement = SUBSTITUTIONS[lang].get(quote.casefold())
    if replacement is not None and quote in line and line.count(quote) == 1:
        if quote[:1].isupper():
            replacement = replacement.capitalize()
        target = quote
        if not replacement:
            if quote + ' ' in line:
                target += ' '
            elif ' ' + quote in line:
                target = ' ' + quote
        candidate = line.replace(target, replacement, 1)
        if candidate.strip():
            details.update(suggestion=candidate, evidence=quote, confidence='literal edit')
    if evidence:
        words = set(WORD.findall(line.casefold())) - COMMON_WORDS[lang] - {quote.casefold()}
        matches = [(len(words & terms), number, sentence) for number, sentence, terms in evidence]
        overlap, number, alternative = max(matches)
        if overlap >= 2 and alternative.strip() != line.strip() and quote.casefold() not in alternative.casefold():
            details.update(source_excerpt=alternative, source_line=number, confidence='related passage')
    return details
