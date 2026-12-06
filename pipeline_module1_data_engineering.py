"""
========================================================================================
MODULE 1 : DATA ENGINEERING JURIDIQUE & NLP BILINGUE (FR / AR) - LEXIAUDIT MAROC
========================================================================================
Auteur : Senior Data Engineer & NLP Specialist
Objectif : Transformer les 6 sources officielles SGG (Word / PDF) en un Dataset Maître JSON 
           unifié, dé-bruité, hiérarchisé et aligné par article bilingue.

Piliers couverts :
  1. Social    : Code du Travail (Loi n° 65-99)
  2. Numérique : Protection des Données Personnelles (Loi n° 09-08)
  3. Civil     : Dahir formant Code des Obligations et des Contrats (D.O.C)
========================================================================================
"""

import sys
import os
import re
import json
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Tuple, Any

# Gestion de l'encodage terminal Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

try:
    import docx
except ImportError:
    docx = None

try:
    import pypdf
except ImportError:
    pypdf = None


# =====================================================================
# 1. MODÈLE DE DONNÉES STRICT (SCHEMA DEFINITION)
# =====================================================================

@dataclass
class ClauseItem:
    index: int
    text: str

@dataclass
class HierarchyContext:
    livre: str = ""
    partie_ou_titre: str = ""
    chapitre: str = ""
    section: str = ""

@dataclass
class LanguageContent:
    title: str
    full_text: str
    full_text_normalized: str
    hierarchy: HierarchyContext
    clauses: List[ClauseItem] = field(default_factory=list)

@dataclass
class SourceLawMeta:
    code: str
    name_fr: str
    name_ar: str
    official_bulletin: str

@dataclass
class MasterArticleRecord:
    canonical_id: str
    pillar: str  # droit_social | droit_numerique | droit_civil
    source_law: SourceLawMeta
    article_no: int
    is_public_order: bool
    severity_default: str  # CRITICAL | HIGH | MEDIUM | LOW
    topic_tags: List[str]
    content: Dict[str, Any]  # {"fr": asdict(LanguageContent), "ar": asdict(LanguageContent)}
    metadata: Dict[str, Any] = field(default_factory=dict)


# =====================================================================
# 2. MOTEUR DE NETTOYAGE NLP ET NORMALISATION MULTILINGUE
# =====================================================================

class LegalNLPProcessor:
    """Moteur de traitement textuel spécialisé dans les publications officielles SGG."""

    @staticmethod
    def de_hyphenate(texte: str) -> str:
        """
        Répare les césures de mots dues au saut de ligne PDF.
        Ex: 'obli- \ngations' -> 'obligations'
        """
        texte = re.sub(r'(\b\w+)-\s*\n\s*([a-zà-ÿ]\w*\b)', r'\1\2', texte)
        texte = texte.replace('\xa0', ' ')
        return texte

    @staticmethod
    def nettoyer_bruit_sgg_fr(texte: str) -> str:
        """
        Supprime les métadonnées parasites du Secrétariat Général du Gouvernement (FR) :
        - En-têtes 'Royaume du Maroc', 'Bulletin Officiel n°...'
        - Numéros de page isolés ('- 12 -')
        - Appels et corps de notes de bas de page isolés (ex: '12- A comparer avec...')
        """
        texte = LegalNLPProcessor.de_hyphenate(texte)
        # Supprime les numéros de page : "- 14 -" ou "— 14 —"
        texte = re.sub(r'-\s*\d+\s*-', '', texte)
        texte = re.sub(r'ROYAUME DU MAROC.*?\n', '', texte, flags=re.IGNORECASE)
        texte = re.sub(r'BULLETIN OFFICIEL\s+N°?\s*\d+.*?\n', '', texte, flags=re.IGNORECASE)
        texte = re.sub(r'CODE DU TRAVAIL\s+Version consolidée.*?- LOI N° 65\.99', '', texte, flags=re.IGNORECASE)
        texte = re.sub(r'DAHIR FORMANT CODE DES OBLIGATIONS ET DES CONTRATS.*?\n', '', texte, flags=re.IGNORECASE)
        # Supprime les notes de bas de page SGG : "10- A comparer avec..."
        texte = re.sub(r'\n\s*\d{1,3}-\s+[A-Z].*?(?=(?:\n\s*Article|\Z))', '', texte, flags=re.DOTALL)
        return texte

    @staticmethod
    def normaliser_arabe(texte: str) -> str:
        """
        Normalise l'arabe juridique pour la recherche lexicale (BM25) et vectorielle :
        - Suppression complète du Tachkeel (Harakat / Diacritiques)
        - Suppression du Tatweel (Kashida 'ـ')
        - Unification orthographique des formes d'Alif (إ, أ, آ, ٱ -> ا)
        - Unification Yaa / Alif Maqsura (ى -> ي)
        - Unification Ta Marbuta (ة -> ه)
        """
        if not texte:
            return ""
        texte = re.sub(r'[\u064B-\u0652\u0670]', '', texte)
        texte = re.sub(r'ـ+', '', texte)
        texte = re.sub(r'[إأآٱ]', 'ا', texte)
        texte = re.sub(r'ة', 'ه', texte)
        texte = re.sub(r'ى', 'ي', texte)
        return re.sub(r'\s+', ' ', texte).strip()

    @staticmethod
    def segmenter_clauses(texte: str) -> List[ClauseItem]:
        """
        Découpe un texte d'article en alinéas/clauses juridiques sans casser
        la continuité des phrases légales.
        """
        lignes = [l.strip() for l in texte.split('\n') if len(l.strip()) > 10]
        if not lignes:
            lignes = [p.strip() + "." for p in re.split(r'\.\s+', texte) if len(p.strip()) > 10]
        return [ClauseItem(index=idx + 1, text=l) for idx, l in enumerate(lignes)]


