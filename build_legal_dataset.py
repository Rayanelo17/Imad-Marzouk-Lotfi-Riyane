import sys
import re
import json
from pathlib import Path
from typing import Dict, List, Any, Optional
import docx

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

def normaliser_arabe(texte: str) -> str:
    """Normalise l'arabe juridique pour la recherche lexicale et sémantique."""
    if not texte:
        return ""
    # Suppression du Tachkeel
    texte = re.sub(r'[\u064B-\u0652\u0670]', '', texte)
    # Suppression Tatweel
    texte = re.sub(r'ـ+', '', texte)
    # Normalisation Alif / Yaa / Ta Marbuta
    texte = re.sub(r'[إأآٱ]', 'ا', texte)
    texte = re.sub(r'ة', 'ه', texte)
    texte = re.sub(r'ى', 'ي', texte)
    return re.sub(r'\s+', ' ', texte).strip()

def detecter_topics(texte_fr: str) -> List[str]:
    """Extrait automatiquement des étiquettes thématiques pour le filtrage."""
    topics = []
    texte_lower = texte_fr.lower()
    
    regles = {
        "periode_essai": ["période d'essai", "essai"],
        "salaire_smig": ["salaire", "smig", "rémunération", "retenue sur salaire"],
        "rupture_licenciement": ["licenciement", "préavis", "rupture", "faute grave", "dommages-intérêts"],
        "duree_travail_conges": ["heures de travail", "repos hebdomadaire", "congé annuel", "heures supplémentaires"],
        "recrutement_contrat": ["contrat de travail", "cdi", "cdd", "embauche", "étranger"],
        "sante_securite": ["médecine du travail", "hygiène", "sécurité", "accident"],
        "representation_syndicat": ["délégués des salariés", "syndicat", "comité d'entreprise"]
    }
    
    for tag, mots_cles in regles.items():
        if any(mc in texte_lower for mc in mots_cles):
            topics.append(tag)
            
    return topics if topics else ["dispositions_generales"]

def nettoyer_bruit_sgg(texte: str) -> str:
    """Supprime les en-têtes SGG, numéros de pages intercalés et appels de notes."""
    # Supprime les numéros de page : "- 14 -"
    texte = re.sub(r'-\s*\d+\s*-', '', texte)
    # Supprime les mentions récurrentes
    texte = re.sub(r'CODE DU TRAVAIL\s+Version consolidée.*?- LOI N° 65\.99', '', texte, flags=re.IGNORECASE)
    # Supprime les notes de bas de page isolées (ex: "100 - Comparer avec...")
    texte = re.sub(r'\b\d{1,3}\s*-\s*[A-Z].*?(?=(?:Article|\Z))', '', texte, flags=re.DOTALL)
    return texte

def extraire_articles_docx(chemin_docx: str) -> List[Dict[str, Any]]:
    """
    Extrait l'ensemble des articles du Code du Travail marocain depuis le fichier Word officiel.
    """
    print(f"📖 Chargement de {chemin_docx}...")
    doc = docx.Document(chemin_docx)
    
    # Concaténation de tout le texte
    texte_brut = " ".join([p.text for p in doc.paragraphs if p.text.strip()])
    texte_propre = nettoyer_bruit_sgg(texte_brut)
    
    # Remplacer "Article premier" par "Article 1" pour unifier le regex
    texte_propre = re.sub(r'\bArticle\s+premier\b', 'Article 1', texte_propre, flags=re.IGNORECASE)
    
    # Pattern de découpage précis : "Article X" suivi d'un espace et d'un texte légal
    pattern = r'\b(Article\s+\d+)\b'
    
    splits = re.split(pattern, texte_propre)
    articles_dict = {}
    
    for i in range(1, len(splits), 2):
        titre = splits[i].strip()
        contenu = splits[i+1].strip() if (i+1) < len(splits) else ""
        
        num_match = re.search(r'\d+', titre)
        if not num_match:
            continue
        num_art = int(num_match.group())
        
        # Si l'article existe déjà (ex: citation d'article qui a matché), on vérifie la taille
        if num_art in articles_dict and len(articles_dict[num_art]["contenu"]) > len(contenu):
            continue
            
        articles_dict[num_art] = {
            "num": num_art,
            "titre_fr": f"Article {num_art}" if num_art != 1 else "Article premier",
            "titre_ar": f"المادة {num_art}" if num_art != 1 else "المادة الأولى",
            "contenu": contenu
        }

    dataset = []
    # Tri dans l'ordre croissant des articles de 1 à 589
    for num in sorted(articles_dict.keys()):
        item = articles_dict[num]
        texte_fr = item["contenu"].strip()
        
        # Nettoyage des titres structurels qui se trouvent collés en fin d'article
        pattern_chapeau = r'\s+(?:LIVRE|Livre|TITRE|Titre|CHAPITRE|Chapitre|SOUS-SECTION|Sous-section|SECTION|Section)\s+[I|V|X|\d+].*$'
        texte_fr = re.sub(pattern_chapeau, '', texte_fr, flags=re.DOTALL).strip()
        
        # Découpage par clauses/alinéas
        alinéas = [p.strip() for p in texte_fr.split('\n') if len(p.strip()) > 10]
        if not alinéas:
            # Si pas de saut de ligne, découper par phrases
            alinéas = [s.strip() + "." for s in re.split(r'\.\s+', texte_fr) if len(s.strip()) > 10]
            
        obj = {
            "canonical_id": f"MAR-SOC-L65-99-ART-{str(num).zfill(3)}",
            "pillar": "droit_social",
            "source_law": {
                "code": "loi_65_99",
                "name_fr": "Code du Travail (Loi n° 65-99)",
                "name_ar": "مدونة الشغل (قانون رقم 65-99)"
            },
            "article_no": num,
            "is_public_order": True,
            "severity_default": "CRITICAL" if num in [14, 35, 36, 41, 61, 62, 356] else "MEDIUM",
            "topic_tags": detecter_topics(texte_fr),
            "content": {
                "fr": {
                    "title": item["titre_fr"],
                    "full_text": texte_fr,
                    "clauses": [{"index": idx + 1, "text": c} for idx, c in enumerate(alinéas)]
                },
                "ar": {
                    "title": item["titre_ar"],
                    "full_text": "",
                    "full_text_normalized": ""
                }
            }
        }
        dataset.append(obj)
        
    return dataset

