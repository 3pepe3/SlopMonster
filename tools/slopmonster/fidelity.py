"""Language-specific signals for the raw passage comparison."""
import re

CALENDAR = {
    'fr': 'lundi mardi mercredi jeudi vendredi samedi dimanche janvier février mars avril mai juin juillet août septembre octobre novembre décembre aujourd’hui demain hier',
    'es': 'lunes martes miércoles jueves viernes sábado domingo enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre hoy mañana ayer',
}
QUALIFIERS = {
    'fr': r"\b(?:peut|peux|peuvent|pouvez|pouvons|pourrai[ts]?|pourraient|devrait|doit|doivent|devra|faut|jamais|pas|aucun[es]*|sans|seulement|sauf|si|au moins|au plus|avant|après|environ|sous réserve|au plus tard|garanti[est]*)\b|\bjusqu['’]à\b",
    'es': r"\b(?:puedo|puede[ns]?|podemos|podría[ns]?|podríamos|debe[ns]?|deberá[ns]?|debería[ns]?|nunca|jamás|no|sin|solo|sólo|salvo|si|hasta|al menos|como mínimo|como máximo|antes|después|aproximadamente|a más tardar|garantiz\w+)\b",
}
COMMITMENTS = {
    'en': r'\b(?:promise[sd]?|guarantee[sd]?|commit(?:s|ted)? to|today|tomorrow|yesterday|before|after|within|approximately)\b',
    'fr': r"\b(?:promet\w*|engage\w*|livrer(?:ai|ons|a|ont)|enverr(?:ai|ons|a|ont)|confirmer(?:ai|ons|a|ont)|prévu[es]*|dans un délai de)\b",
    'es': r'\b(?:promet\w*|compromet\w*|entregar(?:é|emos|á|án)|enviar(?:é|emos|á|án)|confirmar(?:é|emos|á|án)|previst[oa]s?|en un plazo de)\b',
}
REGISTER = {
    'fr': r"\b(?:tu|toi|te|ton|ta|tes|vous|votre|vos)\b",
    'es': r"\b(?:tú|tu|tus|te|ti|vos|vosotros|vosotras|usted|ustedes|vuestro|vuestra|su|sus)\b",
}
SHIFTS = {
    'fr': (
        ('ownership', r"\b(?:aidé|assisté|participé|contribué|appuyé|soutenu)\b", r"\b(?:dirigé|piloté|mené|supervisé|responsable)\b"),
        ('delivery stage', r"\b(?:prototype|pilote|maquette|démo)\b", r"\b(?:production|lancement|déployé|en service)\b"),
        ('attribution', r"\b(?:nous|notre équipe|mon équipe)\b", r"\b(?:je|moi)\b|\bj['’]"),
    ),
    'es': (
        ('ownership', r"\b(?:ayudé|ayudó|apoyé|apoyó|participé|participó|colaboré|colaboró|contribuí|contribuyó)\b", r"\b(?:lideré|dirigí|encabecé|supervisé|responsable)\b"),
        ('delivery stage', r"\b(?:prototipo|piloto|maqueta|demo)\b", r"\b(?:producción|lanzamiento|desplegué|en servicio)\b"),
        ('attribution', r"\b(?:nosotros|nosotras|nuestro equipo|mi equipo|desarrollamos|creamos|entregamos)\b",
         r"\b(?:yo|desarrollé|creé|entregué|lideré|dirigí)\b"),
    ),
}
UNITS = r'[$£€¥₹]|\b(?:EUR|USD|CAD|MXN|GBP|euros?|dollars?|pesos?|dólares|dólar|heures?|jours?|semaines?|mois|horas?|días?|semanas?|mes(?:es)?|weeks?|months?|minutes?|minutos?|h)\b'


def extra_anchors(lang):
    result = {'currency and units': UNITS, 'commitments': COMMITMENTS[lang]}
    if lang == 'en':
        # Unambiguous weekday names still protect short pasted replies without a flag.
        result['international weekdays'] = r'\b(?:lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche|lunes|martes|miércoles|jueves|viernes|sábado|domingo)\b'
    if lang != 'en':
        result.update({
            'calendar terms': r"\b(?:" + '|'.join(CALENDAR[lang].split()).replace('’', "['’]") + r")\b",
            'qualifications': QUALIFIERS[lang],
            'form of address': REGISTER[lang],
            'quoted passages': r'«[^»\n]+»',
        })
    return result


def signals(text, lang):
    for category, pattern in extra_anchors(lang).items():
        yield category, [m[0] if category == 'quoted passages' else m[0].lower()
                         for m in re.finditer(pattern, text, re.I)]


# Internal identifiers are stable. Keep source excerpts verbatim in every locale.
LABELS = {
    'times': ('heures', 'horas'),
    'intervals': ('délais et durées', 'plazos y duraciones'),
    'from now': ('dans', 'dentro de'),
    'lasting': ('durée', 'duración'),
    'within': ('sous', 'en un plazo de'),
    'quantities': ('quantités', 'cantidades'),
    'terms': ('clauses', 'condiciones'),
    'responsibility': ('responsabilité', 'responsabilidad'),
    'numbers and units': ('nombres et unités', 'números y unidades'),
    'calendar terms': ('dates', 'fechas'),
    'link targets': ('liens', 'enlaces'),
    'placeholders': ('champs à remplir', 'marcadores'),
    'quoted words': ('citations', 'citas'),
    'quoted passages': ('passages cités', 'pasajes citados'),
    'qualifications': ('conditions et négations', 'condiciones y negaciones'),
    'currency and units': ('devises et unités', 'monedas y unidades'),
    'commitments': ('engagements', 'compromisos'),
    'form of address': ('registre', 'tratamiento'),
    'ownership': ('responsabilité', 'responsabilidad'),
    'delivery stage': ('stade du projet', 'fase del proyecto'),
    'attribution': ('attribution', 'atribución'),
}


def label_for(category, lang):
    return category if lang == 'en' else LABELS[category][lang == 'es']
