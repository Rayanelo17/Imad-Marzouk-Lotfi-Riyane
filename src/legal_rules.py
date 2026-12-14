"""
Règles juridiques déterministes (sans LLM) tirées du Code du travail et de la loi 09-08.

Chaque règle lit une clause, en extrait une quantité (durée, nombre d'heures, âge...)
et la compare à la limite fixée par l'article. Elle renvoie un verdict motivé, ou None
quand la clause ne contient pas l'information nécessaire : dans ce cas, on ne conclut pas.

Articles utilisés (textes présents dans data/lexiaudit_master_legal_corpus.json) :
  - art. 14  : période d'essai (CDI) : cadres 3 mois, employés 1 mois et demi, ouvriers 15 jours,
               renouvelable une seule fois ;
  - art. 143 : âge minimum d'admission à l'emploi : 15 ans révolus ;
  - art. 184 : durée normale du travail (activités non agricoles) : 44 h par semaine, 10 h par jour ;
  - art. 205 : repos hebdomadaire d'au moins 24 heures ;
  - art. 231 : congé annuel payé : 1,5 jour par mois de service (18 jours par an) ;
  - loi 09-08, art. 4, 7 à 9, 23 : consentement, droits d'accès, de rectification et d'opposition, sécurité.
"""

import re
from typing import Any, Dict, List, Optional

Verdict = Dict[str, Any]

_NOMBRES = {
    "un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7,
    "huit": 8, "neuf": 9, "dix": 10, "onze": 11, "douze": 12, "treize": 13, "quatorze": 14,
    "quinze": 15, "seize": 16, "dix-sept": 17, "dix-huit": 18, "dix-neuf": 19,
    "vingt": 20, "vingt-quatre": 24, "trente": 30,
    # Arabe
    "شهر": 1, "شهرين": 2, "ثلاثة": 3, "أربعة": 4, "خمسة": 5, "ستة": 6,
    "سبعة": 7, "ثمانية": 8, "تسعة": 9, "عشرة": 10,
}
_NB = r"(\d+(?:[.,]\d+)?|vingt-quatre|" + "|".join(sorted((k for k in _NOMBRES if k != "vingt-quatre"), key=len, reverse=True)) + r")"


def _nombre(token: str) -> float:
    token = token.lower()
    if token in _NOMBRES:
        return float(_NOMBRES[token])
    return float(token.replace(",", "."))


def _resultat(verdict: str, article: int, explication: str, recommandation: str, severite: str = "MAJEURE") -> Verdict:
    return {
        "verdict": verdict,
        "severity": "MINEURE" if verdict == "CONFORME" else severite,
        "explanation": explication,
        "recommendation": recommandation if verdict != "CONFORME" else "Maintenir la clause.",
        "article": article,
    }


# --- Article 14 : période d'essai -----------------------------------------------------------

_ESSAI_MAX_JOURS = {"cadre": 90, "employé": 45, "ouvrier": 15}
_ESSAI_PLAFOND = max(_ESSAI_MAX_JOURS.values())  # aucune catégorie ne dépasse 3 mois

# Catégories en arabe : préfixes collés tolérés (و، ف، ب، ل، لل، ال), par exemple « للأطر » ou « والعمال ».
_AR_PREFIXE = r"(?<![ء-ي])[وفبل]{0,2}(?:ال)?"
_AR_CADRE = re.compile(_AR_PREFIXE + r"(?:أطر|إطار)")
_AR_EMPLOYE = re.compile(_AR_PREFIXE + r"مستخدم")
_AR_OUVRIER = re.compile(_AR_PREFIXE + r"(?:عامل|عمال)")