def extraire_articles_arabe_pdf(chemin_pdf: str) -> Dict[int, str]:
    """
    Extrait l'ensemble des articles en arabe depuis le PDF officiel SGG (code_travail_ar.pdf).
    """
    import pypdf
    print(f"📖 Chargement de la version arabe : {chemin_pdf}...")
    reader = pypdf.PdfReader(chemin_pdf)
    
    # Concaténation et suppression du Tatweel (kashida)
    full_text = "\n".join([page.extract_text() for page in reader.pages if page.extract_text()])
    full_text = re.sub(r'ـ+', '', full_text)
    
    # Pattern pour découper par 'المادة X' ou 'المادة الأولى'
    pattern = r'(?:\n|\A)\s*(المادة\s*(?:الأولى|\d+))\s*\n'
    splits = re.split(pattern, full_text)
    
    ar_articles: Dict[int, str] = {}
    
    for i in range(1, len(splits), 2):
        titre = splits[i].strip()
        contenu = splits[i+1].strip() if (i+1) < len(splits) else ""
        
        # Nettoyage des titres hiérarchiques arabes collés en fin d'article
        # (ex: الكتاب الأول, القسم الأول, الباب الأول)
        pattern_chapeau_ar = r'\s+(?:الكتاب|القسم|الباب|الفرع)\s+[الأول|الثاني|الثالث|\d+].*$'
        contenu = re.sub(pattern_chapeau_ar, '', contenu, flags=re.DOTALL).strip()
        
        # Numéro de l'article
        if "الأولى" in titre:
            num = 1
        else:
            num_match = re.search(r'\d+', titre)
            num = int(num_match.group()) if num_match else 0
            
        if num > 0:
            # Conserver la version la plus complète si doublon
            if num not in ar_articles or len(contenu) > len(ar_articles[num]):
                ar_articles[num] = contenu
                
    # Cas de l'article 135 où 'المادة' a été omise dans l'édition SGG
    if 135 not in ar_articles:
        m135 = re.search(r'135135\s*\n\s*(.*?)(?=\n\s*المادة\s*136)', full_text, flags=re.DOTALL)
        if m135:
            ar_articles[135] = m135.group(1).strip()
            
    print(f"✅ {len(ar_articles)} articles extraits en arabe.")
    return ar_articles

def fusionner_version_arabe(dataset: List[Dict[str, Any]], chemin_source_arabe: Optional[str] = None):
    """
    Injecte les textes en arabe officiel extrait du PDF et calcule la version normalisée.
    """
    ar_dict = {}
    if chemin_source_arabe and Path(chemin_source_arabe).exists():
        ar_dict = extraire_articles_arabe_pdf(chemin_source_arabe)
        
    articles_alignes = 0
    for doc in dataset:
        num = doc["article_no"]
        texte_ar = ar_dict.get(num, "").strip()
        
        if texte_ar:
            articles_alignes += 1
            doc["content"]["ar"]["full_text"] = texte_ar
            doc["content"]["ar"]["full_text_normalized"] = normaliser_arabe(texte_ar)
            
            # Découpage des clauses arabes
            clauses_ar = [p.strip() for p in texte_ar.split('\n') if len(p.strip()) > 10]
            if not clauses_ar:
                clauses_ar = [s.strip() + "." for s in re.split(r'\.\s+', texte_ar) if len(s.strip()) > 10]
            doc["content"]["ar"]["clauses"] = [{"index": idx + 1, "text": c} for idx, c in enumerate(clauses_ar)]
        else:
            doc["content"]["ar"]["clauses"] = []
            
    pct = (articles_alignes / len(dataset) * 100) if dataset else 0
    print(f"🎯 Parité bilingue : {articles_alignes}/{len(dataset)} articles alignés ({pct:.1f}%).")

if __name__ == "__main__":
    fichier_docx = "data/raw/code_travail_maroc.docx"
    fichier_pdf_ar = "data/raw/code_travail_ar.pdf"
    
    if Path(fichier_docx).exists():
        dataset = extraire_articles_docx(fichier_docx)
        fusionner_version_arabe(dataset, chemin_source_arabe=fichier_pdf_ar)
        
        output_path = "data/legal_corpus_social_maroc.json"
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(dataset, f, ensure_ascii=False, indent=2)
            
        print(f"\n✅ Extraction bilingue terminée avec succès !")
        print(f"📊 Total articles : {len(dataset)}")
        print(f"📁 Fichier généré : {output_path}")
        
        # Test sur l'Article 14 bilingue
        for art in dataset:
            if art["article_no"] == 14:
                print(f"\n--- {art['content']['fr']['title']} / {art['content']['ar']['title']} ({art['canonical_id']}) ---")
                print(f"Topics: {art['topic_tags']}")
                print(f"Texte FR: {art['content']['fr']['full_text'][:120]}...")
                print(f"Texte AR: {art['content']['ar']['full_text'][:120]}...")
                print(f"Texte AR Normalisé: {art['content']['ar']['full_text_normalized'][:120]}...")
    else:
        print(f"❌ Fichier source introuvable : {fichier_docx}")
