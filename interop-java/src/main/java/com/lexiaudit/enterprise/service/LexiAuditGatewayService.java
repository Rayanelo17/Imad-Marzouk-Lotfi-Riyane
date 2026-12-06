package com.lexiaudit.enterprise.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.lexiaudit.enterprise.dto.*;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.time.Duration;
import java.time.Instant;
import java.util.*;

@Service
public class LexiAuditGatewayService {

    @Value("${lexiaudit.fastapi.base-url:http://127.0.0.1:8000}")
    private String fastapiBaseUrl;

    // Clé fournie par la variable d'environnement LEXIAUDIT_API_KEY (aucune valeur par défaut).
    @Value("${lexiaudit.fastapi.api-key}")
    private String apiKey;

    private final HttpClient httpClient;
    private final ObjectMapper objectMapper;

    public LexiAuditGatewayService() {
        this.httpClient = HttpClient.newBuilder()
                .connectTimeout(Duration.ofSeconds(10))
                .build();
        this.objectMapper = new ObjectMapper();
    }

    /**
     * Consomme l'API FastAPI Python (/api/v1/predict) et enrichit le résultat avec la certification d'entreprise.
     */
    public EnterpriseAuditResponse processEnterpriseAudit(EnterpriseAuditRequest request) throws Exception {
        // 1. Préparation du payload pour FastAPI Python
        Map<String, Object> payloadMap = new HashMap<>();
        payloadMap.put("document_title", request.getDocumentTitle());
        payloadMap.put("target_pillar", request.getTargetPillar());
        payloadMap.put("similarity_threshold", 0.65);

        List<Map<String, String>> clausesList = new ArrayList<>();
        for (int i = 0; i < request.getClauses().size(); i++) {
            ClauseDto c = request.getClauses().get(i);
            Map<String, String> cMap = new HashMap<>();
            cMap.put("id", c.getId() != null ? c.getId() : "clause_" + (i + 1));
            cMap.put("text", c.getText());
            clausesList.add(cMap);
        }
        payloadMap.put("clauses", clausesList);

        String jsonPayload = objectMapper.writeValueAsString(payloadMap);

        // 2. Appel HTTP sécurisé vers FastAPI (/api/v1/predict) avec l'en-tête RBAC
        String endpoint = fastapiBaseUrl.replaceAll("/$", "") + "/api/v1/predict";
        HttpRequest httpRequest = HttpRequest.newBuilder()
                .uri(URI.create(endpoint))
                .header("Content-Type", "application/json")
                .header("X-API-Key", apiKey)
                .POST(HttpRequest.BodyPublishers.ofString(jsonPayload, StandardCharsets.UTF_8))
                .timeout(Duration.ofSeconds(60))
                .build();

        HttpResponse<String> httpResponse = httpClient.send(httpRequest, HttpResponse.BodyHandlers.ofString());

        if (httpResponse.statusCode() != 200) {
            throw new RuntimeException("Erreur du moteur Python LexiAudit [Code HTTP " 
                    + httpResponse.statusCode() + "] : " + httpResponse.body());
        }

        // 3. Désérialisation et parsing du résultat
        JsonNode rootNode = objectMapper.readTree(httpResponse.body());

        EnterpriseAuditResponse response = new EnterpriseAuditResponse();
        String txId = "TX-MA-" + UUID.randomUUID().toString().substring(0, 8).toUpperCase();
        String nowIso = Instant.now().toString();

        response.setEnterpriseTransactionId(txId);
        response.setEnterpriseClientId(request.getEnterpriseClientId());
        response.setEnterpriseDepartment(request.getDepartment());
        response.setAuditTimestampUtc(nowIso);
        response.setDocumentTitle(request.getDocumentTitle());

        // Résumé
        JsonNode summaryNode = rootNode.get("summary");
        AuditSummaryDto summaryDto = new AuditSummaryDto();
        if (summaryNode != null) {
            summaryDto.setOverallComplianceScore(summaryNode.path("overall_compliance_score").asDouble());
            summaryDto.setRiskLevel(summaryNode.path("risk_level").asText());
            summaryDto.setTotalClausesAnalyzed(summaryNode.path("total_clauses_analyzed").asInt());
            summaryDto.setNonCompliantCount(summaryNode.path("non_compliant_count").asInt());
            summaryDto.setTotalRiskPenaltyPoints(summaryNode.path("total_risk_penalty_points").asDouble());

            response.setOverallScore(summaryDto.getOverallComplianceScore());
            response.setRiskLevel(summaryDto.getRiskLevel());
        }
        response.setSummary(summaryDto);

        // Constatations (Findings)
        List<FindingDto> findings = new ArrayList<>();
        JsonNode findingsNode = rootNode.get("findings");
        if (findingsNode != null && findingsNode.isArray()) {
            for (JsonNode fNode : findingsNode) {
                FindingDto fDto = new FindingDto();
                fDto.setClauseId(fNode.path("clause_id").asText());
                fDto.setClauseText(fNode.path("clause_text").asText());
                fDto.setVerdict(fNode.path("verdict").asText());
                fDto.setSeverity(fNode.path("severity").asText());
                fDto.setExplanation(fNode.path("explanation").asText());
                fDto.setRecommendation(fNode.path("recommendation").asText());
                fDto.setRiskPoints(fNode.path("risk_points").asDouble());

                JsonNode lbNode = fNode.get("legal_basis");
                if (lbNode != null && !lbNode.isNull()) {
                    LegalReferenceDto lbDto = new LegalReferenceDto();
                    lbDto.setCanonicalId(lbNode.path("canonical_id").asText());
                    lbDto.setPillar(lbNode.path("pillar").asText());
                    lbDto.setArticleNo(lbNode.path("article_no").asInt());
                    lbDto.setLawName(lbNode.path("law_name").asText());
                    lbDto.setTitleFr(lbNode.path("title_fr").asText());
                    lbDto.setTextFr(lbNode.path("text_fr").asText());
                    lbDto.setTitleAr(lbNode.path("title_ar").asText());
                    lbDto.setTextAr(lbNode.path("text_ar").asText());
                    lbDto.setSimilarityScore(lbNode.path("similarity_score").asDouble());
                    fDto.setLegalBasis(lbDto);
                }
                findings.add(fDto);
            }
        }
        response.setFindings(findings);

        // 4. Génération de la signature cryptographique d'entreprise (Sceau SHA-256)
        String sealData = txId + "|" + request.getEnterpriseClientId() + "|" + response.getOverallScore() + "|" + nowIso;
        response.setDigitalSecuritySeal(generateSha256(sealData));

        return response;
    }