def regle_periode_essai(texte: str) -> Optional[Verdict]:
    t = texte.lower()
    if not any(k in t for k in ["période d'essai", "periode d'essai", "مدة الاختبار", "فترة الاختبار"]):
        return None
    if any(k in t for k in ["durée déterminée", "cdd"]):
        return None  # règles différentes pour les CDD (non couvertes ici)

    categorie = None
    if re.search(r"(?<!\w)(cadres?|assimilés?)(?!\w)", t) or _AR_CADRE.search(t):
        categorie = "cadre"
    elif re.search(r"(?<!\w)employée?s?(?!\w)", t) or _AR_EMPLOYE.search(t):
        categorie = "employé"
    elif re.search(r"(?<!\w)ouvri(er|ère|ers|ères)(?!\w)", t) or _AR_OUVRIER.search(t):
        categorie = "ouvrier"

    renouv = re.search(r"renouvel\w*\s+(deux|trois|plusieurs|\d+)\s+fois", t)
    if renouv and categorie:
        return _resultat(
            "NON_CONFORME", 14,
            "L'article 14 du Code du travail n'autorise qu'un seul renouvellement de la période d'essai.",
            "Limiter le renouvellement de la période d'essai à une seule fois.",
        )

    m = re.search(_NB + r"\s+(mois|jours?|semaines?|أشهر|شهر|يوما|أيام)(\s+et\s+demie?)?", t)
    if not m:
        m_ar = re.search(r"(شهرين|شهر)", t)
        if not m_ar:
            return None
        jours = 30.0 * _nombre(m_ar.group(1))
    else:
        valeur = _nombre(m.group(1)) + (0.5 if m.group(3) else 0.0)
        unite = m.group(2)
        if unite.startswith("mois") or unite in ("أشهر", "شهر"):
            jours = valeur * 30
        elif unite.startswith("semaine"):
            jours = valeur * 7
        else:
            jours = valeur

    if not categorie:
        # Sans catégorie, on ne conclut que si la durée dépasse le plafond de toutes les catégories.
        if jours > _ESSAI_PLAFOND:
            return _resultat(
                "NON_CONFORME", 14,
                f"La période d'essai stipulée (environ {jours:.0f} jours) dépasse le maximum légal de toutes les "
                f"catégories ({_ESSAI_PLAFOND} jours pour les cadres) fixé par l'article 14 du Code du travail.",
                "Ramener la période d'essai au maximum prévu pour la catégorie du salarié (15 jours, 45 jours ou 3 mois).",
            )
        return None

    limite = _ESSAI_MAX_JOURS[categorie]
    if jours > limite:
        return _resultat(
            "NON_CONFORME", 14,
            f"La période d'essai stipulée (environ {jours:.0f} jours) dépasse le maximum légal pour un {categorie} "
            f"({limite} jours) fixé par l'article 14 du Code du travail.",
            f"Ramener la période d'essai à {limite} jours au plus.",
        )
    return _resultat(
        "CONFORME", 14,
        f"La période d'essai (environ {jours:.0f} jours) respecte le maximum de {limite} jours prévu pour un {categorie} "
        "par l'article 14 du Code du travail.",
        "",
    )


# --- Article 184 : durée du travail ---------------------------------------------------------

def regle_duree_travail(texte: str) -> Optional[Verdict]:
    t = texte.lower()
    if "supplémentaire" in t or "agricole" in t:
        return None
    hebdo = re.search(r"(\d+)\s*heures?\s*(?:par|/|chaque)\s*semaine", t) or \
        re.search(r"durée hebdomadaire[^.]*?(\d+)\s*heures", t) or \
        re.search(r"(\d+)\s*ساعة\s*(?:في|كل)\s*الأسبوع", t)
    if hebdo:
        h = int(hebdo.group(1))
        if h > 44:
            return _resultat(
                "NON_CONFORME", 184,
                f"La durée stipulée ({h} h par semaine) dépasse la durée normale de 44 heures fixée par l'article 184.",
                "Ramener la durée hebdomadaire à 44 heures, les heures au-delà étant des heures supplémentaires majorées.",
            )
        return _resultat("CONFORME", 184, f"{h} h par semaine : dans la limite de 44 heures (article 184).", "")

    jour = re.search(r"(\d+)\s*heures?\s*par\s*jour", t)
    if jour:
        h = int(jour.group(1))
        if h > 10:
            return _resultat(
                "NON_CONFORME", 184,
                f"La durée journalière stipulée ({h} h) dépasse le plafond de dix heures par jour (article 184).",
                "Limiter la durée journalière à dix heures, sauf dérogations légales.",
            )
        return _resultat("CONFORME", 184, f"{h} h par jour : dans la limite de dix heures (article 184).", "")
    return None


# --- Article 205 : repos hebdomadaire --------------------------------------------------------

def regle_repos_hebdomadaire(texte: str) -> Optional[Verdict]:
    t = texte.lower()
    if re.search(r"(sept|7)\s+jours\s+sur\s+(sept|7)", t) or "sans repos" in t:
        return _resultat(
            "NON_CONFORME", 205,
            "La clause prive le salarié du repos hebdomadaire obligatoire d'au moins 24 heures (article 205).",
            "Garantir un repos hebdomadaire d'au moins 24 heures consécutives.", "CRITIQUE",
        )
    if "repos hebdomadaire" not in t:
        return None
    heures = re.search(r"repos hebdomadaire[^.]*?" + _NB + r"\s*heures", t)
    if heures:
        h = _nombre(heures.group(1))
        if h < 24:
            return _resultat(
                "NON_CONFORME", 205,
                f"Un repos hebdomadaire de {h:.0f} heures est inférieur au minimum de 24 heures (article 205).",
                "Porter le repos hebdomadaire à 24 heures au moins.", "CRITIQUE",
            )
        return _resultat("CONFORME", 205, f"Repos hebdomadaire de {h:.0f} heures : au moins 24 heures (article 205).", "")
    jours = re.search(_NB + r"\s+jours?", t)
    if jours and _nombre(jours.group(1)) >= 1:
        return _resultat("CONFORME", 205, "Repos hebdomadaire d'au moins un jour : conforme à l'article 205.", "")
    return None


