"""
Module d'extraction et de structuration bilingue (FR/AR) pour :
1. Loi 09-08 (Protection des données personnelles - CNDP) -> Pilier Numérique
2. D.O.C (Dahir des Obligations et des Contrats) -> Pilier Civil
3. Fusion / Exportation vers datasets JSON compatibles RAG ChromaDB
"""

import sys
import re
import json
from pathlib import Path
from typing import Dict, List, Any, Optional
import pypdf

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")


def normaliser_arabe(texte: str) -> str:
    """Normalise l'arabe juridique pour la recherche lexicale et sémantique."""
    if not texte:
        return ""
    # Suppression du Tachkeel
    texte = re.sub(r'[\u064B-\u0652\u0670]', '', texte)
    # Suppression Tatweel (Kashida)
    texte = re.sub(r'ـ+', '', texte)
    # Normalisation Alif / Yaa / Ta Marbuta
    texte = re.sub(r'[إأآٱ]', 'ا', texte)
    texte = re.sub(r'ة', 'ه', texte)
    texte = re.sub(r'ى', 'ي', texte)
    return re.sub(r'\s+', ' ', texte).strip()


def detecter_topics_09_08(texte_fr: str) -> List[str]:
    """Détecte les thématiques juridiques pour la Loi 09-08."""
    topics = []
    t = texte_fr.lower()
    regles = {
        "consentement_personne": ["consentement", "accord exprès", "sans ambiguïté", "indubitablement"],
        "droits_personnes": ["droit d'accès", "rectification", "opposition", "effacement", "information préalable"],
        "securite_confidentialite": ["sécurité", "confidentialité", "secret professionnel", "destruction"],
        "transfert_etranger": ["transfert", "étranger", "pays tiers", "niveau de protection"],
        "formalites_cndp": ["commission nationale", "cndp", "déclaration", "autorisation", "registre"],
        "donnees_sensibles": ["données sensibles", "santé", "opinions", "religieuses", "génétique", "biométrique", "infraction"],
        "sous_traitance": ["sous-traitant", "sous-traitance", "prestataire", "contrat écrit"],
        "sanctions_penales": ["emprisonnement", "amende", "infraction", "sanction", "peine", "récidive"]
    }
    for tag, mots in regles.items():
        if any(m in t for m in mots):
            topics.append(tag)
    return topics if topics else ["dispositions_generales"]


def detecter_topics_doc(texte_fr: str) -> List[str]:
    """Détecte les thématiques juridiques pour le D.O.C."""
    topics = []
    t = texte_fr.lower()
    regles = {
        "validite_consentement": ["consentement", "erreur", "dol", "violence", "lésion", "incapacité"],
        "force_obligatoire": ["force de loi", "tiennent lieu de loi", "bonne foi", "conventions", "exécutées"],
        "objet_cause": ["cause licite", "objet certain", "ordre public", "bonnes mœurs"],
        "nullite_rescision": ["nullité", "rescision", "résolu", "résolution", "inexistant"],
        "responsabilite_dommages": ["dommages-intérêts", "préjudice", "faute", "responsabilité civile", "inexécution"],
        "clause_penale": ["clause pénale", "peine stipulée", "forfaitaire"],
        "force_majeure": ["force majeure", "cas fortuit", "demeure", "retard"],
        "clause_limitative": ["exonération", "clause limitative", "faute lourde"],
        "interpretation_contrat": ["commune intention", "sens des termes", "interprétation"],
        "garantie_vices": ["vices cachés", "garantie d'éviction", "délivrance"],
        "extinction_obligation": ["paiement", "compensation", "novation", "prescription", "remise de dette"]
    }
    for tag, mots in regles.items():
        if any(m in t for m in mots):
            topics.append(tag)
    return topics if topics else ["theorie_generale_obligations"]


def extraire_texte_pdf(chemin_pdf: str, page_start: int = 0) -> str:
    """Lit un PDF et retourne le texte concaténé."""
    reader = pypdf.PdfReader(chemin_pdf)
    pages = []
    for p in reader.pages[page_start:]:
        txt = p.extract_text()
        if txt:
            pages.append(txt)
    return "\n".join(pages)


# =====================================================================
# EXTRACTION LOI 09-08
# =====================================================================

