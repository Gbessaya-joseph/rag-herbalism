"""
Fichier: processing/embeddings_generator.py
Génération d'embeddings avec Sentence Transformers
"""

from sentence_transformers import SentenceTransformer
from typing import List, Union, Optional
import numpy as np
from loguru import logger
import torch
from pathlib import Path

from config.settings import settings


class EmbeddingGenerator:
    """
    Génère des embeddings avec des modèles open-source multilingues
    Modèles recommandés pour le français :
    - 'paraphrase-multilingual-MiniLM-L12-v2' (384 dim) - Rapide et efficace
    - 'distiluse-base-multilingual-cased-v2' (512 dim) - Plus précis
    """
    
    _instance = None
    
    def __new__(cls, model_name: Optional[str] = None):
        """Singleton pour éviter de recharger le modèle"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self, model_name: Optional[str] = None):
        """
        Initialise le générateur d'embeddings
        
        Args:
            model_name: Nom du modèle Sentence Transformers
        """
        if self._initialized:
            return
        
        self.model_name = model_name or settings.EMBEDDING_MODEL
        self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        
        logger.info(f"🔧 Chargement du modèle: {self.model_name}")
        logger.info(f"💻 Device: {self.device}")
        
        try:
            # Créer le dossier cache si nécessaire
            cache_folder = Path.home() / '.cache' / 'sentence_transformers'
            cache_folder.mkdir(parents=True, exist_ok=True)
            
            self.model = SentenceTransformer(
                self.model_name, 
                device=self.device,
                cache_folder=str(cache_folder)
            )
            self.embedding_dim = self.model.get_sentence_embedding_dimension()
            
            logger.info(f"✅ Modèle chargé - Dimensions: {self.embedding_dim}")
            self._initialized = True
            
        except Exception as e:
            logger.error(f"❌ Erreur chargement modèle: {e}")
            raise
    
    def generate_embedding(self, text: str) -> List[float]:
        """
        Génère un embedding pour un texte unique
        
        Args:
            text: Texte à encoder
            
        Returns:
            Liste de floats représentant l'embedding
        """
        try:
            # Nettoyage basique
            text = text.strip()
            if not text:
                logger.warning("⚠️ Texte vide, retour embedding zéro")
                return [0.0] * self.embedding_dim
            
            # Génération de l'embedding
            embedding = self.model.encode(
                text,
                convert_to_numpy=True,
                show_progress_bar=False,
                normalize_embeddings=True,  # Normalisation pour cosine similarity
                batch_size=1
            )
            
            return embedding.tolist()
            
        except Exception as e:
            logger.error(f"❌ Erreur génération embedding: {e}")
            raise
    
    def generate_embeddings_batch(
        self, 
        texts: List[str], 
        batch_size: int = 32,
        show_progress: bool = True
    ) -> List[List[float]]:
        """
        Génère des embeddings pour plusieurs textes (plus rapide)
        
        Args:
            texts: Liste de textes
            batch_size: Taille des batches
            show_progress: Afficher la barre de progression
            
        Returns:
            Liste d'embeddings
        """
        try:
            if not texts:
                return []
            
            # Nettoyage
            texts = [t.strip() if t else "" for t in texts]
            
            # Remplacer les textes vides par un espace
            texts = [t if t else " " for t in texts]
            
            # Génération batch
            embeddings = self.model.encode(
                texts,
                batch_size=batch_size,
                convert_to_numpy=True,
                show_progress_bar=show_progress,
                normalize_embeddings=True
            )
            
            logger.info(f"✅ {len(texts)} embeddings générés")
            return embeddings.tolist()
            
        except Exception as e:
            logger.error(f"❌ Erreur génération batch: {e}")
            raise
    
    def similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """
        Calcule la similarité cosinus entre deux embeddings
        
        Args:
            embedding1, embedding2: Embeddings à comparer
            
        Returns:
            Score de similarité [0, 1]
        """
        emb1 = np.array(embedding1)
        emb2 = np.array(embedding2)
        
        # Cosine similarity
        similarity = np.dot(emb1, emb2) / (np.linalg.norm(emb1) * np.linalg.norm(emb2))
        return float(similarity)
    
    def find_most_similar(
        self, 
        query_embedding: List[float], 
        candidate_embeddings: List[List[float]], 
        top_k: int = 5
    ) -> List[tuple]:
        """
        Trouve les K embeddings les plus similaires
        
        Args:
            query_embedding: Embedding de la requête
            candidate_embeddings: Liste d'embeddings candidats
            top_k: Nombre de résultats à retourner
            
        Returns:
            Liste de tuples (index, score de similarité)
        """
        query = np.array(query_embedding)
        candidates = np.array(candidate_embeddings)
        
        # Calcul de similarité vectorisé
        similarities = np.dot(candidates, query) / (
            np.linalg.norm(candidates, axis=1) * np.linalg.norm(query)
        )
        
        # Top K indices
        top_indices = np.argsort(similarities)[::-1][:top_k]
        
        results = [(int(idx), float(similarities[idx])) for idx in top_indices]
        return results
    
    def get_model_info(self) -> dict:
        """Retourne les informations sur le modèle"""
        return {
            'model_name': self.model_name,
            'embedding_dimension': self.embedding_dim,
            'device': self.device,
            'max_seq_length': self.model.max_seq_length
        }


# Exemple d'utilisation
if __name__ == "__main__":
    from utils.logger import setup_logger
    
    setup_logger()
    
    logger.info("🧪 Test du générateur d'embeddings")
    
    # Initialiser le générateur
    generator = EmbeddingGenerator()
    
    # Info sur le modèle
    info = generator.get_model_info()
    logger.info(f"📊 Info modèle: {info}")
    
    # Test sur un texte simple
    test_text = """
    L'ail est une plante utilisée depuis l'Antiquité pour ses propriétés 
    médicinales. Il est reconnu pour ses effets bénéfiques sur le système 
    cardiovasculaire et ses propriétés antibactériennes.
    """
    
    # Générer embedding
    embedding = generator.generate_embedding(test_text)
    logger.info(f"✅ Embedding généré: {len(embedding)} dimensions")
    logger.info(f"Premiers 5 valeurs: {embedding[:5]}")
    
    # Test batch
    texts = [
        "L'ail améliore la circulation sanguine",
        "Le thym a des propriétés antiseptiques",
        "La camomille aide à la relaxation"
    ]
    
    embeddings = generator.generate_embeddings_batch(texts, show_progress=False)
    logger.info(f"\n✅ {len(embeddings)} embeddings générés en batch")
    
    # Test de similarité
    sim_ail_thym = generator.similarity(embeddings[0], embeddings[1])
    sim_ail_camomille = generator.similarity(embeddings[0], embeddings[2])
    
    logger.info(f"\n📊 Similarités:")
    logger.info(f"  Ail ↔ Thym: {sim_ail_thym:.3f}")
    logger.info(f"  Ail ↔ Camomille: {sim_ail_camomille:.3f}")