# --- Article 231 : congé annuel payé --------------------------------------------------------

def regle_conge_annuel(texte: str) -> Optional[Verdict]:
    t = texte.lower()
    if not any(k in t for k in ["congé annuel", "congés payés", "congé payé"]):
        return None
    mensuel = re.search(_NB + r"\s+jours?(\s+et\s+demie?)?[^.]*?par\s+mois", t)
    if mensuel:
        j = _nombre(mensuel.group(1)) + (0.5 if mensuel.group(2) else 0.0)
        if j < 1.5:
            return _resultat(
                "NON_CONFORME", 231,
                f"{j:g} jour(s) par mois est inférieur au minimum d'un jour et demi par mois de service (article 231).",
                "Accorder au moins un jour et demi de congé par mois de service.",
            )
        return _resultat("CONFORME", 231, f"{j:g} jour(s) par mois : au moins le minimum légal (article 231).", "")
    annuel = re.search(_NB + r"\s+jours?[^.]*?par\s+an", t)
    if annuel:
        j = _nombre(annuel.group(1))
        if j < 18:
            return _resultat(
                "NON_CONFORME", 231,
                f"{j:g} jours par an est inférieur aux 18 jours (1,5 jour par mois) prévus par l'article 231.",
                "Accorder au moins 18 jours ouvrables de congé annuel payé.",
            )
        return _resultat("CONFORME", 231, f"{j:g} jours par an : au moins 18 jours (article 231).", "")
    return None


# --- Article 143 : âge minimum ---------------------------------------------------------------

def regle_age_minimum(texte: str) -> Optional[Verdict]:
    t = texte.lower()
    m = re.search(r"(?<!moins )âgée?s?\s+de\s+" + _NB + r"\s+ans", t)
    if not m or not re.search(r"embauch|employ|engag|salarié|mineur|recrut", t):
        return None
    age = int(_nombre(m.group(1)))
    if age < 15:
        return _resultat(
            "NON_CONFORME", 143,
            f"L'emploi d'une personne de {age} ans est interdit : l'âge minimum est de quinze ans révolus (article 143).",
            "Ne pas employer de mineurs de moins de quinze ans.", "CRITIQUE",
        )
    return _resultat("CONFORME", 143, f"{age} ans : au-dessus de l'âge minimum de quinze ans (article 143).", "")


# --- Loi 09-08 : données personnelles --------------------------------------------------------

def regle_donnees_personnelles(texte: str) -> Optional[Verdict]:
    t = texte.lower()
    if not any(k in t for k in ["données", "المعطيات", "معطيات"]):
        return None
    if re.search(r"ne pourra[^.]*s'opposer|renonce[^.]*droit d'(accès|opposition|rectification)", t):
        return _resultat(
            "NON_CONFORME", 9,
            "La clause supprime le droit d'opposition de la personne concernée, garanti par l'article 9 de la loi 09-08.",
            "Rétablir le droit d'opposition pour motifs légitimes.", "CRITIQUE",
        )
    if re.search(r"(sans|دون)\s+(leur|son|موافقت)", t) or "دون موافقة" in t:
        return None  # traité par la règle générale d'infraction
    if re.search(r"avec\s+(leur|son)\s+consentement|consentement\s+(préalable|exprès|explicite)", t):
        return _resultat("CONFORME", 4, "Le traitement repose sur le consentement de la personne concernée (article 4, loi 09-08).", "")
    if "mesures techniques et organisationnelles" in t:
        return _resultat("CONFORME", 23, "La clause reprend l'obligation de sécurité de l'article 23 de la loi 09-08.", "")
    if re.search(r"droit d'accès|droit de rectification|droit d'opposition", t) and not re.search(r"ne\s+\w+\s+pas|aucun", t):
        return _resultat("CONFORME", 7, "La clause garantit les droits d'accès, de rectification et d'opposition (articles 7 à 9, loi 09-08).", "")
    return None


REGLES = (
    regle_periode_essai,
    regle_duree_travail,
    regle_repos_hebdomadaire,
    regle_conge_annuel,
    regle_age_minimum,
    regle_donnees_personnelles,
)


def appliquer_regles(texte: str) -> Optional[Verdict]:
    """Renvoie le premier verdict déterministe applicable, ou None."""
    for regle in REGLES:
        res = regle(texte)
        if res is not None:
            return res
    return None


def regles_disponibles() -> List[str]:
    return [r.__name__ for r in REGLES]