    public Map<String, Object> checkHealth() {
        Map<String, Object> health = new HashMap<>();
        health.put("gateway_status", "UP");
        health.put("gateway_service", "LexiAudit Enterprise Gateway (Spring Boot)");
        health.put("timestamp", Instant.now().toString());

        try {
            HttpRequest req = HttpRequest.newBuilder()
                    .uri(URI.create(fastapiBaseUrl.replaceAll("/$", "") + "/api/v1/health"))
                    .header("X-API-Key", apiKey)
                    .GET()
                    .timeout(Duration.ofSeconds(3))
                    .build();
            HttpResponse<String> resp = httpClient.send(req, HttpResponse.BodyHandlers.ofString());
            health.put("python_api_connected", resp.statusCode() == 200);
            health.put("python_api_status_code", resp.statusCode());
        } catch (Exception e) {
            health.put("python_api_connected", false);
            health.put("python_api_error", e.getMessage());
        }
        return health;
    }

    private String generateSha256(String input) {
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            byte[] hash = digest.digest(input.getBytes(StandardCharsets.UTF_8));
            StringBuilder hexString = new StringBuilder();
            for (byte b : hash) {
                String hex = Integer.toHexString(0xff & b);
                if (hex.length() == 1) hexString.append('0');
                hexString.append(hex);
            }
            return "SEAL-SHA256:" + hexString.toString().substring(0, 32).toUpperCase();
        } catch (Exception e) {
            return "SEAL-FALLBACK:" + Integer.toHexString(input.hashCode());
        }
    }
}