# =====================================================================
# 3. EXTRACTION DU CONTEXTE HIÉRARCHIQUE (LIVRES, TITRES, CHAPITRES)
# =====================================================================

class HierarchyTracker:
    """Traqueur d'état pour capturer l'arbre hiérarchique au fur et à mesure du flux textuel."""
    
    def __init__(self, lang: str = "fr"):
        self.lang = lang
        self.livre = ""
        self.partie = ""
        self.chapitre = ""
        self.section = ""

    def update_from_text(self, text_block: str):
        for line in text_block.split('\n'):
            line_clean = line.strip()
            if not line_clean:
                continue

            if self.lang == "fr":
                if re.search(r'\b(?:LIVRE|Livre)\s+[I|V|X|\d+]', line_clean, re.I):
                    self.livre = line_clean
                    self.partie = ""
                    self.chapitre = ""
                    self.section = ""
                elif re.search(r'\b(?:TITRE|Titre|PARTIE|Partie)\s+[I|V|X|\d+]', line_clean, re.I):
                    self.partie = line_clean
                    self.chapitre = ""
                    self.section = ""
                elif re.search(r'\b(?:CHAPITRE|Chapitre)\s+[I|V|X|\d+]', line_clean, re.I):
                    self.chapitre = line_clean
                    self.section = ""
                elif re.search(r'\b(?:SECTION|Section|SOUS-SECTION)\s+[I|V|X|\d+]', line_clean, re.I):
                    self.section = line_clean

            elif self.lang == "ar":
                if re.search(r'\b(?:الكتاب)\s+[الأول|الثاني|الثالث|الرابع|\d+]', line_clean):
                    self.livre = line_clean
                    self.partie = ""
                    self.chapitre = ""
                    self.section = ""
                elif re.search(r'\b(?:القسم|الجزء)\s+[الأول|الثاني|الثالث|الرابع|\d+]', line_clean):
                    self.partie = line_clean
                    self.chapitre = ""
                    self.section = ""
                elif re.search(r'\b(?:الباب)\s+[الأول|الثاني|الثالث|الرابع|\d+]', line_clean):
                    self.chapitre = line_clean
                    self.section = ""
                elif re.search(r'\b(?:الفرع)\s+[الأول|الثاني|الثالث|الرابع|\d+]', line_clean):
                    self.section = line_clean

    def get_current(self) -> HierarchyContext:
        return HierarchyContext(
            livre=self.livre,
            partie_ou_titre=self.partie,
            chapitre=self.chapitre,
            section=self.section
        )


# =====================================================================
# 4. PARSEURS UNIFIÉS PAR FLUX CONTINU
# =====================================================================

