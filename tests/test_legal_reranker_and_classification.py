"""
========================================================================================
LEXIAUDIT MAROC - TESTS DU RE-RANKER ET CLASSIFICATEUR JURIDIQUE
========================================================================================
Validation des cas d'arbitrage :
  - Clause 1 : Rémunération 2 200 MAD net (Association Art. 356 SMIG, rejet Art. 249)
  - Clause 2 : Heures supplémentaires Art. 196-202 (Extraction citations explicites)
  - Clause 3 : Travail de nuit Art. 172 (Classification thématique et conformité)
========================================================================================
"""

import sys
import os
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.auditor import LexiAuditEngine
from api.schemas import ClauseToAudit, VerdictEnum, SeverityEnum


@pytest.fixture(scope="module")
def engine():
    return LexiAuditEngine()


def test_salary_below_smig_associates_art_356_not_249(engine):
    """Vérifie que 2 200 MAD est associé au SMIG (Art. 356) et NON aux congés payés (Art. 249)."""
    clause = ClauseToAudit(
        id="c1",
        text="En contrepartie de ses prestations, le salarié percevra une rémunération mensuelle forfaitaire de 2 200 MAD net."
    )
    res = engine.auditer_document("Test_Salary", [clause])
    finding = res.findings[0]

    assert finding.verdict == VerdictEnum.NON_CONFORME
    assert finding.severity == SeverityEnum.CRITIQUE
    assert finding.legal_basis is not None
    # L'article associé doit être le 356 (SMIG) et SURTOUT PAS le 249 (Congé annuel)
    assert finding.legal_basis.article_no == 356
    assert "356" in finding.legal_basis.canonical_id
    assert "SMIG" in finding.explanation or "smig" in finding.explanation


def test_overtime_explicit_citations_extracted_and_conforme(engine):
    """Vérifie que les citations explicites (Art. 196) sont captées avec un score de pertinence élevé."""
    clause = ClauseToAudit(
        id="c2",
        text="Les heures supplémentaires éventuellement effectuées par le salarié seront rémunérées conformément aux dispositions des articles 196, 197, 198, 201 et 202 de la loi n° 65-99 formant Code du travail marocain, en tenant compte des majorations légales applicables selon les horaires et les jours concernés."
    )
    res = engine.auditer_document("Test_Overtime", [clause])
    finding = res.findings[0]

    assert finding.verdict == VerdictEnum.CONFORME
    assert finding.legal_basis is not None
    assert finding.legal_basis.article_no in [196, 197, 198, 201, 202]
    assert finding.legal_basis.similarity_score >= 0.90


def test_night_work_statutory_reference_is_conforme(engine):
    """Vérifie que le travail de nuit est associé à l'article 172 et jugé conforme."""
    clause = ClauseToAudit(
        id="c3",
        text="Le travail de nuit sera soumis aux dispositions légales et réglementaires applicables ainsi qu'aux éventuelles dispositions conventionnelles plus favorables."
    )
    res = engine.auditer_document("Test_Night_Work", [clause])
    finding = res.findings[0]

    assert finding.verdict == VerdictEnum.CONFORME
    assert finding.legal_basis is not None
    assert finding.legal_basis.article_no in [172, 173, 174]
    assert finding.legal_basis.similarity_score >= 0.90
