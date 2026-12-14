"""
========================================================================================
LEXIAUDIT MAROC - CLASSIFICATEUR ET RE-RANKER JURIDIQUE (SRC/LEGAL_CLASSIFIER.PY)
========================================================================================
Rôle : Résout la confusion entre similarité sémantique brute et pertinence juridique.
Standard académique : Architecture hybride en 7 étapes recommandée par les experts.
  1. Extraction d'entités (montants en MAD, heures, articles cités)
  2. Classification multi-sujets (SMIG, heures sup, travail de nuit, congés...)
  3. Filtrage des faux-amis (ex: exclusion de l'Art. 249 congé pour une clause de salaire)
  4. Re-ranking juridique contextuel
========================================================================================
"""

import re
from typing import List, Dict, Any, Optional, Iterable

from src.config import settings


# Paramètres du SMIG (Loi 65-99, art. 356 et décrets de revalorisation).
# Les valeurs viennent de la configuration (.env) pour pouvoir suivre les revalorisations
# sans modifier le code. Vérifier les montants en vigueur au Bulletin Officiel.
SMIG_HORAIRE_MIN = settings.smig_horaire
SMIG_HEURES_MENSUELLES = settings.smig_heures_mensuelles
SMIG_MENSUEL_BRUT_MIN = round(SMIG_HORAIRE_MIN * SMIG_HEURES_MENSUELLES, 2)
SMIG_MENSUEL_NET_MIN = settings.smig_mensuel_net


def _has_word(text: str, word: str) -> bool:
    """Recherche d'un mot entier (évite que 'mad' corresponde à 'madame' ou 'net' à 'internet')."""
    return re.search(rf"(?<!\w){re.escape(word)}(?!\w)", text, re.IGNORECASE) is not None


def _has_any_word(text: str, words: Iterable[str]) -> bool:
    return any(_has_word(text, w) for w in words)

class LegalTopicEnum:
    REMUNERATION_SMIG = "remuneration_smig"
    HEURES_SUPPLEMENTAIRES = "heures_supplementaires"
    TRAVAIL_NUIT = "travail_nuit"
    CONGES_PAYES = "conges_payes"
    REPOS_ET_FERIES = "repos_et_feries"
    PERIODE_ESSAI = "periode_essai"
    RUPTURE_LICENCIEMENT = "rupture_licenciement"
    DONNEES_PERSONNELLES_CNDP = "donnees_personnelles_cndp"
    DUREE_TRAVAIL = "duree_travail"
    AGE_MINIMUM = "age_minimum"
    GENERAL = "general"


