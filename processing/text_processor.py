"""
Fichier: processing/text_processor.py
Prétraitement et nettoyage du texte pour les embeddings
"""

import re
from typing import List, Optional
from loguru import logger
from config.settings import settings


class TextProcessor:
    """Classe pour le prétraitement du texte"""
    
    @staticmethod
    def clean_text(text: str) -> str:
        """
        Nettoie le texte pour améliorer la qualité des embeddings
        
        Args:
            text: Texte à nettoyer
            
        Returns:
            Texte nettoyé
        """
        if not text:
            return ""
        
        # Supprimer les espaces multiples
        text = re.sub(r'\s+', ' ', text)
        
        # Supprimer les espaces en début et fin
        text = text.strip()
        
        # Remplacer les sauts de ligne multiples par un seul
        text = re.sub(r'\n\s*\n+', '\n\n', text)
        
        return text
    
    @staticmethod
    def truncate_text(text: str, max_tokens: Optional[int] = None) -> str:
        """
        Tronque le texte si trop long (approximation avec mots)
        
        Args:
            text: Texte à tronquer
            max_tokens: Nombre maximum de tokens (approximé en mots). Si None, utilise la config
            
        Returns:
            Texte tronqué
        """
        if max_tokens is None:
            max_tokens = settings.MAX_EMBEDDING_TOKENS
        
        # Approximation: 1 token ≈ 0.75 mots en français
        max_words = int(max_tokens * 0.75)
        
        words = text.split()
        if len(words) <= max_words:
            return text
        
        # Tronquer et ajouter ...
        truncated = ' '.join(words[:max_words])
        logger.warning(f"⚠️ Texte tronqué: {len(words)} mots → {max_words} mots (limite: {max_tokens} tokens)")
        return truncated + "..."
    
    @staticmethod
    def prepare_for_embedding(text: str, max_tokens: Optional[int] = None) -> str:
        """
        Prépare le texte pour la génération d'embeddings
        
        Args:
            text: Texte source
            max_tokens: Limite de tokens (si None, utilise la config)
            
        Returns:
            Texte préparé
        """
        # Nettoyer
        text = TextProcessor.clean_text(text)
        
        # Tronquer si nécessaire
        text = TextProcessor.truncate_text(text, max_tokens)
        
        return text
    
    @staticmethod
    def chunk_text(
        text: str, 
        chunk_size: int = 1000, 
        overlap: int = 200
    ) -> List[str]:
        """
        Découpe un texte long en chunks avec chevauchement
        
        Args:
            text: Texte à découper
            chunk_size: Taille des chunks en caractères
            overlap: Chevauchement entre chunks
            
        Returns:
            Liste de chunks
        """
        if len(text) <= chunk_size:
            return [text]
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            
            # Si on n'est pas à la fin, chercher un bon point de coupure
            if end < len(text):
                # Chercher le dernier point, point d'exclamation ou nouvelle ligne
                cut_point = max(
                    text.rfind('.', start, end),
                    text.rfind('!', start, end),
                    text.rfind('?', start, end),
                    text.rfind('\n', start, end)
                )
                
                if cut_point > start:
                    end = cut_point + 1
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            # Avancer avec chevauchement
            start = end - overlap if end < len(text) else end
        
        logger.debug(f"📄 Texte découpé en {len(chunks)} chunks")
        return chunks
    
    @staticmethod
    def create_section_context(
        titre: str, 
        contenu: str, 
        nom_plante: Optional[str] = None
    ) -> str:
        """
        Crée un contexte enrichi pour l'embedding d'une section
        
        Args:
            titre: Titre de la section
            contenu: Contenu de la section
            nom_plante: Nom de la plante (optionnel)
            
        Returns:
            Texte contextualisé
        """
        parts = []
        
        if nom_plante:
            parts.append(f"Plante: {nom_plante}")
        
        parts.append(f"Section: {titre}")
        parts.append(contenu)
        
        return "\n".join(parts)
    
    @staticmethod
    def estimate_tokens(text: str) -> int:
        """
        Estime le nombre de tokens dans un texte
        
        Args:
            text: Texte à analyser
            
        Returns:
            Nombre estimé de tokens
        """
        # Approximation simple: nombre de mots / 0.75
        words = len(text.split())
        tokens = int(words / 0.75)
        return tokens


# Tests unitaires
if __name__ == "__main__":
    processor = TextProcessor()
    
    # Test nettoyage
    text = "  Ceci   est  un   texte    avec\n\n\n\ndes espaces  "
    cleaned = processor.clean_text(text)
    print(f"Original: '{text}'")
    print(f"Nettoyé: '{cleaned}'")
    
    # Test chunking
    long_text = "Lorem ipsum. " * 200
    chunks = processor.chunk_text(long_text, chunk_size=100, overlap=20)
    print(f"\nTexte de {len(long_text)} caractères → {len(chunks)} chunks")
    
    # Test contexte
    context = processor.create_section_context(
        titre="Efficacité pour l'ail",
        contenu="L'ail est efficace pour...",
        nom_plante="Ail (Allium sativum)"
    )
    print(f"\nContexte créé:\n{context}")