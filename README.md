# 🏛️ LexiAudit Maroc — Moteur d'Audit Juridique Bilingue

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.25%2B-FF4B4B.svg)](https://streamlit.io/)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-VectorStore-orange.svg)](https://www.trychroma.com/)
[![License: Proprietary](https://img.shields.io/badge/License-EMSI%20Academic-purple.svg)]()

> **Plateforme d'audit de conformité juridique et de gouvernance algorithmique bilingue (Français / Arabe) pour le droit marocain.**  
> Projet académique EMSI 5 (Développement et Déploiement d'Applications Intelligentes — M. A. Larhlimi).

---

## 🚀 Installation & Démarrage Rapide

### 1. Installation du package Python (Wheel)
```bash
# Installation directe du package distribué
pip install dist/lexiaudit_maroc-1.0.0-py3-none-any.whl

# Ou en mode développement local
pip install -e .
```

### 2. Commandes CLI intégrées (Entry Points)
```bash
# Audit direct d'une clause en ligne de commande
lexiaudit "En contrepartie, le salarié percevra une rémunération de 2 200 MAD net."

# Démarrer le serveur API FastAPI (port 8000)
lexiaudit-server

# Démarrer l'interface utilisateur Streamlit (port 8501)
lexiaudit-ui
```

### 3. Configuration (obligatoire avant le déploiement)
```bash
cp .env.example .env
# Générer une clé distincte par rôle :
python -c "import secrets; print(secrets.token_urlsafe(32))"
```
- **Clés d'API** : aucune clé n'est écrite en dur. En `development`, des clés aléatoires sont générées si elles
  sont absentes ; en `production`, l'API refuse de démarrer sans 4 clés distinctes d'au moins 24 caractères.
- **CORS** : liste explicite d'origines (`"*"` refusé en production).
- **`/metrics`** : clé ADMIN ou AUDITEUR_GLOBAL requise, sauf `METRICS_PUBLIC=true`.
- **Seuil d'abstention** : `DEFAULT_SIMILARITY_THRESHOLD` est une similarité cosinus (0 = sans rapport, 1 = identique),
  0,45 par défaut (calibré sur un petit échantillon : à valider sur un jeu annoté).
- **SMIG** : `SMIG_HORAIRE`, `SMIG_HEURES_MENSUELLES`, `SMIG_MENSUEL_NET`, à mettre à jour à chaque revalorisation.
- **Mode dégradé** : sans ChromaDB / sentence-transformers, `/health` renvoie `DEGRADED` et les clauses non couvertes
  par une règle métier sont `INDETERMINE`.

---

## 🏛️ Architecture du Projet

- **`src/`** : Cœur du moteur d'audit (RAG, Re-ranker juridique, classification d'entités, scoring).
- **`api/`** : API REST FastAPI versionnée (`/api/v1`), sécurité RBAC (`X-API-Key`), CORS.
- **`ui/`** : Interface Streamlit décisionnelle bilingue et client HTTP découplé (`ui/client.py`).
- **`data/`** : Corpus juridique bilingue officiel (1 896 articles : Code du Travail, Loi 09-08, D.O.C).
- **`chroma_db/`** : Base vectorielle persistante (3 736 vecteurs indexés avec `paraphrase-multilingual-MiniLM-L12-v2`).
- **`interop-java/`** : Passerelle microservice Spring Boot (Architecture Polyglotte d'Entreprise).
- **`tests/`** : Suite de 61 tests automatisés (Pytest + AppTest Streamlit).

---

## 👥 Auteurs
- **Riyane Abdelkader** (`rayanelotfi021@gmail.com`)
- **Imad** — EMSI Casablanca 2026
