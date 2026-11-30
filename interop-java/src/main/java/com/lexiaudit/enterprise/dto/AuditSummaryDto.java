package com.lexiaudit.enterprise.dto;

import com.fasterxml.jackson.annotation.JsonProperty;

public class AuditSummaryDto {

    @JsonProperty("overall_compliance_score")
    private Double overallComplianceScore;

    @JsonProperty("risk_level")
    private String riskLevel;

    @JsonProperty("total_clauses_analyzed")
    private Integer totalClausesAnalyzed;

    @JsonProperty("non_compliant_count")
    private Integer nonCompliantCount;

    @JsonProperty("total_risk_penalty_points")
    private Double totalRiskPenaltyPoints;

    public AuditSummaryDto() {}

    public Double getOverallComplianceScore() { return overallComplianceScore; }
    public void setOverallComplianceScore(Double overallComplianceScore) { this.overallComplianceScore = overallComplianceScore; }

    public String getRiskLevel() { return riskLevel; }
    public void setRiskLevel(String riskLevel) { this.riskLevel = riskLevel; }

    public Integer getTotalClausesAnalyzed() { return totalClausesAnalyzed; }
    public void setTotalClausesAnalyzed(Integer totalClausesAnalyzed) { this.totalClausesAnalyzed = totalClausesAnalyzed; }

    public Integer getNonCompliantCount() { return nonCompliantCount; }
    public void setNonCompliantCount(Integer nonCompliantCount) { this.nonCompliantCount = nonCompliantCount; }

    public Double getTotalRiskPenaltyPoints() { return totalRiskPenaltyPoints; }
    public void setTotalRiskPenaltyPoints(Double totalRiskPenaltyPoints) { this.totalRiskPenaltyPoints = totalRiskPenaltyPoints; }
}
