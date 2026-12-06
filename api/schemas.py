"""
========================================================================================
LEXIAUDIT MAROC - CONTRAT D'INTERFACE D'AUDIT (API SCHEMAS)
========================================================================================
Architecture : Modèle Pydantic strict conforme aux spécifications techniques.
Standard académique : Typage statique strict (mypy ready), sérialisation JSON ISO.
========================================================================================
"""

from enum import Enum
from typing import List, Optional, Dict
from pydantic import BaseModel, Field, ConfigDict

from src.config import settings


class VerdictEnum(str, Enum):
    CONFORME = "CONFORME"
    NON_CONFORME = "NON_CONFORME"
    INDETERMINE = "INDETERMINE"  # Politique d'abstention stricte RAG


class SeverityEnum(str, Enum):
    CRITIQUE = "CRITIQUE"
    MAJEURE = "MAJEURE"
    MINEURE = "MINEURE"
    INFO = "INFO"


class PillarEnum(str, Enum):
    DROIT_SOCIAL = "droit_social"
    DROIT_NUMERIQUE = "droit_numerique"
    DROIT_CIVIL = "droit_civil"
    ALL = "all"


class RiskLevelEnum(str, Enum):
    VERT = "VERT"      # 0 à 25
    ORANGE = "ORANGE"  # 26 à 60
    ROUGE = "ROUGE"    # 61 à 100


# =====================================================================
# MODÈLES DE REQUÊTE (REQUEST)
# =====================================================================

class ClauseToAudit(BaseModel):
    id: Optional[str] = Field(default=None, description="Identifiant unique de la clause (ex: clause_1)")
    text: str = Field(..., min_length=5, description="Texte de la clause contractuelle à auditer")

    model_config = ConfigDict(extra="forbid")


class AuditRequest(BaseModel):
    document_title: Optional[str] = Field(default="Contrat_Non_Titre", description="Nom ou référence du contrat")
    clauses: List[ClauseToAudit] = Field(..., min_length=1, description="Liste des clauses contractuelles à analyser")
    target_pillar: PillarEnum = Field(default=PillarEnum.ALL, description="Filtrage par pilier juridique")
    similarity_threshold: float = Field(
        default_factory=lambda: settings.default_similarity_threshold,
        ge=0.0,
        le=1.0,
        description="Seuil minimal de similarité cosinus (0 à 1) pour la politique d'abstention"
    )
    language_hint: Optional[str] = Field(default="fr", description="Indice sur la langue principale ('fr' ou 'ar')")

    model_config = ConfigDict(extra="forbid")


# =====================================================================
# MODÈLES DE RÉPONSE (RESPONSE & FINDINGS)
# =====================================================================

class LegalReference(BaseModel):
    canonical_id: str = Field(..., description="Identifiant unique officiel (ex: MAR-SOC-L65-99-ART-014)")
    pillar: str = Field(..., description="Pilier juridique")
    article_no: int = Field(..., description="Numéro officiel de l'article")
    law_name: str = Field(..., description="Nom de la loi source")
    title_fr: str = Field(..., description="Titre en français (ex: Article 14)")
    text_fr: str = Field(default="", description="Texte intégral officiel en français")
    title_ar: str = Field(..., description="Titre en arabe (ex: المادة 14)")
    text_ar: str = Field(default="", description="Texte intégral officiel en arabe")
    is_public_order: bool = Field(default=False, description="Dispositions impératives d'ordre public")
    similarity_score: float = Field(..., description="Score de pertinence cosinus RAG")


class Finding(BaseModel):
    clause_id: str = Field(..., description="Identifiant de la clause analysée")
    clause_text: str = Field(..., description="Texte soumis")
    verdict: VerdictEnum = Field(..., description="CONFORME | NON_CONFORME | INDETERMINE")
    severity: SeverityEnum = Field(..., description="Gravité de l'anomalie légale")
    legal_basis: Optional[LegalReference] = Field(default=None, description="Article légal source rattaché")
    explanation: str = Field(..., description="Démonstration juridique et motivation du verdict")
    recommendation: str = Field(..., description="Recommandation de rédaction contractuelle ou avenant")
    risk_points: float = Field(default=0.0, description="Points de pénalité de risque calculés")


class AuditSummary(BaseModel):
    total_clauses_analyzed: int
    compliant_count: int
    non_compliant_count: int
    undetermined_count: int
    overall_compliance_score: float = Field(..., ge=0.0, le=100.0, description="Score de conformité global (0-100)")
    risk_level: RiskLevelEnum = Field(..., description="Niveau de risque global : VERT | ORANGE | ROUGE")
    risk_breakdown_by_pillar: Dict[str, float] = Field(default_factory=dict, description="Pénalités par pilier")


class AuditResponse(BaseModel):
    document_title: str
    summary: AuditSummary
    findings: List[Finding]
    audit_engine: str = Field(default="LexiAudit-Engine-ZeroHallucination-v1.0")


# =====================================================================
# MODÈLES POUR L'INTERFACE CONVERSATIONNELLE & VISION MULTIMODALE (CHAT)
# =====================================================================

class ChatRequest(BaseModel):
    message: str = Field(..., description="Message ou question de l'utilisateur")
    image_base64: Optional[str] = Field(default=None, description="Image encodée en base64 de la photo du contrat")
    target_pillar: PillarEnum = Field(default=PillarEnum.ALL, description="Filtrage par pilier légal")
    similarity_threshold: float = Field(default_factory=lambda: settings.default_similarity_threshold, ge=0.0, le=1.0)


class ChatResponse(BaseModel):
    reply: str = Field(..., description="Réponse conversationnelle de l'assistant juridique")
    extracted_text: Optional[str] = Field(default=None, description="Texte extrait de la photo par Vision/OCR")
    audit_result: Optional[AuditResponse] = Field(default=None, description="Rapport d'audit juridique structuré")
    model_used: str = Field(default="LexiAudit-Multimodal-v1.0")


