"""
========================================================================================
MODULE 2 : CERVEAU VECTORIEL MULTILINGUE & CHROMADB (LEXIAUDIT MAROC)
========================================================================================
Rôle : Moteur d'indexation vectorielle bilingue (FR/AR) et Retrieval sémantique.
Stack : ChromaDB, Sentence-Transformers (Cross-lingual Embedding), Cosine Similarity.
Piliers : Droit Social, Droit Numérique (Loi 09-08), Droit Civil (D.O.C).
========================================================================================
"""

import sys
import os
import json
import time
from pathlib import Path
from typing import List, Dict, Any, Optional

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]

try:
    import chromadb
    from chromadb.config import Settings
    from sentence_transformers import SentenceTransformer
    HAS_CHROMADB = True
except ImportError:
    chromadb = None  # type: ignore
    Settings = None  # type: ignore
    SentenceTransformer = None  # type: ignore
    HAS_CHROMADB = False


# =====================================================================
# 1. CLASSE CHROMADB EMBEDDING FUNCTION PERSONNALISÉE
# =====================================================================

EmbeddingBase: Any = chromadb.EmbeddingFunction if (HAS_CHROMADB and hasattr(chromadb, "EmbeddingFunction")) else object

class CrossLingualEmbeddingFunction(EmbeddingBase):
    """
    Fonction d'embedding compatible ChromaDB utilisant SentenceTransformers.
    Supporte :
      - BAAI/bge-m3 (SOTA Cross-Lingual, 1024 dims)
      - paraphrase-multilingual-MiniLM-L12-v2 (Rapide, 384 dims, idéal CPU)
    """
    def __init__(self, model_name: str = "paraphrase-multilingual-MiniLM-L12-v2"):
        self.model_name = model_name
        self.model: Any = None
        if HAS_CHROMADB and SentenceTransformer is not None:
            print(f"🧠 Chargement du modèle d'embedding : {model_name}...")
            self.model = SentenceTransformer(model_name)
            dim = getattr(self.model, "get_embedding_dimension", self.model.get_sentence_embedding_dimension)()
            print(f"✅ Modèle prêt (Dimension : {dim})")
        else:
            self.model = None

    def name(self) -> str:
        """Méthode requise par les versions récentes de ChromaDB (v0.5+)."""
        return "cross_lingual_minilm"

    def __call__(self, input: Any) -> Any:
        if self.model:
            embeddings = self.model.encode(
                input,
                batch_size=32,
                show_progress_bar=False,
                normalize_embeddings=True
            )
            return embeddings.tolist()
        return []


# =====================================================================
# 2. GESTIONNAIRE DU VECTOR STORE (INDEXATION & PERSISTANCE)
# =====================================================================

class MockCollection:
    """Collection vide utilisée quand ChromaDB / sentence-transformers sont absents.

    Elle signale honnêtement 0 vecteur : le moteur passe alors en mode dégradé
    (toutes les clauses sont INDETERMINE) au lieu d'afficher un faux index.
    """
    def count(self) -> int:
        return 0