class LegalStreamParser:
    """Parseur robuste basé sur re.split pour découper les flux légaux continus."""

    @staticmethod
    def extract_from_docx(file_path: str, max_art_no: int = 1000) -> Dict[int, Dict[str, Any]]:
        doc = docx.Document(file_path)
        full_text = " ".join([p.text for p in doc.paragraphs if p.text.strip()])
        full_text = LegalNLPProcessor.nettoyer_bruit_sgg_fr(full_text)
        full_text = re.sub(r'\bArticle\s+premier\b', 'Article 1', full_text, flags=re.IGNORECASE)

        pattern = r'\b(Article\s+\d+)\b'
        splits = re.split(pattern, full_text)
        
        articles = {}
        tracker = HierarchyTracker(lang="fr")

        for i in range(1, len(splits), 2):
            header = splits[i].strip()
            content = splits[i+1].strip() if i+1 < len(splits) else ""
            
            num_m = re.search(r'\d+', header)
            if not num_m:
                continue
            num = int(num_m.group())
            if num > max_art_no:
                continue

            tracker.update_from_text(content)
            
            # Nettoyer d'éventuels titres structurels collés en fin d'article
            content_clean = re.sub(r'\s+(?:LIVRE|Livre|TITRE|Titre|CHAPITRE|Chapitre|SOUS-SECTION|SECTION|Section)\s+[I|V|X|\d+].*$', '', content, flags=re.DOTALL).strip()
            
            if num not in articles or len(content_clean) > len(articles[num]["text"]):
                articles[num] = {
                    "title": f"Article {num}" if num != 1 else "Article premier",
                    "text": content_clean,
                    "hierarchy": tracker.get_current()
                }

        return articles

    @staticmethod
    def extract_from_pdf(file_path: str, lang: str = "fr", start_page: int = 0, max_art_no: int = 1500) -> Dict[int, Dict[str, Any]]:
        reader = pypdf.PdfReader(file_path)
        pages_text = []
        for p in reader.pages[start_page:]:
            t = p.extract_text()
            if t:
                pages_text.append(t)
                
        full_text = "\n".join(pages_text)
        
        if lang == "fr":
            full_text = LegalNLPProcessor.nettoyer_bruit_sgg_fr(full_text)
            full_text = re.sub(r'\bArticle\s+premier\b', 'Article 1', full_text, flags=re.IGNORECASE)
            pattern = r'\b(Article\s+\d+)\b'
        else:
            full_text = re.sub(r'ـ+', '', full_text)
            full_text = re.sub(r'-\s*\d+\s*-', '', full_text)
            pattern = r'\b(المادة\s*(?:الأولى|\d+)|الفصل\s*(?:الأول|\d+))\b'

        splits = re.split(pattern, full_text)
        articles = {}
        tracker = HierarchyTracker(lang=lang)

        for i in range(1, len(splits), 2):
            header = splits[i].strip()
            content = splits[i+1].strip() if i+1 < len(splits) else ""

            if lang == "ar" and ("الأولى" in header or "الأول" in header):
                num = 1
            else:
                num_m = re.search(r'\d+', header)
                num = int(num_m.group()) if num_m else 0

            if num == 0 or num > max_art_no:
                continue

            tracker.update_from_text(content)

            if lang == "fr":
                content_clean = re.sub(r'\s+(?:LIVRE|TITRE|CHAPITRE|SECTION)\s+[I|V|X|\d+].*$', '', content, flags=re.DOTALL).strip()
                title = f"Article {num}" if num != 1 else "Article premier"
            else:
                content_clean = re.sub(r'\s+(?:الكتاب|القسم|الباب|الفرع)\s+[الأول|الثاني|الثالث|\d+].*$', '', content, flags=re.DOTALL).strip()
                prefix = "الفصل" if "الفصل" in header else "المادة"
                title = f"{prefix} {num}" if num != 1 else f"{prefix} الأول"

            if num not in articles or len(content_clean) > len(articles[num]["text"]):
                articles[num] = {
                    "title": title,
                    "text": content_clean,
                    "hierarchy": tracker.get_current()
                }

        return articles


# =====================================================================
# 5. TAXONOMIE ET CLASSIFICATION DES THÉMATIQUES JURIDIQUES
# =====================================================================