def extraire_loi_09_08(chemin_fr: str, chemin_ar: str) -> List[Dict[str, Any]]:
    print(f"\n🚀 [Pilier Numérique] Extraction de la Loi 09-08...")
    
    # 1. Parsing Français
    texte_fr = extraire_texte_pdf(chemin_fr)
    # Nettoyage en-têtes et numéros de pages
    texte_fr = re.sub(r'-\s*\d+\s*-', '', texte_fr)
    texte_fr = re.sub(r'BULLETIN OFFICIEL.*?Dahir n°.*?\n', '', texte_fr)
    texte_fr = re.sub(r'\bArticle premier\b', 'Article 1', texte_fr, flags=re.IGNORECASE)
    
    splits_fr = re.split(r'(?:\n|\A)\s*(Article\s+\d+)\b', texte_fr)
    arts_fr = {}
    for i in range(1, len(splits_fr), 2):
        titre = splits_fr[i].strip()
        contenu = splits_fr[i+1].strip() if i+1 < len(splits_fr) else ""
        num = int(re.search(r'\d+', titre).group())
        # Nettoyage des titres structurels en fin d'article
        contenu = re.sub(r'\s+(?:Chapitre|Section|Titre)\s+[I|V|X|\d+].*$', '', contenu, flags=re.DOTALL).strip()
        if num not in arts_fr or len(contenu) > len(arts_fr[num]):
            arts_fr[num] = {
                "titre": f"Article {num}" if num != 1 else "Article premier",
                "contenu": contenu
            }
            
    # 2. Parsing Arabe
    texte_ar = extraire_texte_pdf(chemin_ar)
    texte_ar = re.sub(r'ـ+', '', texte_ar)
    texte_ar = re.sub(r'-\s*\d+\s*-', '', texte_ar)
    texte_ar = re.sub(r'جريدة رسمية.*?\n', '', texte_ar)
    
    splits_ar = re.split(r'(?:\n|\A)\s*(المادة\s*(?:الأولى|\d+))\b', texte_ar)
    arts_ar = {}
    for i in range(1, len(splits_ar), 2):
        titre = splits_ar[i].strip()
        contenu = splits_ar[i+1].strip() if i+1 < len(splits_ar) else ""
        if "الأولى" in titre:
            num = 1
        else:
            m = re.search(r'\d+', titre)
            num = int(m.group()) if m else 0
        contenu = re.sub(r'\s+(?:الباب|الفرع|القسم)\s+[الأول|الثاني|الثالث|\d+].*$', '', contenu, flags=re.DOTALL).strip()
        if num > 0 and (num not in arts_ar or len(contenu) > len(arts_ar[num])):
            arts_ar[num] = {
                "titre": f"المادة {num}" if num != 1 else "المادة الأولى",
                "contenu": contenu
            }

    print(f"  -> FR: {len(arts_fr)} articles extraits")
    print(f"  -> AR: {len(arts_ar)} articles extraits")

    articles_critiques = [4, 5, 8, 9, 10, 12, 13, 23, 24, 43, 44, 53, 54, 55, 56, 57, 58, 59, 60, 61]
    
    dataset = []
    all_nums = sorted(list(set(list(arts_fr.keys()) + list(arts_ar.keys()))))
    for num in all_nums:
        fr_data = arts_fr.get(num, {"titre": f"Article {num}", "contenu": ""})
        ar_data = arts_ar.get(num, {"titre": f"المادة {num}", "contenu": ""})
        
        txt_fr = fr_data["contenu"]
        txt_ar = ar_data["contenu"]
        
        clauses_fr = [p.strip() for p in txt_fr.split('\n') if len(p.strip()) > 10]
        if not clauses_fr and txt_fr:
            clauses_fr = [s.strip() + "." for s in re.split(r'\.\s+', txt_fr) if len(s.strip()) > 10]
            
        clauses_ar = [p.strip() for p in txt_ar.split('\n') if len(p.strip()) > 10]
        if not clauses_ar and txt_ar:
            clauses_ar = [s.strip() + "." for s in re.split(r'\.\s+', txt_ar) if len(s.strip()) > 10]
            
        obj = {
            "canonical_id": f"MAR-NUM-L09-08-ART-{str(num).zfill(3)}",
            "pillar": "droit_numerique",
            "source_law": {
                "code": "loi_09_08",
                "name_fr": "Loi n° 09-08 relative à la protection des personnes physiques à l'égard du traitement des données à caractère personnel",
                "name_ar": "قانون رقم 09.08 يتعلق بحماية الأشخاص الذاتيين تجاه معالجة المعطيات ذات الطابع الشخصي"
            },
            "article_no": num,
            "is_public_order": True,
            "severity_default": "CRITICAL" if num in articles_critiques else "HIGH",
            "topic_tags": detecter_topics_09_08(txt_fr),
            "content": {
                "fr": {
                    "title": fr_data["titre"],
                    "full_text": txt_fr,
                    "clauses": [{"index": idx + 1, "text": c} for idx, c in enumerate(clauses_fr)]
                },
                "ar": {
                    "title": ar_data["titre"],
                    "full_text": txt_ar,
                    "full_text_normalized": normaliser_arabe(txt_ar),
                    "clauses": [{"index": idx + 1, "text": c} for idx, c in enumerate(clauses_ar)]
                }
            }
        }
        dataset.append(obj)
        
    print(f"✅ Loi 09-08 complétée : {len(dataset)} articles structurés.")
    return dataset


