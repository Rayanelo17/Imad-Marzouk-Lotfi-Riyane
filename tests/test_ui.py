"""
========================================================================================
BANC DE TESTS AUTOMATISÉS TP 3 : INTERFACE STREAMLIT & CLIENT DÉDIÉ (TESTS/TEST_UI.PY)
========================================================================================
Standard pédagogique : EMSI 5 - TP 3 (A. Larhlimi)
Quota exigé : +13 tests d'interface avec streamlit.testing.v1.AppTest.
Valide :
  1. Initialisation de la page Streamlit sans exception
  2. Présence et intégrité de tous les composants d'interface (Sidebar, Inputs, Slider)
  3. Déclenchement de l'alerte de validation si texte vide
  4. Encapsulation stricte du Client HTTP sans exposition de codes d'erreur bruts
========================================================================================
"""

import sys
import os
import unittest

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(CURRENT_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from streamlit.testing.v1 import AppTest
from ui.client import (
    LexiAuditClient,
    MSG_REFUSE
)


class TestLexiAuditStreamlitUI(unittest.TestCase):
    """Banc de tests officiel pour le TP 3 (Streamlit & AppTest)."""

    def setUp(self):
        """Initialise une instance AppTest avant chaque test."""
        app_path = os.path.join(ROOT_DIR, "ui", "app.py")
        self.at = AppTest.from_file(app_path)

    # =====================================================================
    # SECTION 1 : TESTS DU RENDU D'INTERFACE (APPTEST)
    # =====================================================================

    def test_01_app_initialization_no_exceptions(self):
        """Vérifie que le dashboard démarre sans aucune levée d'exception."""
        self.at.run(timeout=10)
        self.assertEqual(len(self.at.exception), 0, f"Exception Streamlit : {self.at.exception}")

    def test_02_sidebar_role_select_exists(self):
        """Vérifie la présence du sélecteur de rôle RBAC dans la sidebar."""
        self.at.run(timeout=10)
        roles = [s for s in self.at.sidebar.selectbox]
        self.assertTrue(len(roles) >= 1)

    def test_03_sidebar_api_key_input_exists(self):
        """Vérifie la présence du champ de saisie de la clé d'API."""
        self.at.run(timeout=10)
        api_keys = [t for t in self.at.sidebar.text_input]
        self.assertTrue(len(api_keys) >= 1)

    def test_04_sidebar_pillar_select_exists(self):
        """Vérifie le sélecteur de pilier juridique (Social, Numérique, Civil)."""
        self.at.run(timeout=10)
        self.assertTrue(len(self.at.sidebar.selectbox) >= 2)

    def test_05_sidebar_similarity_slider_exists(self):
        """Vérifie le slider de réglage du seuil de similarité cosinus."""
        self.at.run(timeout=10)
        self.assertTrue(len(self.at.sidebar.slider) >= 1)
        slider = self.at.sidebar.slider[0]
        self.assertAlmostEqual(slider.value, 0.45, places=2)

    def test_06_document_title_input_exists(self):
        """Vérifie la présence du champ de titre du contrat."""
        self.at.run(timeout=10)
        self.assertTrue(len(self.at.text_input) >= 1)

    def test_07_clause_text_area_exists(self):
        """Vérifie la présence de la zone de texte pour les stipulations contractuelles."""
        self.at.run(timeout=10)
        self.assertTrue(len(self.at.text_area) >= 1)

    def test_08_file_uploader_exists(self):
        """Vérifie la présence du composant d'upload de photo/scan de contrat."""
        self.at.run(timeout=10)
        uploaders = self.at.get("file_uploader")
        self.assertTrue(len(uploaders) >= 1)

    def test_09_audit_button_exists(self):
        """Vérifie la présence du bouton principal 'Lancer l'Audit Juridique'."""
        self.at.run(timeout=10)
        btn_audit = [b for b in self.at.button if "Audit" in b.label]
        self.assertTrue(len(btn_audit) >= 1)

    def test_10_empty_text_warning_displayed_on_audit_click(self):
        """Simule un clic sur 'Lancer l'Audit' avec zone vide et valide l'affichage d'un st.warning."""
        self.at.run(timeout=10)
        # S'assurer que la zone de texte est vide
        self.at.text_area[0].input("").run()
        btn = [b for b in self.at.button if "Audit" in b.label][0]
        btn.click().run()
        # Doit afficher un avertissement st.warning sans crash
        # L'avertissement « pré-audit » est toujours affiché : on cherche celui de la saisie vide.
        self.assertTrue(any("clause contractuelle" in w.value for w in self.at.warning))

    # =====================================================================
    # SECTION 2 : TESTS DU CLIENT DÉDIÉ (STANDARD LARHLIMI)
    # =====================================================================

    def test_11_client_update_key_mechanism(self):
        """Vérifie que le client met à jour dynamiquement l'en-tête X-API-Key."""
        client = LexiAuditClient(api_key="old-key")
        self.assertEqual(client.headers["X-API-Key"], "old-key")
        client.update_key("new-admin-key-2026")
        self.assertEqual(client.headers["X-API-Key"], "new-admin-key-2026")

    def test_12_client_rejects_empty_text_locally(self):
        """Vérifie que le client intercepte localement les textes trop courts sans appel réseau."""
        client = LexiAuditClient()
        res = client.lancer_audit_sync(document_title="test", texte="abc")
        self.assertFalse(res["ok"])
        self.assertEqual(res["message"], MSG_REFUSE)

    def test_13_client_healthcheck_returns_proper_contract(self):
        """Vérifie que la réponse du healthcheck respecte le contrat dict(ok=..., ...)."""
        client = LexiAuditClient()
        res = client.verifier_sante_sync()
        self.assertIn("ok", res)
        self.assertIsInstance(res["ok"], bool)
        if not res["ok"]:
            self.assertIn("message", res)

    def test_14_preset_clause_buttons_present(self):
        """Vérifie que les 4 boutons de clauses d'exemples rapides sont générés."""
        self.at.run(timeout=10)
        preset_buttons = [b for b in self.at.button if any(k in b.label for k in ["SMIG", "CNDP", "Dol", "Sujet"])]
        self.assertEqual(len(preset_buttons), 4)

    def test_15_pre_audit_disclaimer_displayed(self):
        """Vérifie que l'avertissement « pré-audit, à faire valider par un juriste » est affiché."""
        self.at.run(timeout=10)
        avertissements = [w.value for w in self.at.warning if "Pré-audit" in w.value]
        self.assertEqual(len(avertissements), 1)
        self.assertIn("juriste", avertissements[0])


if __name__ == "__main__":
    unittest.main()
