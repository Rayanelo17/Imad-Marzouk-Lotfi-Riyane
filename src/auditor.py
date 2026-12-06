"""
========================================================================================
MOTEUR D'AUDIT JURIDIQUE STRICT "ZERO-HALLUCINATION" (LEXIAUDIT MAROC)
========================================================================================
Auteur : Senior Software Architect & AI LegalTech Specialist
Stack  : ChromaDB, Sentence-Transformers, Ollama Local API (Mistral), Pydantic.
Règles :
  1. Politique d'abstention stricte : Si similarity_score < seuil -> INDETERMINE (pas d'hallucination).
  2. Grounding obligatoire : L'IA ne peut motiver que sur la base des extraits légaux récupérés.
  3. Bilinguisme natif : Restitution intégrale des textes de lois FR et AR.
  4. Scoring mathématique pondéré selon les piliers et l'ordre public.
========================================================================================
"""

import sys
import os
import json
import re
import urllib.request
import urllib.error
from typing import Dict, Any, List, Optional

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]

from api.schemas import (
    VerdictEnum, SeverityEnum, PillarEnum, RiskLevelEnum,
    Finding, LegalReference, AuditSummary, AuditResponse, ClauseToAudit,
    ChatResponse
)
from pipeline_module2_vector_store import LexiAuditVectorStore
from src.legal_rules import appliquer_regles
from src.legal_classifier import (
    LegalClauseClassifier, LegalReRanker, LegalTopicEnum,
    SMIG_MENSUEL_NET_MIN, SMIG_MENSUEL_BRUT_MIN, SMIG_HORAIRE_MIN
)


def _normaliser_verdict(raw: Any) -> VerdictEnum:
    """Convertit le verdict renvoyé par le LLM ou l'heuristique.

    Toute valeur absente, ambiguë ou inattendue donne INDETERMINE : une réponse
    incomplète du modèle ne doit jamais se transformer en verdict de non-conformité.
    """
    value = str(raw or "").strip().upper().replace("-", "_").replace(" ", "_")
    if value == "CONFORME":
        return VerdictEnum.CONFORME
    if value in ("NON_CONFORME", "NONCONFORME"):
        return VerdictEnum.NON_CONFORME
    return VerdictEnum.INDETERMINE