# =====================================================================
# EXTRACTION D.O.C (Dahir des Obligations et Contrats)
# =====================================================================

def extraire_doc(chemin_fr: str, chemin_ar: str) -> List[Dict[str, Any]]:
    print(f"\n🚀 [Pilier Civil] Extraction du D.O.C (Dahir des Obligations et Contrats)...")
    
    # 1. Parsing Français
    texte_fr = extraire_texte_pdf(chemin_fr, page_start=2)
    texte_fr = re.sub(r'-\s*\d+\s*-', '', texte_fr)
    # Supprimer les appels de notes de bas de page qui commencent par \n\d{1,3}- A comparer / Voir...
    texte_fr = re.sub(r'\n\s*\d{1,3}-\s+[A-Z].*?(?=(?:\n\s*Article|\Z))', '', texte_fr, flags=re.DOTALL)
    texte_fr = re.sub(r'\bArticle premier\b', 'Article 1', texte_fr, flags=re.IGNORECASE)
    
    splits_fr = re.split(r'(?:\n|\A)\s*(Article\s+\d+)\b', texte_fr)
    arts_fr = {}
    for i in range(1, len(splits_fr), 2):
        titre = splits_fr[i].strip()
        contenu = splits_fr[i+1].strip() if i+1 < len(splits_fr) else ""
        num = int(re.search(r'\d+', titre).group())
        if num > 1250:
            continue
        contenu = re.sub(r'\s+(?:LIVRE|Livre|TITRE|Titre|CHAPITRE|Chapitre|SOUS-SECTION|SECTION|Section)\s+[I|V|X|\d+].*$', '', contenu, flags=re.DOTALL).strip()
        # Ne garder que la version principale la plus longue si doublon de note
        if num not in arts_fr or len(contenu) > len(arts_fr[num]["contenu"]):
            arts_fr[num] = {
                "titre": f"Article {num}" if num != 1 else "Article premier",
                "contenu": contenu
            }
            
    # 2. Parsing Arabe
    texte_ar = extraire_texte_pdf(chemin_ar, page_start=4)
    texte_ar = re.sub(r'ـ+', '', texte_ar)
    texte_ar = re.sub(r'-\s*\d+\s*-', '', texte_ar)
    texte_ar = re.sub(r'\n\s*\d{1,3}-\s+قارن.*?(?=(?:\n\s*الفصل|\Z))', '', texte_ar, flags=re.DOTALL)
    
    splits_ar = re.split(r'(?:\n|\A)\s*(الفصل\s*(?:الأول|\d+))\b', texte_ar)
    arts_ar = {}
    for i in range(1, len(splits_ar), 2):
        titre = splits_ar[i].strip()
        contenu = splits_ar[i+1].strip() if i+1 < len(splits_ar) else ""
        if "الأول" in titre:
            num = 1
        else:
            m = re.search(r'\d+', titre)
            num = int(m.group()) if m else 0
        if num == 0 or num > 1250:
            continue
        contenu = re.sub(r'\s+(?:الكتاب|القسم|الباب|الفرع)\s+[الأول|الثاني|الثالث|\d+].*$', '', contenu, flags=re.DOTALL).strip()
        if num not in arts_ar or len(contenu) > len(arts_ar[num]["contenu"]):
            arts_ar[num] = {
                "titre": f"الفصل {num}" if num != 1 else "الفصل الأول",
                "contenu": contenu
            }
            
    print(f"  -> FR: {len(arts_fr)} articles extraits")
    print(f"  -> AR: {len(arts_ar)} articles extraits")
    
    articles_ordre_public = [2, 19, 21, 57, 59, 60, 62, 107, 108, 109, 230, 264]
    
    dataset = []
    all_nums = sorted(list(set(list(arts_fr.keys()) + list(arts_ar.keys()))))
    for num in all_nums:
        fr_data = arts_fr.get(num, {"titre": f"Article {num}", "contenu": ""})
        ar_data = arts_ar.get(num, {"titre": f"الفصل {num}", "contenu": ""})
        
        txt_fr = fr_data["contenu"]
        txt_ar = ar_data["contenu"]
        
        clauses_fr = [p.strip() for p in txt_fr.split('\n') if len(p.strip()) > 10]
        if not clauses_fr and txt_fr:
            clauses_fr = [s.strip() + "." for s in re.split(r'\.\s+', txt_fr) if len(s.strip()) > 10]
            
        clauses_ar = [p.strip() for p in txt_ar.split('\n') if len(p.strip()) > 10]
        if not clauses_ar and txt_ar:
            clauses_ar = [s.strip() + "." for s in re.split(r'\.\s+', txt_ar) if len(s.strip()) > 10]
            
        obj = {
            "canonical_id": f"MAR-CIV-DOC-ART-{str(num).zfill(4)}",
            "pillar": "droit_civil",
            "source_law": {
                "code": "doc_1913",
                "name_fr": "Dahir formant Code des Obligations et des Contrats (D.O.C)",
                "name_ar": "ظهير شريف بمثابة قانون الالتزامات والعقود"
            },
            "article_no": num,
            "is_public_order": num in articles_ordre_public,
            "severity_default": "CRITICAL" if num in [2, 59, 62, 230, 264] else "HIGH" if num in articles_ordre_public else "MEDIUM",
            "topic_tags": detecter_topics_doc(txt_fr),
            "content": {
                "fr": {
                    "title": fr_data["titre"],
                    "full_text": txt_fr,
                    "clauses": [{"index": idx + 1, "text": c} for idx, c in enumerate(clauses_fr)]
                },
                "ar": {
                    "title": ar_data["titre"],
                    "full_text": txt_ar,
                    "full_text_normalized": normaliser_arabe(txt_ar),
                    "clauses": [{"index": idx + 1, "text": c} for idx, c in enumerate(clauses_ar)]
                }
            }
        }
        dataset.append(obj)

    print(f"✅ D.O.C complété : {len(dataset)} articles structurés.")
    return dataset