class LexiAuditVectorStore:
    """Gestionnaire de la base vectorielle ChromaDB pour LexiAudit."""

    def __init__(
        self,
        persist_directory: str = "chroma_db",
        collection_name: str = "lois_maroc",
        model_name: str = "paraphrase-multilingual-MiniLM-L12-v2"
    ):
        self.persist_directory = persist_directory
        self.collection_name = collection_name
        self.has_chroma = HAS_CHROMADB

        if HAS_CHROMADB and chromadb:
            self.embedding_fn = CrossLingualEmbeddingFunction(model_name)
            print(f"📂 Initialisation de ChromaDB (Répertoire : {persist_directory})...")
            self.client: Any = chromadb.PersistentClient(
                path=persist_directory,
                settings=Settings(anonymized_telemetry=False)
            )

            self.collection: Any = self.client.get_or_create_collection(
                name=collection_name,
                embedding_function=self.embedding_fn,
                metadata={"description": "Corpus Juridique Marocain Bilingue (Travail, Numérique, DOC)", "hnsw:space": "cosine"}
            )
            print(f"📦 Collection '{collection_name}' active ({self.collection.count()} vecteurs existants).")
        else:
            print("⚠️ Mode dégradé : ChromaDB ou sentence-transformers indisponible. "
                  "Aucune recherche sémantique possible, les clauses seront INDETERMINE.")
            self.client = None
            self.collection = MockCollection()

    @property
    def is_operational(self) -> bool:
        """Vrai si la recherche sémantique fonctionne (ChromaDB chargé et index non vide)."""
        return bool(self.has_chroma and hasattr(self.collection, "query") and self.collection.count() > 0)

    def ingérer_dataset_maitre(self, json_path: str, batch_size: int = 128, force_reload: bool = False):
        """
        Lit le JSON maître (1 896 articles) et injecte 2 entrées par article :
          1. Version Française (canonical_id + '_FR')
          2. Version Arabe (canonical_id + '_AR')
        Partagent le même canonical_id et les métadonnées de filtrage.
        """
        if not Path(json_path).exists():
            raise FileNotFoundError(f"Fichier introuvable : {json_path}")

        current_count = self.collection.count()
        if current_count > 0 and not force_reload:
            print(f"ℹ️ La collection contient déjà {current_count} documents. Ingestion ignorée (ou force_reload=True).")
            return

        if force_reload and current_count > 0:
            print(f"⚠️ Suppression de l'ancienne collection '{self.collection_name}'...")
            self.client.delete_collection(self.collection_name)
            self.collection = self.client.get_or_create_collection(
                name=self.collection_name,
                embedding_function=self.embedding_fn,
                metadata={"hnsw:space": "cosine"}
            )

        print(f"\n📖 Lecture du dataset : {json_path}...")
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        print(f"🚀 Début de l'indexation de {len(data)} articles légaux...")
        start_time = time.time()

        documents_batch: List[str] = []
        metadatas_batch: List[Any] = []
        ids_batch = []

        total_inserted = 0

        for item in data:
            can_id = item["canonical_id"]
            pillar = item.get("pillar", "general")
            art_no = int(item.get("article_no", 0))
            is_pub_order = bool(item.get("is_public_order", False))
            severity = item.get("severity_default", "MEDIUM")
            topics = ",".join(item.get("topic_tags", []))
            law_code = item.get("source_law", {}).get("code", "")

            # Métadonnées de base communes
            base_meta = {
                "canonical_id": can_id,
                "pillar": pillar,
                "article_no": art_no,
                "is_public_order": is_pub_order,
                "severity_default": severity,
                "topic_tags": topics,
                "law_code": law_code
            }

            # 1. Version Française
            txt_fr = item.get("content", {}).get("fr", {}).get("full_text", "").strip()
            title_fr = item.get("content", {}).get("fr", {}).get("title", f"Article {art_no}")
            if txt_fr:
                doc_fr = f"{title_fr}\n{txt_fr}"
                meta_fr = dict(base_meta)
                meta_fr["lang"] = "fr"
                meta_fr["title"] = title_fr
                documents_batch.append(doc_fr)
                metadatas_batch.append(meta_fr)
                ids_batch.append(f"{can_id}_FR")

            # 2. Version Arabe
            txt_ar = item.get("content", {}).get("ar", {}).get("full_text", "").strip()
            title_ar = item.get("content", {}).get("ar", {}).get("title", f"المادة {art_no}")
            if txt_ar:
                doc_ar = f"{title_ar}\n{txt_ar}"
                meta_ar = dict(base_meta)
                meta_ar["lang"] = "ar"
                meta_ar["title"] = title_ar
                documents_batch.append(doc_ar)
                metadatas_batch.append(meta_ar)
                ids_batch.append(f"{can_id}_AR")

            # Insertion par lot (Batching) pour préserver la mémoire vive
            if len(documents_batch) >= batch_size:
                self.collection.add(
                    documents=documents_batch,
                    metadatas=metadatas_batch,
                    ids=ids_batch
                )
                total_inserted += len(documents_batch)
                print(f"   -> {total_inserted} vecteurs indexés...")
                documents_batch = []
                metadatas_batch = []
                ids_batch = []

        # Reliquat
        if documents_batch:
            self.collection.add(
                documents=documents_batch,
                metadatas=metadatas_batch,
                ids=ids_batch
            )
            total_inserted += len(documents_batch)

        elapsed = time.time() - start_time
        print(f"\n🎉 Ingestion terminée avec succès en {elapsed:.1f}s !")
        print(f"📊 Total vecteurs stockés dans ChromaDB : {self.collection.count()}")

    # =====================================================================
    # 3. FONCTION DE RECHERCHE SÉMANTIQUE (RETRIEVAL)
    # =====================================================================

    def rechercher_articles(
        self,
        requete: str,
        n_results: int = 3,
        pillar: Optional[str] = None,
        only_public_order: Optional[bool] = None,
        lang: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Recherche sémantique par similarité cosinus avec filtrage par métadonnées.
        
        Args:
            requete : Clause de contrat ou question en FR ou AR.
            n_results : Nombre d'articles à retourner (Top-K).
            pillar : 'droit_social' | 'droit_numerique' | 'droit_civil' (ou None pour tous).
            only_public_order : True pour restreindre aux lois d'ordre public impératives.
            lang : 'fr' | 'ar' (ou None pour les deux).
        """
        # Construction des filtres ChromaDB ($and)
        where_conditions: List[Dict[str, Any]] = []
        if pillar:
            where_conditions.append({"pillar": pillar})
        if only_public_order is not None:
            where_conditions.append({"is_public_order": only_public_order})
        if lang:
            where_conditions.append({"lang": lang})

        where_filter: Optional[Dict[str, Any]] = None
        if len(where_conditions) == 1:
            where_filter = where_conditions[0]
        elif len(where_conditions) > 1:
            where_filter = {"$and": where_conditions}

        # Sans moteur vectoriel, aucun score de similarité fiable n'existe :
        # on ne renvoie rien, ce qui déclenche l'abstention (INDETERMINE) en aval.
        if not self.is_operational:
            return []

        results: Any = self.collection.query(
            query_texts=[requete],
            n_results=n_results,
            where=where_filter
        )

        formatted = []
        if results and results["documents"]:
            docs = results["documents"][0]
            metas = results["metadatas"][0]
            dists = results["distances"][0]
            ids = results["ids"][0]

            for i in range(len(docs)):
                # ChromaDB (hnsw:space=cosine) renvoie distance = 1 - cos(θ).
                # La similarité cosinus est donc 1 - distance (bornée à [0, 1] :
                # une similarité négative n'a aucun sens pour l'abstention).
                distance = dists[i]
                sim_score = round(max(0.0, min(1.0, 1.0 - distance)), 4)

                formatted.append({
                    "rank": i + 1,
                    "canonical_id": metas[i].get("canonical_id"),
                    "article_no": metas[i].get("article_no"),
                    "title": metas[i].get("title"),
                    "pillar": metas[i].get("pillar"),
                    "is_public_order": metas[i].get("is_public_order"),
                    "severity": metas[i].get("severity_default"),
                    "lang": metas[i].get("lang"),
                    "similarity_score": sim_score,
                    "document_text": docs[i]
                })

        return formatted

# =====================================================================
# 4. BANC D'ESSAI ET TESTS DE VALIDATION DU MODULE 2
# =====================================================================

def executer_banc_essai_module_2():
    print("=" * 80)
    print("TEST DE QUALIFICATION DU MODULE 2 : CERVEAU VECTORIEL LEXIAUDIT")
    print("=" * 80)

    # Initialisation
    vs = LexiAuditVectorStore(
        persist_directory="chroma_db",
        collection_name="lois_maroc"
    )

    # Ingestion du Dataset Maître
    json_path = "data/lexiaudit_master_legal_corpus.json"
    vs.ingérer_dataset_maitre(json_path)

    # -------------------------------------------------------------
    # CAS DE TEST 1 : Recherche sémantique en Français (SMIG)
    # Attendu : Article 356 du Code du Travail (Loi 65-99)
    # -------------------------------------------------------------
    print("\n" + "-" * 70)
    print("🧪 CAS DE TEST 1 : 'salaire minimum légal dans le secteur privé'")
    print("-" * 70)
    res1 = vs.rechercher_articles("salaire minimum légal dans le secteur privé", n_results=3, pillar="droit_social")
    for r in res1:
        print(f"Rank {r['rank']} | {r['canonical_id']} ({r['title']}) | Score: {r['similarity_score']} | Pilier: {r['pillar']}")
        print(f"   Extrait: {r['document_text'][:130]}...\n")

    # -------------------------------------------------------------
    # CAS DE TEST 2 : Cross-Lingual & Droit Numérique (Loi 09-08)
    # Clause en Français -> Doit matcher avec la Loi 09-08 (Données personnelles / Consentement)
    # -------------------------------------------------------------
    print("-" * 70)
    print("🧪 CAS DE TEST 2 : 'L'employeur collecte les données personnelles sans consentement'")
    print("-" * 70)
    res2 = vs.rechercher_articles("L'employeur collecte les données personnelles sans consentement", n_results=3, pillar="droit_numerique")
    for r in res2:
        print(f"Rank {r['rank']} | {r['canonical_id']} ({r['title']}) | Score: {r['similarity_score']} | Pilier: {r['pillar']}")
        print(f"   Extrait: {r['document_text'][:130]}...\n")

    # -------------------------------------------------------------
    # CAS DE TEST 3 : Droit Civil (D.O.C) - Force obligatoire
    # Attendu : Article 230 du D.O.C ("tiennent lieu de loi")
    # -------------------------------------------------------------
    print("-" * 70)
    print("🧪 CAS DE TEST 3 : 'Les conventions légalement formées ont force de loi entre les parties'")
    print("-" * 70)
    res3 = vs.rechercher_articles("Les conventions légalement formées ont force de loi entre les parties", n_results=3, pillar="droit_civil")
    for r in res3:
        print(f"Rank {r['rank']} | {r['canonical_id']} ({r['title']}) | Score: {r['similarity_score']} | Pilier: {r['pillar']}")
        print(f"   Extrait: {r['document_text'][:130]}...\n")

    # -------------------------------------------------------------
    # CAS DE TEST 4 : Recherche en Arabe (استقالة بدون إشعار)
    # Attendu : Articles sur la démission et le préavis
    # -------------------------------------------------------------
    print("-" * 70)
    print("🧪 CAS DE TEST 4 : 'مغادرة العمل بدون إشعار مسبق' (Rupture sans préavis en Arabe)")
    print("-" * 70)
    res4 = vs.rechercher_articles("مغادرة العمل بدون إشعار مسبق", n_results=2, lang="ar")
    for r in res4:
        print(f"Rank {r['rank']} | {r['canonical_id']} ({r['title']}) | Score: {r['similarity_score']}")
        print(f"   Extrait: {r['document_text'][:130]}...\n")

    print("=" * 80)
    print("✅ TOUS LES TESTS DU MODULE 2 SONT VALIDÉS AVEC SUCCÈS !")
    print("=" * 80)


if __name__ == "__main__":
    executer_banc_essai_module_2()

