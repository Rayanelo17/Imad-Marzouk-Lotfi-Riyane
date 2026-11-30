package com.lexiaudit.enterprise.controller;

import com.lexiaudit.enterprise.dto.EnterpriseAuditRequest;
import com.lexiaudit.enterprise.dto.EnterpriseAuditResponse;
import com.lexiaudit.enterprise.service.LexiAuditGatewayService;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

/**
 * Contrôleur REST d'Entreprise (TP 4).
 * Point d'entrée unique pour les portails d'entreprise (Banques, Cabinets d'audit, ERP RH).
 */
@RestController
@RequestMapping("/api/v1/enterprise")
@CrossOrigin(origins = "*")
public class EnterpriseAuditController {

    private final LexiAuditGatewayService gatewayService;

    public EnterpriseAuditController(LexiAuditGatewayService gatewayService) {
        this.gatewayService = gatewayService;
    }

    /**
     * Endpoint d'audit contractuel d'entreprise.
     * Reçoit le document, appelle le moteur IA Python en interne, et retourne le rapport bilingue certifié.
     */
    @PostMapping("/audit")
    public ResponseEntity<?> auditEnterpriseDocument(@Valid @RequestBody EnterpriseAuditRequest request) {
        try {
            EnterpriseAuditResponse response = gatewayService.processEnterpriseAudit(request);
            return ResponseEntity.ok(response);
        } catch (Exception e) {
            return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR)
                    .body(Map.of(
                            "error", true,
                            "message", e.getMessage(),
                            "service", "LexiAudit Enterprise Gateway (Spring Boot)"
                    ));
        }
    }

    /**
     * Endpoint de diagnostic et santé de la passerelle.
     */
    @GetMapping("/health")
    public ResponseEntity<Map<String, Object>> healthCheck() {
        return ResponseEntity.ok(gatewayService.checkHealth());
    }
}
