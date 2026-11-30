# 🏢 LexiAudit Enterprise Gateway (Microservice Spring Boot - TP 4)

Ce sous-projet implémente le **Volet 2 du TP 4 : L'Interopérabilité d'Entreprise (Architecture Polyglotte)**.

Dans les grands groupes (OCP, Banques, multinationales), les portails internes sont généralement développés en **Java / Spring Boot**. Ce microservice joue le rôle de **Passerelle d'Entreprise (Enterprise Gateway)** : il reçoit les requêtes des SI d'entreprise, applique une couche de conformité et de signature numérique, et consomme le moteur d'audit légal Python FastAPI en interne.

---

## 🏛️ Architecture du Flux Polyglotte

```text
[ Client Entreprise / ERP RH ]
              │ (JSON - HTTP POST)
              ▼
[ Spring Boot Gateway (Port 8085) ]
       ├── Validation métier Java (JSR 380)
       ├── Contrôle d'accès & Traçabilité (ClientId, AuditId)
       │
       ▼ (HTTP POST /api/v1/predict avec X-API-Key)
[ Moteur Python LexiAudit (Port 8000) ]
       ├── ChromaDB + Re-ranker Juridique (Loi 65-99, 09-08)
       └── Délibération Légale Bilingue (FR / AR)
       │
       ▼
[ Spring Boot Gateway (Port 8085) ]
       ├── Génération du Sceau Numérique (Signature SHA-256)
       ├── Horodatage de certification (ISO-8601 UTC)
       │
       ▼
[ Rapport d'Audit Certifié Restitué à l'Entreprise ]
```

---

## 🚀 Démarrage Rapide

### Pré-requis
- Java 17 ou 21 (`java -version`)
- Maven (`mvn -version` ou intégration IDE IntelliJ / Eclipse / VS Code)
- Le serveur Python FastAPI doit tourner sur le port 8000 :
  ```bash
  uvicorn api.main:app --host 127.0.0.1 --port 8000
  ```

### Lancement avec Maven
```bash
cd interop-java
mvn clean spring-boot:run
```
Le microservice démarre sur **`http://localhost:8085`**.

---

## 📡 Endpoints de la Gateway

### 1. Diagnostic de santé (`GET /api/v1/enterprise/health`)
Vérifie que la passerelle Java communique bien avec le serveur Python FastAPI :
```bash
curl http://localhost:8085/api/v1/enterprise/health
```

### 2. Audit de contrat d'entreprise (`POST /api/v1/enterprise/audit`)
```bash
curl -X POST http://localhost:8085/api/v1/enterprise/audit \
  -H "Content-Type: application/json" \
  -d '{
    "enterprise_client_id": "OCP-HR-2026",
    "department": "RH",
    "document_title": "Contrat de Travail Cadre",
    "target_pillar": "droit_social",
    "clauses": [
      {
        "id": "c1",
        "text": "En contrepartie, le salarié percevra une rémunération mensuelle de 2 200 MAD net."
      },
      {
        "id": "c2",
        "text": "Les heures supplémentaires effectuées seront rémunérées selon les articles 196 à 202 du Code du travail."
      }
    ]
  }'
```

### Réponse enrichie avec certification d'entreprise :
```json
{
  "enterprise_transaction_id": "TX-MA-8F3B1A2C",
  "enterprise_client_id": "OCP-HR-2026",
  "enterprise_department": "RH",
  "audit_timestamp_utc": "2026-11-23T11:15:00Z",
  "digital_security_seal": "SEAL-SHA256:7B8F9A1C3E2D...",
  "document_title": "Contrat de Travail Cadre",
  "overall_score": 51.2,
  "risk_level": "ORANGE",
  "summary": { ... },
  "findings": [ ... ]
}
```
