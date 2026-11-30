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
from typing import List, Dict, Any, Optional, Tuple


# Paramètres officiels du droit du travail marocain (Loi 65-99 et décrets d'application)
SMIG_MENSUEL_NET_MIN = 2850.0   # Seuil net indicatif pour 191h/mois
SMIG_MENSUEL_BRUT_MIN = 3111.39 # SMIG légal mensuel brut (secteur non agricole)
SMIG_HORAIRE_MIN = 16.30        # Taux horaire légal en MAD

class LegalTopicEnum:
    REMUNERATION_SMIG = "remuneration_smig"
    HEURES_SUPPLEMENTAIRES = "heures_supplementaires"
    TRAVAIL_NUIT = "travail_nuit"
    CONGES_PAYES = "conges_payes"
    REPOS_ET_FERIES = "repos_et_feries"
    PERIODE_ESSAI = "periode_essai"
    RUPTURE_LICENCIEMENT = "rupture_licenciement"
    DONNEES_PERSONNELLES_CNDP = "donnees_personnelles_cndp"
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
        pattern = r"(\d[\d\s]*[\d])\s*(?:mad|dh|dirhams?|درهم)"
        m = re.search(pattern, text, re.IGNORECASE)
        if not m:
            return None
        
        raw_num = m.group(1).replace(" ", "")
        try:
            val = float(raw_num)
        except ValueError:
            return None

        t_lower = text.lower()
        is_net = "net" in t_lower
        is_brut = "brut" in t_lower
        is_monthly = any(w in t_lower for w in ["mensuel", "mois", "par mois", "chaque mois"])
        is_forfait = "forfait" in t_lower

        return {
            "amount": val,
            "currency": "MAD",
            "is_net": is_net,
            "is_brut": is_brut,
            "is_monthly": is_monthly or True,  # Par défaut mensuel pour un contrat de travail
            "is_forfaitaire": is_forfait
        }

    @classmethod
    def classify_topics(cls, text: str) -> List[str]:
        """Détecte les domaines juridiques précis auxquels la clause s'applique."""
        t_lower = text.lower()
        topics = []

        # 1. Rémunération & SMIG
        keywords_remun = ["rémunération", "salaire", "smig", "mad", "dh", "forfaitaire", "traitement mensuel", "émoluments", "الأجر", "الراتب"]
        if any(k in t_lower for k in keywords_remun):
            # Exclusion si c'est spécifiquement l'indemnité de congé sans stipulation de salaire principal
            if not ("congé" in t_lower and "indemnité" in t_lower and not any(k in t_lower for k in ["mad", "dh", "embauche", "percevra", "fixé à"])):
                topics.append(LegalTopicEnum.REMUNERATION_SMIG)

        # 2. Heures supplémentaires
        keywords_hsup = ["heures supplémentaires", "heures sup", "majoration", "surcroît de travail", "travaux exceptionnels", "ساعات إضافية"]
        if any(k in t_lower for k in keywords_hsup) or any(art in t_lower for art in ["196", "197", "198", "201", "202"]):
            topics.append(LegalTopicEnum.HEURES_SUPPLEMENTAIRES)

        # 3. Travail de nuit
        keywords_nuit = ["travail de nuit", "nocturne", "heures de nuit", "ليلي", "العمل ليلا"]
        if any(k in t_lower for k in keywords_nuit) or "172" in t_lower:
            topics.append(LegalTopicEnum.TRAVAIL_NUIT)

        # 4. Congés payés
        keywords_conges = ["congé annuel", "congés payés", "indemnité de congé", "jours ouvrables de congé", "العطلة السنوية", "رخصة سنوية"]
        if any(k in t_lower for k in keywords_conges):
            topics.append(LegalTopicEnum.CONGES_PAYES)

        # 5. Période d'essai
        keywords_essai = ["période d'essai", "stage probatoire", "renouvellement de l'essai", "فترة اختبار"]
        if any(k in t_lower for k in keywords_essai) or any(art in t_lower for art in ["13", "14"]):
            topics.append(LegalTopicEnum.PERIODE_ESSAI)

        # 6. Licenciement / Préavis / Rupture
        keywords_rupture = ["licenciement", "préavis", "démission", "faute grave", "indemnité de rupture", "résiliation", "فصل", "إخطار"]
        if any(k in t_lower for k in keywords_rupture):
            topics.append(LegalTopicEnum.RUPTURE_LICENCIEMENT)

        # 7. Données personnelles / CNDP
        keywords_cndp = ["données à caractère personnel", "données personnelles", "cndp", "biométrique", "transfert à l'étranger", "معطيات شخصية"]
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
        LegalTopicEnum.REPOS_ET_FERIES: [205, 206, 217, 224, 226],
        LegalTopicEnum.PERIODE_ESSAI: [13, 14],
        LegalTopicEnum.RUPTURE_LICENCIEMENT: [35, 41, 52, 53, 56, 61, 62],
        LegalTopicEnum.DONNEES_PERSONNELLES_CNDP: [1, 2, 3, 4, 23, 43, 44]
    }

    @classmethod
    def rerank(
        cls,
        clause_text: str,
        candidate_articles: List[Dict[str, Any]],
        laws_database: Dict[str, Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Attribue un score de pertinence juridique composite à chaque article candidat.
        """
        cited_numbers = LegalClauseClassifier.extract_article_citations(clause_text)
        topics = LegalClauseClassifier.classify_topics(clause_text)
        monetary = LegalClauseClassifier.extract_monetary_amount(clause_text)
        c_lower = clause_text.lower()

        # Construction d'un pool enrichi : si des articles clés du sujet manquent, les injecter
        existing_cids = {c["canonical_id"] for c in candidate_articles}
        enriched_candidates = list(candidate_articles)

        # Injection prioritaire des articles cités explicitement
        for cit_no in cited_numbers:
            # Chercher dans laws_database
            for cid, law in laws_database.items():
                if law.get("article_no") == cit_no and law.get("pillar") == "droit_social" and cid not in existing_cids:
                    content_fr = law.get("content", {}).get("fr", {})
                    enriched_candidates.append({
                        "canonical_id": cid,
                        "article_no": cit_no,
                        "title": content_fr.get("title", f"Article {cit_no}"),
                        "pillar": law.get("pillar"),
                        "is_public_order": law.get("is_public_order", False),
                        "severity_default": law.get("severity_default", "MEDIUM"),
                        "similarity_score": 0.70, # Score de base qui sera boosté
                        "document_text": content_fr.get("full_text", "")
                    })
                    existing_cids.add(cid)

        # Injection des articles de référence pour le sujet principal
        for t in topics:
            target_pillar = "droit_numerique" if t == LegalTopicEnum.DONNEES_PERSONNELLES_CNDP else "droit_social"
            primary_nos = cls.TOPIC_PRIMARY_ARTICLES.get(t, [])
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
                    legal_score = 0.94
                elif "congé" in art_title and "congé" not in c_lower:
                    legal_score = 0.20

            # 5. PÉNALITÉ POUR ARTICLE 1 GÉNÉRAL
            if art_no == 1 and topics != [LegalTopicEnum.GENERAL]:
                legal_score = min(legal_score, 0.45)

            cand_copy = dict(cand)
            cand_copy["similarity_score"] = round(legal_score, 4)
            reranked.append(cand_copy)

        # Tri décroissant selon la pertinence juridique réelle
        reranked.sort(key=lambda x: x["similarity_score"], reverse=True)
        return reranked
