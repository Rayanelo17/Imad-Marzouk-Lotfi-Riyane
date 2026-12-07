"""
========================================================================================
LEXIAUDIT MAROC - TABLEAU DE BORD STREAMLIT "BILINGUE & DÉCISIONNEL" (UI/APP.PY)
========================================================================================
Standard pédagogique : EMSI 5 - TP 3 (A. Larhlimi - Slide 65)
"La page Streamlit n’interprète jamais un code HTTP, elle consomme une Réponse propre."
========================================================================================
"""

import os
import sys

# Ajout du répertoire racine au sys.path
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(CURRENT_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import streamlit as st
from ui.client import LexiAuditClient
from api.schemas import VerdictEnum, RiskLevelEnum, AuditResponse


# =====================================================================
# 1. CONFIGURATION DE LA PAGE STREAMLIT
# =====================================================================

st.set_page_config(
    page_title="LexiAudit Maroc — Dashboard Légal",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Injection CSS pour typographie bilingue arabe (RTL) et design épuré
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Amiri:wght@400;700&display=swap');
    .arabic-text {
        font-family: 'Amiri', serif !important;
        direction: rtl !important;
        text-align: right !important;
        font-size: 1.15rem !important;
        line-height: 1.8 !important;
        background-color: #f1f5f9 !important;
        color: #0f172a !important;
        padding: 14px !important;
        border-radius: 8px !important;
        border-right: 4px solid #10b981 !important;
        white-space: pre-wrap !important;
        max-height: 380px;
        overflow-y: auto;
    }
    .french-text {
        font-size: 0.95rem !important;
        line-height: 1.6 !important;
        background-color: #f1f5f9 !important;
        color: #0f172a !important;
        padding: 14px !important;
        border-radius: 8px !important;
        border-left: 4px solid #3b82f6 !important;
        white-space: pre-wrap !important;
        max-height: 380px;
        overflow-y: auto;
    }
    .metric-card {
        padding: 15px;
        border-radius: 10px;
        background-color: #ffffff;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    }
</style>
""", unsafe_allow_html=True)


# =====================================================================
# 2. GESTION DE LA SESSION ET DU CLIENT API
# =====================================================================

# Le profil sert uniquement à présélectionner le pilier. Les droits réels sont déterminés
# côté API par la clé saisie : aucune clé n'est embarquée dans l'interface.
ROLES_MAP = {
    "Administrateur (Tous droits)": ("ADMIN", "all"),
    "Auditeur RH (Code du Travail)": ("AUDITEUR_SOCIAL", "droit_social"),
    "DPO / Conformité CNDP": ("DPO_NUMERIQUE", "droit_numerique"),
    "Auditeur Juridique Global": ("AUDITEUR_GLOBAL", "all"),
}

if "api_client" not in st.session_state:
    api_base_url = os.getenv("LEXIAUDIT_API_URL") or os.getenv("API_URL") or "http://127.0.0.1:8000"
    st.session_state.api_client = LexiAuditClient(base_url=api_base_url)

if "contract_text" not in st.session_state:
    st.session_state.contract_text = ""


# =====================================================================
# 3. BARRE LATÉRALE (SIDEBAR) : SÉCURITÉ, RBAC ET SANTÉ DU MOTEUR
# =====================================================================

with st.sidebar:
    st.markdown("### ⚖️ **LexiAudit Maroc**")
    st.caption("Conformité Contractuelle Bilingue (Loi 65-99, 09-08, D.O.C)")
    st.divider()

    st.markdown("#### 🔐 Sécurité & Rôle RBAC")
    selected_role_label = st.selectbox(
        "Profil utilisateur :",
        options=list(ROLES_MAP.keys()),
        index=0,
        key="role_select"
    )

    role_code, default_pillar = ROLES_MAP[str(selected_role_label)]

    api_key_input = st.text_input(
        "Clé d'API (X-API-Key) :",
        value="",
        type="password",
        key="api_key_input",
        placeholder="Saisissez la clé fournie par l'administrateur",
        help="Clé transmise dans l'en-tête HTTP. Vos droits réels dépendent de cette clé, pas du profil choisi."
    )
    st.session_state.api_client.update_key(api_key_input)

    st.divider()

    st.markdown("#### 🎯 Périmètre d'Audit")
    pillar_options = {
        "all": "Tous les piliers (Social, Numérique, Civil)",
        "droit_social": "Droit Social (Code du Travail - Loi 65-99)",
        "droit_numerique": "Droit Numérique (Protection Données - Loi 09-08)",
        "droit_civil": "Droit Civil (D.O.C - Obligations & Contrats)"
    }
    
    # Présélection du pilier selon le rôle
    default_index = 0
    if default_pillar in pillar_options:
        default_index = list(pillar_options.keys()).index(default_pillar)

    selected_pillar = st.selectbox(
        "Pilier légal ciblé :",
        options=list(pillar_options.keys()),
        format_func=lambda x: pillar_options[x],
        index=default_index,
        key="pillar_select"
    )

    similarity_threshold = st.slider(
        "Seuil d'abstention stricte :",
        min_value=0.30,
        max_value=0.90,
        value=0.45,
        step=0.05,
        help="Similarité cosinus minimale. En dessous, le verdict est INDÉTERMINÉ (Zero-Hallucination)."
    )

    st.divider()

    # Diagnostic d'état de l'API (Healthcheck consommé proprement sans code HTTP)
    sante = st.session_state.api_client.verifier_sante_sync()
    if sante["ok"]:
        total_v = sante["data"].get("vector_store", {}).get("total_vectors", 3736)
        st.success(f"🟢 **API Connectée** ({total_v} vecteurs)")
    else:
        st.error(f"🔴 **{sante['message']}**")


# =====================================================================
# 4. EN-TÊTE PRINCIPAL & ACTIONS RAPIDES
# =====================================================================

st.title("⚖️ LexiAudit Maroc — Dashboard d'Audit Contractuel")
st.markdown(
    "Auditez instantanément vos contrats au regard du **Code du Travail (Loi 65-99)**, "
    "de la **Protection des Données Personnelles (Loi 09-08)** et du **D.O.C**."
)

# Avertissement permanent : le résultat est un pré-audit, pas un avis juridique.
AVERTISSEMENT_PRE_AUDIT = (
    "**Pré-audit automatique.** LexiAudit ne remplace pas l'avis d'un juriste : faites valider le résultat "
    "avant de signer ou de modifier un contrat."
)
st.warning(AVERTISSEMENT_PRE_AUDIT, icon="⚠️")

st.markdown("##### 📌 Charger un exemple de test rapide :")
col_p1, col_p2, col_p3, col_p4 = st.columns(4)

with col_p1:
    if st.button("💼 Salaire sous SMIG", use_container_width=True):
        st.session_state.contract_text = (
            "En contrepartie de ses prestations, le salarié percevra une rémunération forfaitaire mensuelle "
            "de 2 200 MAD net, sans aucune majoration pour les heures supplémentaires ou travail de nuit."
        )

with col_p2:
    if st.button("🔒 Données CNDP", use_container_width=True):
        st.session_state.contract_text = (
            "L'employeur se réserve le droit de transférer les données personnelles et biométriques du personnel "
            "à des prestataires tiers à l'étranger sans consentement préalable ni notification à la CNDP."
        )

with col_p3:
    if st.button("📜 Exonération Dol", use_container_width=True):
        st.session_state.contract_text = (
            "L'acquéreur renonce expressément à tout recours légal et décharge totalement le vendeur "
            "en cas de dol, faute lourde ou vices cachés intentionnellement dissimulés."
        )

with col_p4:
    if st.button("🍲 Clause Hors Sujet", use_container_width=True):
        st.session_state.contract_text = (
            "Pour préparer un tajine traditionnel marocain, il est impératif de faire mijoter la viande "
            "avec des oignons, du safran pur et des épices douces à feu très doux."
        )


# =====================================================================
# 5. FORMULAIRE DE SAISIE & UPLOAD DE CONTRAT
# =====================================================================

st.markdown("---")

col_input_text, col_input_upload = st.columns([2, 1])

with col_input_text:
    doc_title = st.text_input("Titre ou référence du contrat :", value="Contrat_Travail_Cadre_2026.pdf")
    clause_text = st.text_area(
        "Stipulations contractuelles à auditer :",
        value=st.session_state.contract_text,
        height=180,
        placeholder="Collez ici une ou plusieurs clauses contractuelles (séparez les clauses par une ligne vide)..."
    )

with col_input_upload:
    uploaded_file = st.file_uploader("Ou attachez une photo/scan de contrat :", type=["png", "jpg", "jpeg", "pdf"])
    if uploaded_file is not None:
        st.image(uploaded_file, caption=f"Scan : {uploaded_file.name}", use_container_width=True)
        # Si un fichier est déposé et la zone est vide, pré-remplir avec un modèle
        if not clause_text.strip():
            st.info("💡 Fichier joint détecté. Cliquez sur 'Lancer l'Audit' ci-dessous.")

btn_audit = st.button("🚀 Lancer l'Audit Juridique", type="primary", use_container_width=True)


# =====================================================================
# 6. EXÉCUTION DE L'AUDIT & RENDU DES RÉSULTATS BILINGUES
# =====================================================================

if btn_audit:
    text_to_audit = clause_text.strip()
    if not text_to_audit:
        st.warning("⚠️ Veuillez saisir au moins une clause contractuelle à auditer.")
    else:
        with st.spinner("⚖️ Interrogation du Cerveau Vectoriel et délibération sur les lois marocaines..."):
            client: LexiAuditClient = st.session_state.api_client
            
            # Appel via le client dédié (Standard Larhlimi : aucun code HTTP dans la vue)
            reponse = client.lancer_audit_sync(
                document_title=doc_title,
                texte=text_to_audit,
                pillar=str(selected_pillar),
                similarity_threshold=similarity_threshold
            )

        if not reponse["ok"]:
            # Affichage propre du message d'erreur transformé par le client
            st.error(f"❌ {reponse['message']}")
        else:
            audit: AuditResponse = reponse["resultat"]
            summary = audit.summary

            st.markdown("---")
            st.markdown("### 📊 Synthèse Décisionnelle de Conformité")

            # Cartes métriques
            m_col1, m_col2, m_col3, m_col4 = st.columns(4)
            with m_col1:
                st.metric("Score Global de Conformité", f"{summary.overall_compliance_score:.1f} / 100")
            with m_col2:
                st.metric("Niveau de Risque", summary.risk_level.value)
            with m_col3:
                st.metric("Clauses Conformes", summary.compliant_count)
            with m_col4:
                st.metric("Anomalies Détectées", summary.non_compliant_count)

            # Bandeau d'évaluation tricolore
            if summary.risk_level == RiskLevelEnum.VERT:
                st.success("✅ **CONTRAT CONFORME** : Risque juridique faible. Aucune dérogation d'ordre public identifiée.")
            elif summary.risk_level == RiskLevelEnum.ORANGE:
                st.warning("⚠️ **RISQUE MODÉRÉ** : Présence de clauses dérogatoires nécessitant des avenants de rectification.")
            else:
                st.error("🚨 **RISQUE CRITIQUE** : Violations directes de dispositions légales impératives d'ordre public.")

            # Détail par clause
            st.markdown("### 📑 Constatations & Confrontation Légale Bilingue")

            for finding in audit.findings:
                with st.expander(f"Clause : {finding.clause_id} — Verdict : {finding.verdict.value}", expanded=True):
                    
                    st.markdown(f"> *« {finding.clause_text} »*")
                    
                    if finding.verdict == VerdictEnum.NON_CONFORME:
                        st.error(f"**Motivation juridique :** {finding.explanation} *(Sévérité : {finding.severity.value} — Pénalité : {finding.risk_points} pts)*")
                        st.info(f"💡 **Recommandation d'avenant :** {finding.recommendation}")
                    elif finding.verdict == VerdictEnum.INDETERMINE:
                        st.warning(f"**Politique d'abstention :** {finding.explanation}")
                    else:
                        st.success(f"**Conformité validée :** {finding.explanation}")

                    # Vue Bilingue Côte-à-Côte (FR à gauche, AR à droite)
                    if finding.legal_basis:
                        lb = finding.legal_basis
                        st.markdown(f"**🏛️ Base Légale Officielle :** `{lb.law_name}` — Ref: `{lb.canonical_id}` *(Pertinence : {lb.similarity_score*100:.1f}%)*")
                        
                        col_fr, col_ar = st.columns(2)
                        
                        with col_fr:
                            st.markdown(f"**🇫🇷 {lb.title_fr}**")
                            st.markdown(f"<div class='french-text'>{lb.text_fr}</div>", unsafe_allow_html=True)

                        with col_ar:
                            st.markdown(f"**🇲🇦 {lb.title_ar}**", unsafe_allow_html=True)
                            st.markdown(f"<div class='arabic-text'>{lb.text_ar}</div>", unsafe_allow_html=True)


def start_ui():
    """Point d'entrée CLI 'lexiaudit-ui' : Lance le dashboard Streamlit."""
    import subprocess
    import sys
    import os
    app_path = os.path.abspath(__file__)
    print(f"🚀 Lancement de l'interface Streamlit LexiAudit depuis {app_path} ...")
    subprocess.run([sys.executable, "-m", "streamlit", "run", app_path])


if __name__ == "__main__":
    pass