if __name__ == "__main__":
    # 1. Extraction Loi 09-08
    pdf_09_08_fr = "data/raw/Loi-09-08-Fr.pdf"
    pdf_09_08_ar = "data/raw/Loi-09-08-Ar.pdf"
    if Path(pdf_09_08_fr).exists() and Path(pdf_09_08_ar).exists():
        dataset_num = extraire_loi_09_08(pdf_09_08_fr, pdf_09_08_ar)
        out_num = "data/legal_corpus_numerique_maroc.json"
        with open(out_num, "w", encoding="utf-8") as f:
            json.dump(dataset_num, f, ensure_ascii=False, indent=2)
        print(f"📁 Enregistré : {out_num}")

    # 2. Extraction DOC
    pdf_doc_fr = "data/raw/D.O.C_ar-MA (2).pdf"
    pdf_doc_ar = "data/raw/D.O.C_ar-MA (1).pdf"
    if Path(pdf_doc_fr).exists() and Path(pdf_doc_ar).exists():
        dataset_civ = extraire_doc(pdf_doc_fr, pdf_doc_ar)
        out_civ = "data/legal_corpus_civil_maroc.json"
        with open(out_civ, "w", encoding="utf-8") as f:
            json.dump(dataset_civ, f, ensure_ascii=False, indent=2)
        print(f"📁 Enregistré : {out_civ}")

    # 3. Génération du Corpus Consolidé Global (3 Piliers)
    corpus_global = []
    social_file = "data/legal_corpus_social_maroc.json"
    if Path(social_file).exists():
        with open(social_file, "r", encoding="utf-8") as f:
            social_data = json.load(f)
            corpus_global.extend(social_data)
            print(f"📊 Corpus Social : {len(social_data)} articles")

    if 'dataset_num' in locals():
        corpus_global.extend(dataset_num)
        print(f"📊 Corpus Numérique (Loi 09-08) : {len(dataset_num)} articles")

    if 'dataset_civ' in locals():
        corpus_global.extend(dataset_civ)
        print(f"📊 Corpus Civil (D.O.C) : {len(dataset_civ)} articles")

    out_global = "data/legal_corpus_global_maroc.json"
    with open(out_global, "w", encoding="utf-8") as f:
        json.dump(corpus_global, f, ensure_ascii=False, indent=2)
    print(f"\n🎉 BASE LÉGALE COMPLÈTE CRÉÉE : {len(corpus_global)} articles unifiés dans {out_global} !")