TOPIC_RULES = {
    # Code du Travail (Loi 65-99)
    "periode_essai": ["période d'essai", "essai", "durée de l'essai"],
    "salaire_smig": ["salaire", "smig", "smag", "rémunération", "retenue sur salaire", "prime"],
    "rupture_licenciement": ["licenciement", "préavis", "rupture", "faute grave", "dommages-intérêts", "indemnité de licenciement"],
    "duree_travail_conges": ["heures de travail", "repos hebdomadaire", "congé annuel", "heures supplémentaires", "congé payé"],
    "recrutement_contrat": ["contrat de travail", "cdi", "cdd", "embauche", "salarié étranger", "forme du contrat"],
    "sante_securite": ["médecine du travail", "hygiène", "sécurité", "accident du travail", "comité de sécurité"],
    "representation_syndicat": ["délégués des salariés", "syndicat", "comité d'entreprise", "représentant syndical"],
    
    # Loi 09-08
    "consentement_donnees": ["consentement", "accord exprès", "indubitablement", "sans ambiguïté"],
    "droits_personnes_cndp": ["droit d'accès", "rectification", "opposition", "effacement", "information préalable"],
    "securite_confidentialite": ["sécurité des données", "confidentialité", "secret professionnel", "violation de données"],
    "transfert_transfrontalier": ["transfert", "étranger", "pays tiers", "niveau de protection suffisant"],
    "formalites_cndp": ["commission nationale", "cndp", "déclaration préalable", "autorisation", "registre"],
    "donnees_sensibles": ["données sensibles", "santé", "opinions", "croyances religieuses", "biométrique", "génétique"],
    "sous_traitance_donnees": ["sous-traitant", "sous-traitance", "prestataire", "contrat écrit"],
    
    # D.O.C (Obligations et Contrats)
    "validite_consentement": ["consentement", "erreur", "dol", "violence", "lésion", "incapacité"],
    "force_obligatoire": ["tiennent lieu de loi", "force de loi", "bonne foi", "conventions", "exécutées"],
    "cause_et_objet": ["cause licite", "objet certain", "ordre public", "bonnes mœurs"],
    "nullite_rescision": ["nullité", "rescision", "résolution", "inexistant", "annulable"],
    "responsabilite_contractuelle": ["dommages-intérêts", "préjudice", "faute contractuelle", "inexécution"],
    "clause_penale_doc": ["clause pénale", "peine stipulée", "indemnité forfaitaire"],
    "force_majeure": ["force majeure", "cas fortuit", "demeure du débiteur"],
    "clause_limitative": ["clause limitative", "clause exonératoire", "faute lourde"]
}

def detecter_topics(texte_fr: str) -> List[str]:
    txt_lower = texte_fr.lower()
    matches = [topic for topic, keywords in TOPIC_RULES.items() if any(kw in txt_lower for kw in keywords)]
    return matches if matches else ["dispositions_generales"]


# =====================================================================
# 6. PIPELINE D'ALIGNEMENT BILINGUE ET CONSTRUCTION DU MASTER DATASET
# =====================================================================