class LexiAuditEngine:
    """Moteur central d'analyse juridique et de scoring de conformité."""

    def __init__(
        self,
        persist_directory: str = "chroma_db",
        master_json_path: str = "data/lexiaudit_master_legal_corpus.json",
        ollama_url: str = "http://localhost:11434",
        ollama_model: str = "mistral:latest",
        ollama_timeout_seconds: int = 10,
        ollama_vision_model: str = "gemma3:4b",
        use_llm: bool = True,
        top_k: Optional[int] = None,
    ):
        self.ollama_url = ollama_url
        self.ollama_model = ollama_model
        self.ollama_vision_model = ollama_vision_model
        self.ollama_timeout_seconds = ollama_timeout_seconds
        # use_llm=False : analyse 100 % déterministe (évaluation reproductible, CI sans Ollama).
        self.use_llm = use_llm
        # Nombre de candidats récupérés avant re-ranking (None : 10 tous piliers, 5 pour un pilier).
        self.top_k = top_k
        self.vector_store = LexiAuditVectorStore(persist_directory=persist_directory)
        
        # Indexation en mémoire du master dataset pour restitution bilingue complète instantanée
        self.laws_database: Dict[str, Dict[str, Any]] = {}
        if os.path.exists(master_json_path):
            with open(master_json_path, "r", encoding="utf-8") as f:
                records = json.load(f)
                for rec in records:
                    self.laws_database[rec["canonical_id"]] = rec

            # Complétion automatique des textes depuis les corpus individuels si nécessaire
            data_dir = os.path.dirname(master_json_path) or "data"
            for aux_file in ["legal_corpus_global_maroc.json", "legal_corpus_numerique_maroc.json", "legal_corpus_social_maroc.json", "legal_corpus_civil_maroc.json"]:
                aux_path = os.path.join(data_dir, aux_file)
                if os.path.exists(aux_path):
                    try:
                        with open(aux_path, "r", encoding="utf-8") as f:
                            for r in json.load(f):
                                cid = r.get("canonical_id")
                                if cid in self.laws_database:
                                    target_content = self.laws_database[cid].setdefault("content", {})
                                    src_content = r.get("content", {})
                                    for lang_key in ["fr", "ar"]:
                                        curr_t = target_content.get(lang_key, {}).get("full_text", "").strip()
                                        src_t = src_content.get(lang_key, {}).get("full_text", "").strip()
                                        if not curr_t and src_t:
                                            target_content.setdefault(lang_key, {})["full_text"] = src_t
                                            target_content.setdefault(lang_key, {})["title"] = src_content.get(lang_key, {}).get("title", f"Article {r.get('article_no')}")
                    except (OSError, ValueError) as e:
                        print(f"⚠️ Corpus auxiliaire ignoré ({aux_file}) : {e}")

            print(f"🏛️ LexiAuditEngine prêt : {len(self.laws_database)} articles indexés en mémoire avec textes bilingues intégraux.")
        else:
            print(f"⚠️ Avertissement : {master_json_path} introuvable.")

    def _query_local_llm(self, prompt: str, system_prompt: str) -> Optional[Dict[str, Any]]:
        """Interroge Ollama localement avec format JSON strict."""
        url = f"{self.ollama_url}/api/generate"
        payload = {
            "model": self.ollama_model,
            "system": system_prompt,
            "prompt": prompt,
            "format": "json",
            "stream": False,
            "options": {
                "temperature": 0.0,  # Déterministe pour audit légal
                "top_p": 0.1
            }
        }
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
        
        try:
            with urllib.request.urlopen(req, timeout=self.ollama_timeout_seconds) as resp:
                raw_res = json.loads(resp.read().decode("utf-8"))
                response_text = raw_res.get("response", "{}")
                return dict(json.loads(response_text))
        except Exception as e:
            # Fallback si Ollama n'est pas disponible ou réponse non-JSON
            print(f"⚠️ Note LLM local (Ollama) : {e}")
            return None

    def analyser_clause(
        self,
        clause: ClauseToAudit,
        target_pillar: PillarEnum = PillarEnum.ALL,
        similarity_threshold: float = 0.45
    ) -> Finding:
        """
        Analyse une clause contractuelle avec politique d'abstention stricte (Zero-Hallucination).
        """
        clause_id = clause.id or f"clause_{abs(hash(clause.text)) % 10000}"
        pillar_filter = None if target_pillar == PillarEnum.ALL else target_pillar.value

        # 1. RETRIEVAL SÉMANTIQUE DANS CHROMADB
        # Récupération d'un pool large de candidats pour le re-ranking juridique
        results = self.vector_store.rechercher_articles(
            requete=clause.text,
            n_results=self.top_k or (10 if pillar_filter is None else 5),
            pillar=pillar_filter
        )

        # 2. RE-RANKING JURIDIQUE ET RECHERCHE HYBRIDE PAR RÈGLES MÉTIER
        # Résout la confusion entre similarité sémantique brute et applicabilité légale réelle
        results = LegalReRanker.rerank(
            clause_text=clause.text,
            candidate_articles=results,
            laws_database=self.laws_database,
            pillar_filter=pillar_filter
        )

        # 3. POLITIQUE D'ABSTENTION STRICTE (RAG GUARDRAIL)
        if not results or results[0]["similarity_score"] < similarity_threshold:
            best_score = results[0]["similarity_score"] if results else 0.0
            return Finding(
                clause_id=clause_id,
                clause_text=clause.text,
                verdict=VerdictEnum.INDETERMINE,
                severity=SeverityEnum.INFO,
                legal_basis=None,
                explanation=(
                    f"Aucun texte de loi officiel correspondant n'a été trouvé avec un score de certitude suffisant "
                    f"(Score obtenu: {best_score:.3f} < Seuil d'abstention: {similarity_threshold}). "
                    f"Conformément à la politique Zero-Hallucination de LexiAudit, l'IA s'abstient de prononcer un verdict infondé."
                ),
                recommendation="Vérifier si cette stipulation relève d'un domaine non couvert (ex: droit pénal général ou conventions collectives spécifiques).",
                risk_points=0.0
            )

        top_match = results[0]

        canonical_id = top_match["canonical_id"]
        law_rec = self.laws_database.get(canonical_id, {})

        # Extraction des métadonnées officielles bilingues
        source_law = law_rec.get("source_law", {})
        law_name = source_law.get("name_fr", top_match.get("pillar", ""))
        content = law_rec.get("content", {})
        title_fr = content.get("fr", {}).get("title", f"Article {top_match.get('article_no')}")
        text_fr = content.get("fr", {}).get("full_text", top_match.get("document_text", ""))
        title_ar = content.get("ar", {}).get("title", f"المادة {top_match.get('article_no')}")
        text_ar = content.get("ar", {}).get("full_text", "")
        is_pub_order = bool(law_rec.get("is_public_order", top_match.get("is_public_order", False)))
        default_sev = law_rec.get("severity_default", "MEDIUM")

        legal_ref = LegalReference(
            canonical_id=canonical_id,
            pillar=top_match["pillar"],
            article_no=int(top_match["article_no"]),
            law_name=law_name,
            title_fr=title_fr,
            text_fr=text_fr,
            title_ar=title_ar,
            text_ar=text_ar,
            is_public_order=is_pub_order,
            similarity_score=top_match["similarity_score"]
        )

        # 3. INTERROGATION DU LLM STRICTEMENT RESTREINT AU CONTEXTE LÉGAL
        system_prompt = (
            "Tu es l'Expert Auditeur Juridique de LexiAudit Maroc. Tu dois évaluer la conformité d'une clause contractuelle "
            "STRICTEMENT au regard de l'article de loi officiel marocain fourni en contexte.\n"
            "Interdiction formelle d'inventer des lois ou des obligations hors du texte fourni.\n"
            "Tu dois impérativement répondre au format JSON avec les clés suivantes :\n"
            "{\n"
            '  "verdict": "CONFORME", "NON_CONFORME" ou "INDETERMINE" (si l\'article fourni ne permet pas de conclure),\n'
            '  "severity": "CRITIQUE", "MAJEURE", ou "MINEURE",\n'
            '  "explanation": "Motivation juridique précise expliquant la non-conformité ou la conformité",\n'
            '  "recommendation": "Clause corrigée recommandée ou mention de maintien"\n'
            "}"
        )

        user_prompt = (
            f"=== TEXTE LÉGAL OFFICIEL DU MAROC ===\n"
            f"Source : {law_name} ({canonical_id})\n"
            f"Ordre public impératif : {'OUI' if is_pub_order else 'NON'}\n"
            f"Contenu : {text_fr}\n\n"
            f"=== CLAUSE CONTRACTUELLE À AUDITER ===\n"
            f"\"{clause.text}\"\n\n"
            f"Produis ton rapport d'audit en JSON strict."
        )

        llm_analysis = self._query_local_llm(user_prompt, system_prompt) if self.use_llm else None

        # Fallback analytique déterministe si le LLM est inaccessible
        if not llm_analysis:
            llm_analysis = self._analyse_heuristique(clause.text, text_fr, is_pub_order, default_sev)

        verdict = _normaliser_verdict(llm_analysis.get("verdict"))

        raw_sev = str(llm_analysis.get("severity", "MAJEURE")).upper()
        if verdict == VerdictEnum.INDETERMINE:
            severity = SeverityEnum.INFO
        elif "CRITIQUE" in raw_sev or (is_pub_order and verdict == VerdictEnum.NON_CONFORME):
            severity = SeverityEnum.CRITIQUE
        elif "MINEURE" in raw_sev:
            severity = SeverityEnum.MINEURE
        else:
            severity = SeverityEnum.MAJEURE

        if verdict == VerdictEnum.INDETERMINE:
            default_expl = (
                f"L'analyse n'a pas permis de conclure au regard de l'article {legal_ref.article_no} "
                f"({legal_ref.law_name}). Aucun verdict n'est prononcé sans fondement."
            )
            default_reco = "Faire examiner cette clause par un juriste."
        else:
            default_expl = f"Analyse fondée sur l'article {legal_ref.article_no} ({legal_ref.law_name})."
            default_reco = f"Aligner la clause sur les dispositions de l'article {legal_ref.article_no}."
        explanation = llm_analysis.get("explanation") or default_expl
        recommendation = llm_analysis.get("recommendation") or default_reco

        # Calcul des points de risque pour cette clause
        risk_points = self.calculer_points_clause(verdict, severity, top_match["pillar"], is_pub_order)

        return Finding(
            clause_id=clause_id,
            clause_text=clause.text,
            verdict=verdict,
            severity=severity,
            legal_basis=legal_ref,
            explanation=explanation,
            recommendation=recommendation,
            risk_points=risk_points
        )

    @staticmethod
    def _analyse_heuristique(clause_txt: str, law_txt: str, is_pub_order: bool, default_sev: str) -> Dict[str, Any]:
        """Analyseur de secours par règles sémantiques formelles et contrôle SMIG / Horaires."""
        c_lower = clause_txt.lower()
        topics = LegalClauseClassifier.classify_topics(clause_txt)
        money = LegalClauseClassifier.extract_monetary_amount(clause_txt)

        # 1. RÈGLE MÉTIER : CONTRÔLE DU SMIG LÉGAL MAROCAIN (Article 356)
        # Un remboursement de frais n'est pas un salaire : le SMIG ne s'y applique pas.
        est_frais = any(k in c_lower for k in ["rembours", "frais", "note de frais"])
        if LegalTopicEnum.REMUNERATION_SMIG in topics and money and not est_frais:
            amt = money["amount"]
            if money.get("is_hourly"):
                threshold, periode = SMIG_HORAIRE_MIN, "horaire"
            elif money.get("is_net"):
                threshold, periode = SMIG_MENSUEL_NET_MIN, "mensuelle nette"
            else:
                threshold, periode = SMIG_MENSUEL_BRUT_MIN, "mensuelle brute"
            if amt < threshold:
                return {
                    "verdict": "NON_CONFORME",
                    "severity": "CRITIQUE",
                    "explanation": (
                        f"La rémunération {periode} stipulée ({amt:,.2f} {money['currency']}) est inférieure au SMIG légal "
                        f"marocain configuré ({threshold:,.2f} MAD ; {SMIG_HORAIRE_MIN:.2f} MAD/h, "
                        f"soit {SMIG_MENSUEL_BRUT_MIN:,.2f} MAD brut par mois). "
                        f"L'article 356 de la loi n° 65-99 est d'ordre public impératif : toute rémunération inférieure au minimum légal est nulle de plein droit."
                    ),
                    "recommendation": "Revaloriser le montant du salaire contractuel à un niveau au moins égal au SMIG légal réglementaire."
                }
            return {
                "verdict": "CONFORME",
                "severity": "MINEURE",
                "explanation": (
                    f"La rémunération {periode} stipulée ({amt:,.2f} {money['currency']}) est au moins égale au SMIG légal "
                    f"configuré ({threshold:,.2f} MAD), conformément à l'article 356 de la loi n° 65-99."
                ),
                "recommendation": "Maintenir la clause et suivre les revalorisations du SMIG."
            }

        # 2. RÈGLE MÉTIER : HEURES SUPPLÉMENTAIRES (Articles 196 à 202)
        if LegalTopicEnum.HEURES_SUPPLEMENTAIRES in topics:
            if any(k in c_lower for k in ["sans majoration", "forfait sans", "renonce aux heures", "incluses sans indemnité"]):
                return {
                    "verdict": "NON_CONFORME",
                    "severity": "CRITIQUE",
                    "explanation": (
                        "La clause tente d'exclure les majorations légales des heures supplémentaires, en violation directe "
                        "des articles 196 à 202 du Code du travail marocain qui imposent une majoration légale de 25% à 100% selon l'horaire et le jour."
                    ),
                    "recommendation": "Garantir expressément le paiement des heures supplémentaires selon les taux légaux de majoration."
                }
            elif any(k in c_lower for k in ["conformément aux", "articles 196", "majorations légales", "selon les horaires"]):
                return {
                    "verdict": "CONFORME",
                    "severity": "MINEURE",
                    "explanation": (
                        "La stipulation contractuelle renvoie expressément aux articles 196, 197, 198, 201 et 202 de la loi n° 65-99 "
                        "formant Code du travail et confirme l'application intégrale des majorations légales applicables."
                    ),
                    "recommendation": "Maintenir la clause en veillant à la traçabilité des états d'heures supplémentaires."
                }

        # 3. RÈGLE MÉTIER : TRAVAIL DE NUIT (Articles 172 et suivants)
        if LegalTopicEnum.TRAVAIL_NUIT in topics:
            if any(k in c_lower for k in ["soumis aux dispositions légales", "réglementaires applicables", "conventionnelles plus favorables"]):
                return {
                    "verdict": "CONFORME",
                    "severity": "MINEURE",
                    "explanation": (
                        "La stipulation soumet le travail de nuit au cadre légal et réglementaire impératif (articles 172 et suivants du Code du travail) "
                        "tout en réservant le principe de faveur pour d'éventuels accords conventionnels."
                    ),
                    "recommendation": "Maintenir la clause conforme."
                }

        # 4. RÈGLES CHIFFRÉES (période d'essai, durée du travail, repos, congés, âge, données)
        regle = appliquer_regles(clause_txt)
        if regle is not None and regle["verdict"] == "NON_CONFORME":
            return regle

        # 5. INFRACTIONS GÉNÉRALES
        mots_infraction = [
            "renonce", "sans préavis", "sans indemnité", "interdit de contester",
            "décharge totale", "sans recours", "sans consentement", "inférieure au smig",
            "inférieur au smig", "sans son consentement", "céder", "transférer sans",
            "sans autorisation", "sans leur consentement", "sans leur accord", "sans son accord",
            "sans aucune compensation", "sans contrepartie",
        ]
        mots_infraction_ar = ["دون موافقت", "دون إخطار", "دون تعويض", "بدون إخطار", "بدون تعويض", "دون إذن"]
        # Recherche par expressions entières : "céder" ne doit pas correspondre à "procéder".
        est_infraction = (
            any(re.search(rf"(?<!\w){re.escape(m)}(?!\w)", c_lower) for m in mots_infraction)
            or any(m in clause_txt for m in mots_infraction_ar)
            or (is_pub_order and re.search(r"(?<!\w)sans(?!\w)", c_lower) is not None)
        )

        if est_infraction:
            return {
                "verdict": "NON_CONFORME",
                "severity": "CRITIQUE" if is_pub_order or "smig" in c_lower or "données" in c_lower else "MAJEURE",
                "explanation": "La stipulation contractuelle déroge de façon illicite aux dispositions légales d'ordre public protectrices.",
                "recommendation": "Supprimer la clause dérogatoire et se conformer expressément au texte officiel du législateur marocain."
            }
        if regle is not None:
            return regle

        # 6. RENVOI EXPRÈS AU CADRE LÉGAL sur un sujet juridique identifié
        renvois = ["prévus par la réglementation", "conformément à la législation", "conformément à la réglementation",
                   "dispositions légales et réglementaires", "réglementation en vigueur", "législation en vigueur"]
        if topics != [LegalTopicEnum.GENERAL] and any(r in c_lower for r in renvois):
            return {
                "verdict": "CONFORME",
                "severity": "MINEURE",
                "explanation": "La clause renvoie expressément au cadre légal et réglementaire applicable.",
                "recommendation": "Maintenir la clause."
            }

        # Aucune règle ne s'applique : sans LLM, on ne peut pas affirmer la conformité.
        return {
            "verdict": "INDETERMINE",
            "severity": "INFO",
            "explanation": (
                "Le modèle de langage local est indisponible et aucune règle métier déterministe ne couvre cette clause. "
                "LexiAudit s'abstient plutôt que d'affirmer une conformité non vérifiée."
            ),
            "recommendation": "Relancer l'audit avec Ollama actif ou faire examiner la clause par un juriste."
        }

    @staticmethod
    def calculer_points_clause(verdict: VerdictEnum, severity: SeverityEnum, pillar: str, is_public_order: bool) -> float:
        """
        Formule mathématique de pénalité de risque :
        Score_Pénalité = Base_Gravité * Poids_Pilier * Facteur_Ordre_Public
        """
        if verdict != VerdictEnum.NON_CONFORME:
            return 0.0

        # Poids par gravité
        poids_gravite = {
            SeverityEnum.CRITIQUE: 30.0,
            SeverityEnum.MAJEURE: 15.0,
            SeverityEnum.MINEURE: 5.0,
            SeverityEnum.INFO: 0.0
        }.get(severity, 15.0)

        # Pondération académique des Piliers : Droit Social > Droit Numérique > Droit Civil
        poids_pilier = {
            "droit_social": 1.3,     # Protection du travailleur (ordre public social strict)
            "droit_numerique": 1.2,   # Sanctions pénales CNDP / RGPD marocain
            "droit_civil": 1.0        # D.O.C (autonomie de la volonté relative)
        }.get(pillar, 1.0)

        # Multiplicateur d'ordre public impératif
        facteur_op = 1.25 if is_public_order else 1.0

        return round(poids_gravite * poids_pilier * facteur_op, 2)

    def auditer_document(
        self,
        document_title: str,
        clauses: List[ClauseToAudit],
        target_pillar: PillarEnum = PillarEnum.ALL,
        similarity_threshold: float = 0.45
    ) -> AuditResponse:
        """
        Orchestration complète de l'audit contractuel et calcul du score de conformité global (0-100).
        """
        findings: List[Finding] = []
        compliant_count = 0
        non_compliant_count = 0
        undetermined_count = 0
        risk_breakdown: Dict[str, float] = {"droit_social": 0.0, "droit_numerique": 0.0, "droit_civil": 0.0}
        total_penalties = 0.0

        for clause in clauses:
            finding = self.analyser_clause(clause, target_pillar=target_pillar, similarity_threshold=similarity_threshold)
            findings.append(finding)

            if finding.verdict == VerdictEnum.CONFORME:
                compliant_count += 1
            elif finding.verdict == VerdictEnum.NON_CONFORME:
                non_compliant_count += 1
                total_penalties += finding.risk_points
                if finding.legal_basis:
                    p = finding.legal_basis.pillar
                    risk_breakdown[p] = round(risk_breakdown.get(p, 0.0) + finding.risk_points, 2)
            else:
                undetermined_count += 1

        # Calcul du score global : 100 - pénalités plafonnées à 100
        overall_score = max(0.0, round(100.0 - min(100.0, total_penalties), 2))

        # Échelle tricolore de risque
        if overall_score >= 75.0 and non_compliant_count == 0:
            risk_level = RiskLevelEnum.VERT
        elif overall_score >= 50.0:
            risk_level = RiskLevelEnum.ORANGE
        else:
            risk_level = RiskLevelEnum.ROUGE

        summary = AuditSummary(
            total_clauses_analyzed=len(clauses),
            compliant_count=compliant_count,
            non_compliant_count=non_compliant_count,
            undetermined_count=undetermined_count,
            overall_compliance_score=overall_score,
            risk_level=risk_level,
            risk_breakdown_by_pillar=risk_breakdown
        )

        return AuditResponse(
            document_title=document_title,
            summary=summary,
            findings=findings,
            audit_engine="LexiAudit-Engine-ZeroHallucination-v1.0"
        )

    # =====================================================================
    # 5. ASSISTANT CONVERSATIONNEL MULTIMODAL (STYLE CHATGPT / CLAUDE)
    # =====================================================================

    def extraire_texte_image_ollama(self, image_base64: str) -> str:
        """Extrait le texte d'une photo de contrat via le modèle de vision local Ollama (Gemma 3 / Llama Vision)."""
        clean_b64 = image_base64
        if "base64," in clean_b64:
            clean_b64 = clean_b64.split("base64,")[1]

        url = f"{self.ollama_url}/api/generate"
        payload = {
            "model": self.ollama_vision_model,  # Modèle multimodal configuré (OLLAMA_VISION_MODEL)
            "prompt": (
                "Tu es un scanner OCR juridique haute fidélité. Transcris intégralement tout le texte des clauses "
                "contractuelles visibles sur cette photo de document juridique. "
                "Ne fais aucun commentaire, restitue uniquement le texte du contrat en français ou arabe."
            ),
            "images": [clean_b64],
            "stream": False,
            "options": {"temperature": 0.0}
        }
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                res = json.loads(resp.read().decode("utf-8"))
                return str(res.get("response", "")).strip()
        except Exception as e:
            print(f"⚠️ Note Vision OCR locale : {e}")
            return ""

    def traiter_message_chat(
        self,
        message: str,
        image_base64: Optional[str] = None,
        target_pillar: PillarEnum = PillarEnum.ALL,
        similarity_threshold: float = 0.45
    ) -> ChatResponse:
        """Traite une requête conversationnelle ou une analyse photo de contrat."""
        extracted_text = ""
        if image_base64:
            extracted_text = self.extraire_texte_image_ollama(image_base64)

        text_to_process = (extracted_text or message).strip()
        
        # Vérifier si le texte à auditer est une simple instruction ou de vraies clauses contractuelles
        is_generic_prompt = any(
            text_to_process.lower().startswith(p) for p in [
                "veuillez analyser", "peux-tu analyser", "analyse cette photo", "analyse ce contrat",
                "voici mon contrat", "peux-tu auditer", "regarde cette photo"
            ]
        ) and len(text_to_process) < 120

        # Si l'image n'a pas pu être lue par OCR et que le message n'est qu'une consigne
        if image_base64 and not extracted_text and is_generic_prompt:
            return ChatResponse(
                reply=(
                    "📸 **Photo de contrat reçue !**\n\n"
                    "L'extraction automatique OCR n'a pas pu lire la netteté du texte sur cette image.\n\n"
                    "👉 **Pour lancer l'audit immédiatement :**\n"
                    "1. Collez directement le texte des clauses de votre contrat dans le champ de saisie ci-dessous.\n"
                    "2. Ou cliquez sur l'un des exemples préconfigurés dans la barre latérale gauche (ex: *Clause salaire sous le SMIG* ou *Transfert CNDP*)."
                ),
                extracted_text=None,
                audit_result=None,
                model_used="LexiAudit-Vision-v1.0"
            )

        # Détection d'un contrat à auditer
        est_analyse_contrat = bool(
            (extracted_text and len(extracted_text) > 20) or
            (not is_generic_prompt and (
                len(text_to_process) > 60 or 
                any(w in text_to_process.lower() for w in ["article", "clause", "salarié", "employeur", "données", "contrat", "rémunération", "smig", "forfaitaire"])
            ))
        )

        if est_analyse_contrat and len(text_to_process) >= 10:
            # Découpage en clauses (paragraphes)
            raw_clauses = [c.strip() for c in text_to_process.split("\n\n") if len(c.strip()) > 10]
            if not raw_clauses:
                raw_clauses = [text_to_process]

            clauses_obj = [ClauseToAudit(id=f"clause_{i+1}", text=c) for i, c in enumerate(raw_clauses)]
            audit_res = self.auditer_document(
                document_title="Photo_Contrat_Scan" if image_base64 else "Document_Chat",
                clauses=clauses_obj,
                target_pillar=target_pillar,
                similarity_threshold=similarity_threshold
            )

            # Construction d'une réponse conversationnelle chaleureuse et structurée
            score = audit_res.summary.overall_compliance_score
            non_conf = audit_res.summary.non_compliant_count
            niveau = audit_res.summary.risk_level.value

            intro = (
                f"Bonjour ! J'ai bien analysé la photo de votre contrat selon le **droit marocain**.\n\n"
                f"### 📊 Synthèse de Conformité\n"
                f"* **Score Global de Conformité** : **{score} / 100** ({niveau})\n"
                f"* **Clauses analysées** : {audit_res.summary.total_clauses_analyzed}\n"
                f"* **Anomalies détectées** : {non_conf}\n\n"
            )

            corps = "### ⚖️ Détail des Observations Juridiques\n"
            for f in audit_res.findings:
                if f.verdict == VerdictEnum.NON_CONFORME:
                    icon = "🚨" if f.severity == SeverityEnum.CRITIQUE else "⚠️"
                    corps += f"#### {icon} {f.clause_id} : NON CONFORME ({f.severity.value})\n"
                    corps += f"> *« {f.clause_text} »*\n\n"
                    corps += f"**Violation légale** : {f.explanation}\n\n"
                    if f.legal_basis:
                        lb = f.legal_basis
                        corps += f"**Base officielle** : {lb.law_name} — {lb.canonical_id}\n"
                        corps += f"* 🇫🇷 **{lb.title_fr}** : {lb.text_fr[:140]}...\n"
                        if lb.text_ar:
                            corps += f"* 🇲🇦 **{lb.title_ar}** : {lb.text_ar[:140]}...\n"
                    corps += f"\n💡 **Recommandation** : {f.recommendation}\n\n---\n\n"
                elif f.verdict == VerdictEnum.INDETERMINE:
                    corps += f"#### ❓ {f.clause_id} : DISPOSITION NON APPLICABLE (INDÉTERMINÉ)\n"
                    corps += f"> *« {f.clause_text} »*\n\n"
                    corps += f"{f.explanation}\n\n---\n\n"
                else:
                    corps += f"#### ✅ {f.clause_id} : CONFORME\n"
                    corps += f"> *« {f.clause_text} »*\n\nDispositions conformes à la réglementation marocaine en vigueur.\n\n---\n\n"

            conclusion = (
                "Souhaitez-vous que je vous rédige un **avenant de mise en conformité** "
                "ou que je détaille les sanctions applicables ?"
            )

            full_reply = intro + corps + conclusion
            return ChatResponse(
                reply=full_reply,
                extracted_text=extracted_text if image_base64 else None,
                audit_result=audit_res,
                model_used="LexiAudit-Multimodal-v1.0"
            )

        # Si l'utilisateur pose une question juridique libre
        results = self.vector_store.rechercher_articles(
            requete=message,
            n_results=2,
            pillar=None if target_pillar == PillarEnum.ALL else target_pillar.value
        )

        if results and results[0]["similarity_score"] >= 0.50:
            top = results[0]
            cid = top["canonical_id"]
            law_rec = self.laws_database.get(cid, {})
            text_fr = law_rec.get("content", {}).get("fr", {}).get("full_text", top.get("document_text", ""))
            title_fr = law_rec.get("content", {}).get("fr", {}).get("title", f"Article {top.get('article_no')}")
            text_ar = law_rec.get("content", {}).get("ar", {}).get("full_text", "")

            reply = (
                f"Au regard de la législation marocaine applicable, voici les dispositions régissant votre question :\n\n"
                f"### 🏛️ {top.get('pillar', 'Droit Marocain').replace('_', ' ').title()} — {title_fr} ({cid})\n\n"
                f"**Extrait officiel en Français :**\n"
                f"> {text_fr[:350]}...\n\n"
            )
            if text_ar:
                reply += (
                    f"**النص الرسمي بالعربية :**\n"
                    f"> {text_ar[:350]}...\n\n"
                )
            reply += "Avez-vous besoin d'une clarification sur l'application de cet article à un cas particulier ?"
            return ChatResponse(reply=reply, audit_result=None, model_used="LexiAudit-RAG-v1.0")

        return ChatResponse(
            reply=(
                "Bonjour ! Je suis **LexiAudit Maroc**, votre assistant juridique spécialisé dans le Code du Travail, "
                "la Protection des Données Personnelles (Loi 09-08) et le D.O.C.\n\n"
                "Vous pouvez :\n"
                "1. **Prendre en photo ou uploader un scan de votre contrat** pour obtenir un audit immédiat.\n"
                "2. **Coller directement des clauses contractuelles** à auditer.\n"
                "3. **Poser une question juridique précise** sur le droit marocain."
            ),
            audit_result=None,
            model_used="LexiAudit-Assistant-v1.0"
        )
