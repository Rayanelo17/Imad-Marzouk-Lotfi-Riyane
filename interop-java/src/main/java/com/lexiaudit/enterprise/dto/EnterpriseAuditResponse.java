package com.lexiaudit.enterprise.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import java.util.List;

/**
 * Réponse enrichie émise par la Gateway Enterprise Spring Boot.
 * Contient le résultat IA Python combiné à la certification d'entreprise (Sceau, Horodatage).
 */
public class EnterpriseAuditResponse {

    @JsonProperty("enterprise_transaction_id")
    private String enterpriseTransactionId;

    @JsonProperty("enterprise_client_id")
    private String enterpriseClientId;

    @JsonProperty("enterprise_department")
    private String enterpriseDepartment;

    @JsonProperty("audit_timestamp_utc")
    private String auditTimestampUtc;

    @JsonProperty("digital_security_seal")
    private String digitalSecuritySeal; // Empreinte cryptographique SHA-256 de certification

    @JsonProperty("document_title")
    private String documentTitle;

    @JsonProperty("overall_score")
    private Double overallScore;

    @JsonProperty("risk_level")
    private String riskLevel;

    @JsonProperty("summary")
    private AuditSummaryDto summary;

    @JsonProperty("findings")
    private List<FindingDto> findings;

    public EnterpriseAuditResponse() {}

    public String getEnterpriseTransactionId() { return enterpriseTransactionId; }
    public void setEnterpriseTransactionId(String enterpriseTransactionId) { this.enterpriseTransactionId = enterpriseTransactionId; }

    public String getEnterpriseClientId() { return enterpriseClientId; }
    public void setEnterpriseClientId(String enterpriseClientId) { this.enterpriseClientId = enterpriseClientId; }

    public String getEnterpriseDepartment() { return enterpriseDepartment; }
    public void setEnterpriseDepartment(String enterpriseDepartment) { this.enterpriseDepartment = enterpriseDepartment; }

    public String getAuditTimestampUtc() { return auditTimestampUtc; }
    public void setAuditTimestampUtc(String auditTimestampUtc) { this.auditTimestampUtc = auditTimestampUtc; }

    public String getDigitalSecuritySeal() { return digitalSecuritySeal; }
    public void setDigitalSecuritySeal(String digitalSecuritySeal) { this.digitalSecuritySeal = digitalSecuritySeal; }

    public String getDocumentTitle() { return documentTitle; }
    public void setDocumentTitle(String documentTitle) { this.documentTitle = documentTitle; }

    public Double getOverallScore() { return overallScore; }
    public void setOverallScore(Double overallScore) { this.overallScore = overallScore; }

    public String getRiskLevel() { return riskLevel; }
    public void setRiskLevel(String riskLevel) { this.riskLevel = riskLevel; }

    public AuditSummaryDto getSummary() { return summary; }
    public void setSummary(AuditSummaryDto summary) { this.summary = summary; }

    public List<FindingDto> getFindings() { return findings; }
    public void setFindings(List<FindingDto> findings) { this.findings = findings; }
}