class BilingualDatasetBuilder:
    """Orchestrateur de fusion et d'intégrité bilingue."""

    def __init__(self):
        self.master_records: List[MasterArticleRecord] = []
        self.audit_report: Dict[str, Any] = {}

    def process_law_pillar(
        self,
        law_code: str,
        pillar: str,
        name_fr: str,
        name_ar: str,
        bo_ref: str,
        dict_fr: Dict[int, Dict[str, Any]],
        dict_ar: Dict[int, Dict[str, Any]],
        critical_articles: List[int],
        canonical_prefix: str
    ):
        print(f"\n⚙️  Alignement bilingue : {name_fr}...")
        
        all_article_numbers = sorted(list(set(list(dict_fr.keys()) + list(dict_ar.keys()))))
        aligned_count = 0
        missing_in_ar = []
        missing_in_fr = []

        law_meta = SourceLawMeta(
            code=law_code,
            name_fr=name_fr,
            name_ar=name_ar,
            official_bulletin=bo_ref
        )

        for art_no in all_article_numbers:
            has_fr = art_no in dict_fr
            has_ar = art_no in dict_ar

            if has_fr and has_ar:
                aligned_count += 1
            elif has_fr and not has_ar:
                missing_in_ar.append(art_no)
            elif not has_fr and has_ar:
                missing_in_fr.append(art_no)

            # Contenu FR
            fr_item = dict_fr.get(art_no, {"title": f"Article {art_no}", "text": "", "hierarchy": HierarchyContext()})
            txt_fr = fr_item["text"]
            clauses_fr = LegalNLPProcessor.segmenter_clauses(txt_fr)

            # Contenu AR
            default_ar_title = f"الفصل {art_no}" if "DOC" in canonical_prefix else f"المادة {art_no}"
            ar_item = dict_ar.get(art_no, {"title": default_ar_title, "text": "", "hierarchy": HierarchyContext()})
            txt_ar = ar_item["text"]
            txt_ar_norm = LegalNLPProcessor.normaliser_arabe(txt_ar)
            clauses_ar = LegalNLPProcessor.segmenter_clauses(txt_ar)

            canonical_id = f"{canonical_prefix}-ART-{str(art_no).zfill(4 if 'DOC' in canonical_prefix else 3)}"
            is_critical = art_no in critical_articles

            record = MasterArticleRecord(
                canonical_id=canonical_id,
                pillar=pillar,
                source_law=law_meta,
                article_no=art_no,
                is_public_order=is_critical or pillar in ["droit_social", "droit_numerique"],
                severity_default="CRITICAL" if is_critical else "HIGH" if pillar == "droit_numerique" else "MEDIUM",
                topic_tags=detecter_topics(txt_fr),
                content={
                    "fr": asdict(LanguageContent(
                        title=fr_item["title"],
                        full_text=txt_fr,
                        full_text_normalized=txt_fr,
                        hierarchy=fr_item["hierarchy"],
                        clauses=clauses_fr
                    )),
                    "ar": asdict(LanguageContent(
                        title=ar_item["title"],
                        full_text=txt_ar,
                        full_text_normalized=txt_ar_norm,
                        hierarchy=ar_item["hierarchy"],
                        clauses=clauses_ar
                    ))
                },
                metadata={
                    "has_bilingual_parity": (has_fr and has_ar),
                    "character_count_fr": len(txt_fr),
                    "character_count_ar": len(txt_ar),
                    "clauses_count_fr": len(clauses_fr),
                    "clauses_count_ar": len(clauses_ar)
                }
            )
            self.master_records.append(record)

        total_pillar = len(all_article_numbers)
        parity_rate = (aligned_count / total_pillar * 100) if total_pillar > 0 else 0.0

        self.audit_report[law_code] = {
            "law_name": name_fr,
            "total_articles": total_pillar,
            "found_in_fr": len(dict_fr),
            "found_in_ar": len(dict_ar),
            "perfectly_aligned": aligned_count,
            "parity_rate_pct": round(parity_rate, 2),
            "missing_in_arabic": missing_in_ar,
            "missing_in_french": missing_in_fr
        }

        print(f"   -> {aligned_count}/{total_pillar} articles alignés à 100% ({parity_rate:.1f}%)")

    def export_master_dataset(self, output_json_path: str):
        os.makedirs(os.path.dirname(output_json_path), exist_ok=True)
        serializable = [asdict(r) for r in self.master_records]
        with open(output_json_path, "w", encoding="utf-8") as f:
            json.dump(serializable, f, ensure_ascii=False, indent=2)
        print(f"\n💾 Dataset Maître exporté avec succès dans : {output_json_path}")
        print(f"📊 Volume total : {len(serializable)} articles légaux indexés.")

    def imprimer_rapport_integrite(self):
        print("\n" + "="*80)
        print("📋 RAPPORT DE CONTRÔLE D'INTÉGRITÉ & DE COMPLÉTUDE (DATA AUDIT REPORT)")
        print("="*80)
        
        total_global = sum(r["total_articles"] for r in self.audit_report.values())
        aligned_global = sum(r["perfectly_aligned"] for r in self.audit_report.values())
        
        for code, rep in self.audit_report.items():
            print(f"\n📌 {rep['law_name']} ({code.upper()}) :")
            print(f"   • Articles FR trouvés      : {rep['found_in_fr']}")
            print(f"   • Articles AR trouvés      : {rep['found_in_ar']}")
            print(f"   • Correspondance parfaite  : {rep['perfectly_aligned']} / {rep['total_articles']} ({rep['parity_rate_pct']}%)")
            
            if rep["missing_in_arabic"]:
                print(f"   ⚠️ Articles présents en FR mais manquants en AR : {len(rep['missing_in_arabic'])} articles")
            if rep["missing_in_french"]:
                print(f"   ⚠️ Articles présents en AR mais manquants en FR : {len(rep['missing_in_french'])} articles")
                
        pct_global = (aligned_global / total_global * 100) if total_global > 0 else 0
        print("\n" + "-"*80)
        print(f"🎯 SCORE GLOBAL D'ALIGNEMENT DU CORPUS : {aligned_global}/{total_global} articles ({pct_global:.2f}%)")
        print("="*80 + "\n")


