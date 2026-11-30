package com.lexiaudit.enterprise.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotEmpty;
import java.util.List;

/**
 * Contrat de données d'entrée pour le client d'entreprise Java.
 */
public class EnterpriseAuditRequest {

    @NotBlank(message = "L'identifiant entreprise est obligatoire")
    @JsonProperty("enterprise_client_id")
    private String enterpriseClientId;

    @JsonProperty("department")
    private String department = "RH"; // RH, JURIDIQUE, COMPLIANCE

    @NotBlank(message = "Le titre du document est obligatoire")
    @JsonProperty("document_title")
    private String documentTitle;

    @NotEmpty(message = "La liste des clauses à auditer ne peut pas être vide")
    @JsonProperty("clauses")
    private List<ClauseDto> clauses;

    @JsonProperty("target_pillar")
    private String targetPillar = "all";

    public EnterpriseAuditRequest() {}

    public String getEnterpriseClientId() { return enterpriseClientId; }
    public void setEnterpriseClientId(String enterpriseClientId) { this.enterpriseClientId = enterpriseClientId; }

    public String getDepartment() { return department; }
    public void setDepartment(String department) { this.department = department; }

    public String getDocumentTitle() { return documentTitle; }
    public void setDocumentTitle(String documentTitle) { this.documentTitle = documentTitle; }

    public List<ClauseDto> getClauses() { return clauses; }
    public void setClauses(List<ClauseDto> clauses) { this.clauses = clauses; }

    public String getTargetPillar() { return targetPillar; }
    public void setTargetPillar(String targetPillar) { this.targetPillar = targetPillar; }
}