class LegalClauseClassifier:
    """Analyseur de clauses et extracteur d'entités juridiques marocaines."""

    @staticmethod
    def extract_article_citations(text: str) -> List[int]:
        """Extrait les numéros d'articles cités explicitement dans le texte."""
        citations: List[int] = []
        # Ex: "articles 196, 197, 198, 201 et 202" ou "article 356"
        patterns = [
            r"articles?\s+([\d\s,et]+)",
            r"المواد?\s+([\d\s,و]+)",
            r"المادتين\s+([\d\s,و]+)"
        ]
        for pat in patterns:
            for match in re.finditer(pat, text, re.IGNORECASE):
                group = match.group(1)
                nums = re.findall(r"\d+", group)
                for n in nums:
                    val = int(n)
                    if 1 <= val <= 600 and val not in citations:
                        citations.append(val)
        return citations

    @staticmethod
    def extract_monetary_amount(text: str) -> Optional[Dict[str, Any]]:
        """Extrait les montants financiers (MAD, DH) et la périodicité."""
        # Ex: "2 200 MAD", "2200 dh", "3000 dirhams"
        # Gère les séparateurs de milliers (espace, espace insécable, point) et les décimales :
        # "2 200 MAD", "3.422,72 DH", "3422,72 dirhams", "17,92 DH"
        pattern = (
            r"(?<![\d.,])(\d{1,3}(?:[ \u00a0\u202f.]\d{3})+|\d+)(?:,(\d{1,2}))?"
            r"\s*(?:mad|dhs?|dirhams?|درهم)(?!\w)"
        )
        m = re.search(pattern, text, re.IGNORECASE)
        if not m:
            return None

        integer_part = re.sub(r"[ \u00a0\u202f.]", "", m.group(1))
        decimal_part = m.group(2) or "0"
        try:
            val = float(f"{integer_part}.{decimal_part}")
        except ValueError:
            return None

        is_hourly = _has_any_word(text, ["heure", "horaire", "/h", "de l'heure"])
        is_monthly = _has_any_word(text, ["mensuel", "mensuelle", "mois"])

        return {
            "amount": val,
            "currency": "MAD",
            "is_net": _has_word(text, "net"),
            "is_brut": _has_word(text, "brut"),
            "is_hourly": is_hourly and not is_monthly,
            # Par défaut mensuel pour un contrat de travail
            "is_monthly": is_monthly or not is_hourly,
            "is_forfaitaire": "forfait" in text.lower(),
        }

    @classmethod
    def classify_topics(cls, text: str) -> List[str]:
        """Détecte les domaines juridiques précis auxquels la clause s'applique."""
        t_lower = text.lower()
        topics = []
        # Les numéros d'articles ne sont pris en compte que s'ils sont réellement cités
        # ("article 13", "المادة 172"), jamais comme simple sous-chaîne d'un montant ou d'une date.
        cited = set(cls.extract_article_citations(text))
        currency_words = ["mad", "dh", "dhs", "dirham", "dirhams", "درهم"]
        has_currency = _has_any_word(text, currency_words)

        # 1. Rémunération & SMIG
        keywords_remun = ["rémunération", "salaire", "smig", "forfaitaire", "traitement mensuel", "émoluments", "الأجر", "الراتب"]
        if any(k in t_lower for k in keywords_remun) or has_currency:
            # Exclusion si c'est spécifiquement l'indemnité de congé sans stipulation de salaire principal
            salary_markers = has_currency or any(k in t_lower for k in ["embauche", "percevra", "fixé à"])
            if not ("congé" in t_lower and "indemnité" in t_lower and not salary_markers):
                topics.append(LegalTopicEnum.REMUNERATION_SMIG)

        # 2. Heures supplémentaires
        keywords_hsup = ["heures supplémentaires", "heures sup", "majoration", "surcroît de travail", "travaux exceptionnels", "ساعات إضافية"]
        if any(k in t_lower for k in keywords_hsup) or bool(cited & {196, 197, 198, 201, 202}):
            topics.append(LegalTopicEnum.HEURES_SUPPLEMENTAIRES)

        # 3. Travail de nuit
        keywords_nuit = ["travail de nuit", "nocturne", "heures de nuit", "ليلي", "العمل ليلا"]
        if any(k in t_lower for k in keywords_nuit) or 172 in cited:
            topics.append(LegalTopicEnum.TRAVAIL_NUIT)

        # 4. Congés payés
        keywords_conges = ["congé annuel", "congés annuels", "congés payés", "congé payé", "indemnité de congé",
                           "jours ouvrables de congé", "jours de congé", "العطلة السنوية", "رخصة سنوية"]
        if any(k in t_lower for k in keywords_conges):
            topics.append(LegalTopicEnum.CONGES_PAYES)

        # 4 bis. Repos hebdomadaire et jours fériés (articles 205 et 217)
        keywords_repos = ["repos hebdomadaire", "jours fériés", "jours de fêtes", "jour férié",
                          "sept jours sur sept", "7 jours sur 7", "الراحة الأسبوعية"]
        if any(k in t_lower for k in keywords_repos):
            topics.append(LegalTopicEnum.REPOS_ET_FERIES)

        # 4 ter. Durée du travail (article 184)
        keywords_duree = ["heures par semaine", "durée hebdomadaire", "durée du travail", "heures par jour",
                          "heures hebdomadaires", "ساعة في الأسبوع", "ساعة في اليوم"]
        if (any(k in t_lower for k in keywords_duree) or 184 in cited) and "supplémentaire" not in t_lower:
            topics.append(LegalTopicEnum.DUREE_TRAVAIL)

        # 4 quater. Âge minimum d'admission à l'emploi (article 143)
        # L'âge peut être écrit en chiffres ou en lettres ("âgés de 14 ans", "âgés de quatorze ans").
        if _has_any_word(text, ["mineur", "mineurs"]) or re.search(r"âgée?s?\s+de\s+[\w-]+\s+ans", t_lower):
            topics.append(LegalTopicEnum.AGE_MINIMUM)

        # 5. Période d'essai
        keywords_essai = ["période d'essai", "stage probatoire", "renouvellement de l'essai", "فترة اختبار",
                          "فترة الاختبار", "مدة الاختبار"]
        if any(k in t_lower for k in keywords_essai) or bool(cited & {13, 14}):
            topics.append(LegalTopicEnum.PERIODE_ESSAI)

        # 6. Licenciement / Préavis / Rupture
        keywords_rupture = ["licenciement", "préavis", "démission", "faute grave", "indemnité de rupture", "résiliation", "فصل", "إخطار"]
        if any(k in t_lower for k in keywords_rupture):
            topics.append(LegalTopicEnum.RUPTURE_LICENCIEMENT)

        # 7. Données personnelles / CNDP
        keywords_cndp = ["données à caractère personnel", "données personnelles", "cndp", "biométrique", "transfert à l'étranger",
                         "معطيات شخصية", "المعطيات الشخصية"]
        if any(k in t_lower for k in keywords_cndp):
            topics.append(LegalTopicEnum.DONNEES_PERSONNELLES_CNDP)

        if not topics:
            topics.append(LegalTopicEnum.GENERAL)

        return topics