# =====================================================================
# 7. EXÉCUTION DU PIPELINE COMPLET SUR LES SOURCES DU PROJET
# =====================================================================

def execute_module_1_pipeline():
    builder = BilingualDatasetBuilder()

    # 1. PILIER SOCIAL : Loi 65-99
    docx_social_fr = "data/raw/code_travail_maroc.docx"
    pdf_social_ar = "data/raw/code_travail_ar.pdf"
    if Path(docx_social_fr).exists() and Path(pdf_social_ar).exists():
        dict_soc_fr = LegalStreamParser.extract_from_docx(docx_social_fr, max_art_no=589)
        dict_soc_ar = LegalStreamParser.extract_from_pdf(pdf_social_ar, lang="ar", max_art_no=589)
        builder.process_law_pillar(
            law_code="loi_65_99",
            pillar="droit_social",
            name_fr="Code du Travail (Loi n° 65-99)",
            name_ar="مدونة الشغل (قانون رقم 65-99)",
            bo_ref="Bulletin Officiel n° 5167 (8 décembre 2003)",
            dict_fr=dict_soc_fr,
            dict_ar=dict_soc_ar,
            critical_articles=[14, 35, 36, 41, 61, 62, 356],
            canonical_prefix="MAR-SOC-L65-99"
        )

    # 2. PILIER NUMÉRIQUE : Loi 09-08
    pdf_num_fr = "data/raw/Loi-09-08-Fr.pdf"
    pdf_num_ar = "data/raw/Loi-09-08-Ar.pdf"
    if Path(pdf_num_fr).exists() and Path(pdf_num_ar).exists():
        dict_num_fr = LegalStreamParser.extract_from_pdf(pdf_num_fr, lang="fr", max_art_no=73)
        dict_num_ar = LegalStreamParser.extract_from_pdf(pdf_num_ar, lang="ar", max_art_no=73)
        builder.process_law_pillar(
            law_code="loi_09_08",
            pillar="droit_numerique",
            name_fr="Loi n° 09-08 relative à la protection des personnes physiques à l'égard du traitement des données à caractère personnel",
            name_ar="قانون رقم 09.08 يتعلق بحماية الأشخاص الذاتيين تجاه معالجة المعطيات ذات الطابع الشخصي",
            bo_ref="Bulletin Officiel n° 5714 (5 mars 2009)",
            dict_fr=dict_num_fr,
            dict_ar=dict_num_ar,
            critical_articles=[4, 5, 8, 9, 10, 12, 13, 23, 24, 43, 44, 53, 54, 55, 58, 59, 60, 61],
            canonical_prefix="MAR-NUM-L09-08"
        )

    # 3. PILIER CIVIL : D.O.C
    pdf_doc_fr = "data/raw/D.O.C_ar-MA (2).pdf"
    pdf_doc_ar = "data/raw/D.O.C_ar-MA (1).pdf"
    if Path(pdf_doc_fr).exists() and Path(pdf_doc_ar).exists():
        dict_doc_fr = LegalStreamParser.extract_from_pdf(pdf_doc_fr, lang="fr", start_page=2, max_art_no=1250)
        dict_doc_ar = LegalStreamParser.extract_from_pdf(pdf_doc_ar, lang="ar", start_page=4, max_art_no=1250)
        builder.process_law_pillar(
            law_code="doc_1913",
            pillar="droit_civil",
            name_fr="Dahir formant Code des Obligations et des Contrats (D.O.C)",
            name_ar="ظهير شريف بمثابة قانون الالتزامات والعقود",
            bo_ref="Bulletin Officiel du 12 septembre 1913 (Édition consolidée 2023)",
            dict_fr=dict_doc_fr,
            dict_ar=dict_doc_ar,
            critical_articles=[2, 19, 21, 57, 59, 60, 62, 107, 108, 109, 230, 264],
            canonical_prefix="MAR-CIV-DOC"
        )

    # Exportation finale et rapport
    builder.export_master_dataset("data/lexiaudit_master_legal_corpus.json")
    builder.imprimer_rapport_integrite()


if __name__ == "__main__":
    execute_module_1_pipeline()
