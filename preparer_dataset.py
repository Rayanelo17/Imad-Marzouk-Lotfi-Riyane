import json
from docx import Document
import re

def word_to_json(chemin_word):
    doc = Document(chemin_word)
    dataset = []
    
    # On cherche les articles (ex: "Article 14 :")
    for para in doc.paragraphs:
        texte = para.text.strip()
        if texte.startswith("Article"):
            # Extraction du numéro d'article
            num_match = re.search(r"Article (\d+)", texte)
            if num_match:
                num = num_match.group(1)
                dataset.append({
                    "article_numero": int(num),
                    "contenu": texte,
                    "source": "SGG - Code du Travail"
                })
    
    # Sauvegarde en JSON
    with open("loi_travail_maroc.json", "w", encoding="utf-8") as f:
        json.dump(dataset, f, ensure_ascii=False, indent=4)

word_to_json("data/raw/code_travail_maroc.docx")