class LegalReRanker:
    """
    Re-ranker juridique qui réordonne les articles candidats selon leur applicabilité réelle
    et élimine les faux-amis (ex: l'article 249 pour une clause de rémunération sans congé).
    """

    # Cartographie des articles clés par sujet juridique dans le Code du Travail (Loi 65-99)
    TOPIC_PRIMARY_ARTICLES = {
        LegalTopicEnum.REMUNERATION_SMIG: [356, 345, 346, 357, 358],
        LegalTopicEnum.HEURES_SUPPLEMENTAIRES: [196, 197, 201, 198, 202, 199, 200],
        LegalTopicEnum.TRAVAIL_NUIT: [172, 173, 174, 175, 176, 177, 178],
        LegalTopicEnum.CONGES_PAYES: [231, 232, 249, 250, 251, 252],
        LegalTopicEnum.REPOS_ET_FERIES: [205, 217, 206, 224, 226],
        LegalTopicEnum.PERIODE_ESSAI: [14, 13],
        LegalTopicEnum.RUPTURE_LICENCIEMENT: [43, 52, 35, 51, 53, 62],
        LegalTopicEnum.DONNEES_PERSONNELLES_CNDP: [4, 3, 23, 43, 9, 7, 8],
        LegalTopicEnum.DUREE_TRAVAIL: [184, 190],
        LegalTopicEnum.AGE_MINIMUM: [143, 145],
    }

    # Sujets sans règle de score dédiée : leurs articles de référence sont promus de façon générique.
    GENERIC_BOOST_TOPICS = (
        LegalTopicEnum.CONGES_PAYES, LegalTopicEnum.REPOS_ET_FERIES, LegalTopicEnum.PERIODE_ESSAI,
        LegalTopicEnum.RUPTURE_LICENCIEMENT, LegalTopicEnum.DONNEES_PERSONNELLES_CNDP,
        LegalTopicEnum.DUREE_TRAVAIL, LegalTopicEnum.AGE_MINIMUM,
    )

    @classmethod
    def articles_prioritaires(cls, topic: str, clause_text: str) -> List[int]:
        """Articles de référence d'un sujet, ordonnés selon les indices présents dans la clause."""
        base = list(cls.TOPIC_PRIMARY_ARTICLES.get(topic, []))
        t = clause_text.lower()
        prefer: List[int] = []
        if topic == LegalTopicEnum.DONNEES_PERSONNELLES_CNDP:
            if any(k in t for k in ["transf", "pays tiers", "étranger", "etranger"]):
                prefer = [43, 44]
            elif any(k in t for k in ["mesures techniques", "sécurité", "protéger"]):
                prefer = [23, 24]
            elif any(k in t for k in ["opposer", "opposition"]):
                prefer = [9, 7, 8]
            elif any(k in t for k in ["accès", "rectification"]):
                prefer = [7, 8, 9]
        elif topic == LegalTopicEnum.REPOS_ET_FERIES and any(k in t for k in ["fêtes", "férié"]):
            prefer = [217]
        elif topic == LegalTopicEnum.RUPTURE_LICENCIEMENT and any(k in t for k in ["sanction", "contester", "défendre"]):
            prefer = [62, 37]
        elif topic == LegalTopicEnum.RUPTURE_LICENCIEMENT and "indemnité" in t and "préavis" not in t:
            prefer = [52, 53]
        return prefer + [n for n in base if n not in prefer]

    @staticmethod
    def _pilier_du_sujet(topic: str) -> str:
        return "droit_numerique" if topic == LegalTopicEnum.DONNEES_PERSONNELLES_CNDP else "droit_social"

    @classmethod
    def rerank(
        cls,
        clause_text: str,
        candidate_articles: List[Dict[str, Any]],
        laws_database: Dict[str, Dict[str, Any]],
        pillar_filter: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Attribue un score de pertinence juridique composite à chaque article candidat.

        pillar_filter : si renseigné, aucun article d'un autre pilier n'est injecté
        (respect du périmètre demandé et des habilitations RBAC).

        Chaque candidat conserve son score sémantique brut dans 'semantic_score'
        et indique dans 'retrieval_method' s'il vient de la recherche vectorielle
        ('semantique') ou d'une règle métier ('regle_metier').
        """
        def pillar_allowed(p: Optional[str]) -> bool:
            return pillar_filter is None or p == pillar_filter

        cited_numbers = LegalClauseClassifier.extract_article_citations(clause_text)
        topics = LegalClauseClassifier.classify_topics(clause_text)
        c_lower = clause_text.lower()

        # Construction d'un pool enrichi : si des articles clés du sujet manquent, les injecter
        existing_cids = {c["canonical_id"] for c in candidate_articles}
        enriched_candidates = list(candidate_articles)

        # Injection prioritaire des articles cités explicitement
        for cit_no in cited_numbers:
            # Chercher dans laws_database
            for cid, law in laws_database.items():
                if (law.get("article_no") == cit_no and law.get("pillar") == "droit_social"
                        and pillar_allowed("droit_social") and cid not in existing_cids):
                    content_fr = law.get("content", {}).get("fr", {})
                    enriched_candidates.append({
                        "canonical_id": cid,
                        "article_no": cit_no,
                        "title": content_fr.get("title", f"Article {cit_no}"),
                        "pillar": law.get("pillar"),
                        "is_public_order": law.get("is_public_order", False),
                        "severity_default": law.get("severity_default", "MEDIUM"),
                        "similarity_score": 0.70,  # Score de base qui sera boosté
                        "semantic_score": None,
                        "retrieval_method": "regle_metier",
                        "document_text": content_fr.get("full_text", "")
                    })
                    existing_cids.add(cid)

        # Injection des articles de référence pour le sujet principal
        for t in topics:
            target_pillar = cls._pilier_du_sujet(t)
            if not pillar_allowed(target_pillar):
                continue
            primary_nos = cls.articles_prioritaires(t, clause_text)
            for pno in primary_nos[:3]:
                for cid, law in laws_database.items():
                    if law.get("article_no") == pno and law.get("pillar") == target_pillar and cid not in existing_cids:
                        content_fr = law.get("content", {}).get("fr", {})
                        enriched_candidates.append({
                            "canonical_id": cid,
                            "article_no": pno,
                            "title": content_fr.get("title", f"Article {pno}"),
                            "pillar": law.get("pillar"),
                            "is_public_order": law.get("is_public_order", False),
                            "severity_default": law.get("severity_default", "MEDIUM"),
                            "similarity_score": 0.65,
                            "semantic_score": None,
                            "retrieval_method": "regle_metier",
                            "document_text": content_fr.get("full_text", "")
                        })
                        existing_cids.add(cid)

        # Évaluation et scoring de chaque candidat
        reranked = []
        for cand in enriched_candidates:
            art_no = cand.get("article_no")
            cid = cand.get("canonical_id", "")
            base_sim = cand.get("similarity_score", 0.60)
            art_title = cand.get("title", "").lower()
            art_txt = cand.get("document_text", "").lower()

            legal_score = base_sim

            # 1. RÈGLE D'OR : Article cité expressément dans le texte de la clause
            if art_no in cited_numbers and (cand.get("pillar") == "droit_social" or "65-99" in cid):
                legal_score = 0.98

            # 2. RÈGLE SMIG / SALAIRE
            elif LegalTopicEnum.REMUNERATION_SMIG in topics:
                if cand.get("pillar") == "droit_social":
                    # Si c'est l'article 356 (SMIG impératif)
                    if art_no == 356 or "356" in cid:
                        legal_score = 0.95
                    elif art_no == 345: # Liberté de fixation sous réserve du SMIG
                        legal_score = 0.91
                    elif art_no == 346: # Égalité de rémunération
                        legal_score = 0.82
                    # Pénalité sévère pour les faux-amis (ex: article 249 congé annuel)
                    elif art_no == 249 or "congé" in art_title or "congé" in art_txt:
                        if "congé" not in c_lower:
                            legal_score = 0.20  # Rejeté !
                else:
                    legal_score = min(legal_score, 0.40)

            # 3. RÈGLE HEURES SUPPLÉMENTAIRES
            elif LegalTopicEnum.HEURES_SUPPLEMENTAIRES in topics:
                if cand.get("pillar") == "droit_social" and art_no in [196, 197, 201, 198, 202]:
                    legal_score = 0.94
                elif "congé" in art_title and "congé" not in c_lower:
                    legal_score = 0.20
                elif cand.get("pillar") != "droit_social":
                    legal_score = min(legal_score, 0.40)

            # 4. RÈGLE TRAVAIL DE NUIT
            elif LegalTopicEnum.TRAVAIL_NUIT in topics:
                if cand.get("pillar") == "droit_social" and art_no in [172, 173, 174]:
                    legal_score = 0.94
                elif cand.get("pillar") != "droit_social":
                    legal_score = min(legal_score, 0.40)
                elif "congé" in art_title and "congé" not in c_lower:
                    legal_score = 0.20

            # 4 bis. SUJETS SANS RÈGLE DÉDIÉE : promotion des articles de référence
            else:
                for t in topics:
                    if t not in cls.GENERIC_BOOST_TOPICS or cand.get("pillar") != cls._pilier_du_sujet(t):
                        continue
                    prioritaires = cls.articles_prioritaires(t, clause_text)[:3]
                    if art_no in prioritaires:
                        legal_score = max(legal_score, 0.93 - 0.01 * prioritaires.index(art_no))
                        break

            # 5. PÉNALITÉ POUR ARTICLE 1 GÉNÉRAL
            if art_no == 1 and topics != [LegalTopicEnum.GENERAL]:
                legal_score = min(legal_score, 0.45)

            cand_copy = dict(cand)
            cand_copy.setdefault("semantic_score", base_sim)
            cand_copy.setdefault("retrieval_method", "semantique")
            cand_copy["similarity_score"] = round(legal_score, 4)
            reranked.append(cand_copy)

        # Tri décroissant selon la pertinence juridique réelle
        reranked.sort(key=lambda x: x["similarity_score"], reverse=True)
        return reranked
