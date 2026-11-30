package com.lexiaudit.enterprise;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * Point d'entrée du Microservice Spring Boot "Enterprise Gateway" (TP 4).
 * Orchestre les appels d'entreprises Java vers le moteur d'IA Python LexiAudit Maroc.
 */
@SpringBootApplication
public class LexiAuditEnterpriseGatewayApplication {

    public static void main(String[] args) {
        System.out.println("======================================================================");
        System.out.println("🏛️ DÉMARRAGE DE LA PASSERELLE D'ENTREPRISE JAVA (SPRING BOOT - PORT 8085)");
        System.out.println("======================================================================");
        SpringApplication.run(LexiAuditEnterpriseGatewayApplication.class, args);
    }
}
