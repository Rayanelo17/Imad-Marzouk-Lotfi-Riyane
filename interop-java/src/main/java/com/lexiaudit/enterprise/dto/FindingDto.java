package com.lexiaudit.enterprise.dto;

import com.fasterxml.jackson.annotation.JsonProperty;

public class FindingDto {

    @JsonProperty("clause_id")
    private String clauseId;

    @JsonProperty("clause_text")
    private String clauseText;

    @JsonProperty("verdict")
    private String verdict;

    @JsonProperty("severity")
    private String severity;

    @JsonProperty("explanation")
    private String explanation;

    @JsonProperty("recommendation")
    private String recommendation;

    @JsonProperty("legal_basis")
    private LegalReferenceDto legalBasis;

    @JsonProperty("risk_points")
    private Double riskPoints;

    public FindingDto() {}

    public String getClauseId() { return clauseId; }
    public void setClauseId(String clauseId) { this.clauseId = clauseId; }

    public String getClauseText() { return clauseText; }
    public void setClauseText(String clauseText) { this.clauseText = clauseText; }

    public String getVerdict() { return verdict; }
    public void setVerdict(String verdict) { this.verdict = verdict; }

    public String getSeverity() { return severity; }
    public void setSeverity(String severity) { this.severity = severity; }

    public String getExplanation() { return explanation; }
    public void setExplanation(String explanation) { this.explanation = explanation; }

    public String getRecommendation() { return recommendation; }
    public void setRecommendation(String recommendation) { this.recommendation = recommendation; }

    public LegalReferenceDto getLegalBasis() { return legalBasis; }
    public void setLegalBasis(LegalReferenceDto legalBasis) { this.legalBasis = legalBasis; }

    public Double getRiskPoints() { return riskPoints; }
    public void setRiskPoints(Double riskPoints) { this.riskPoints = riskPoints; }
}
