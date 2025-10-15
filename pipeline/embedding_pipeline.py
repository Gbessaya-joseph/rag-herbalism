"""
Fichier: pipeline/embedding_pipeline.py
Pipeline de génération et mise à jour des embeddings
"""

from typing import List, Optional, Dict
from loguru import logger
from tqdm import tqdm
import time

from database.supabase_client import DatabaseManager
from database.models import SectionPlante, Plante
from processing.embeddings_generator import EmbeddingGenerator
from processing.text_processor import TextProcessor
from config.settings import settings


class EmbeddingPipeline:
    """Pipeline de génération d'embeddings pour les sections"""
    
    def __init__(self, batch_size: int = 32):
        """
        Initialise le pipeline
        
        Args:
            batch_size: Taille des batches pour la génération
        """
        self.db = DatabaseManager()
        self.generator = EmbeddingGenerator()
        self.processor = TextProcessor()
        self.batch_size = batch_size
        
        logger.info("✅ Pipeline d'embeddings initialisé")
        
        # Vérifier la dimension du modèle
        model_info = self.generator.get_model_info()
        logger.info(f"📊 Modèle: {model_info['model_name']}")
        logger.info(f"📐 Dimension: {model_info['embedding_dimension']}")
    
    def _prepare_section_text(
        self, 
        section: SectionPlante, 
        plante: Optional[Plante] = None
    ) -> str:
        """
        Prépare le texte d'une section pour l'embedding
        
        Args:
            section: Section à traiter
            plante: Plante associée (pour contexte)
            
        Returns:
            Texte préparé
        """
        # Créer un contexte enrichi
        nom_plante = None
        if plante:
            nom_plante = f"{plante.nom_commun} ({plante.nom_scientifique})"
        
        context_text = self.processor.create_section_context(
            titre=section.titre,
            contenu=section.contenu,
            nom_plante=nom_plante
        )
        
        # Nettoyer et préparer
        prepared_text = self.processor.prepare_for_embedding(
            context_text
            # max_tokens utilise maintenant la configuration par défaut (2048)
        )
        
        return prepared_text
    
    def generate_embeddings_for_sections(
        self,
        sections: List[SectionPlante],
        plantes_dict: Optional[Dict[str, Plante]] = None
    ) -> List[List[float]]:
        """
        Génère les embeddings pour une liste de sections
        
        Args:
            sections: Liste de sections
            plantes_dict: Dictionnaire {plante_id: Plante} pour contexte
            
        Returns:
            Liste d'embeddings
        """
        logger.info(f"🔧 Préparation de {len(sections)} sections...")
        
        # Préparer les textes
        texts = []
        for section in sections:
            plante = None
            if plantes_dict and str(section.plante_id) in plantes_dict:
                plante = plantes_dict[str(section.plante_id)]
            
            text = self._prepare_section_text(section, plante)
            texts.append(text)
        
        logger.info(f"🧠 Génération des embeddings...")
        
        # Générer les embeddings en batch
        embeddings = self.generator.generate_embeddings_batch(
            texts,
            batch_size=self.batch_size,
            show_progress=True
        )
        
        return embeddings
    
    def update_section_embedding(
        self,
        section_id: str,
        embedding: List[float]
    ) -> bool:
        """
        Met à jour l'embedding d'une section dans Supabase
        
        Args:
            section_id: ID de la section
            embedding: Embedding à sauvegarder
            
        Returns:
            True si succès
        """
        try:
            self.db.client.table('sections_plantes')\
                .update({'embedding': embedding})\
                .eq('id', section_id)\
                .execute()
            return True
        except Exception as e:
            logger.error(f"❌ Erreur mise à jour embedding: {e}")
            return False
    
    def process_all_sections(
        self,
        skip_existing: bool = True,
        limit: Optional[int] = None
    ) -> Dict[str, int]:
        """
        Traite toutes les sections de la base
        
        Args:
            skip_existing: Ignorer les sections ayant déjà un embedding
            limit: Limiter le nombre de sections à traiter
            
        Returns:
            Statistiques de traitement
        """
        logger.info("🚀 Démarrage du pipeline d'embeddings")
        
        stats = {'success': 0, 'failed': 0, 'skipped': 0}
        
        # Récupérer toutes les sections
        try:
            query = self.db.client.table('sections_plantes').select("*")
            
            if skip_existing:
                query = query.is_('embedding', 'null')
            
            if limit:
                query = query.limit(limit)
            
            result = query.execute()
            sections_data = result.data
            
            if not sections_data:
                logger.warning("⚠️ Aucune section à traiter")
                return stats
            
            logger.info(f"📊 {len(sections_data)} sections à traiter")
            
            # Convertir en objets Section
            sections = [SectionPlante(**s) for s in sections_data]
            
            # Récupérer les plantes pour contexte
            logger.info("📥 Chargement des plantes pour contexte...")
            plantes = self.db.get_all_plantes()
            plantes_dict = {str(p.id): p for p in plantes}
            
            # Traiter par batches
            total_batches = (len(sections) + self.batch_size - 1) // self.batch_size
            
            for i in range(0, len(sections), self.batch_size):
                batch_num = i // self.batch_size + 1
                batch = sections[i:i + self.batch_size]
                
                logger.info(f"📦 Batch {batch_num}/{total_batches} ({len(batch)} sections)")
                
                try:
                    # Générer les embeddings
                    embeddings = self.generate_embeddings_for_sections(
                        batch,
                        plantes_dict
                    )
                    
                    # Mettre à jour chaque section
                    for section, embedding in zip(batch, embeddings):
                        success = self.update_section_embedding(
                            str(section.id),
                            embedding
                        )
                        
                        if success:
                            stats['success'] += 1
                        else:
                            stats['failed'] += 1
                    
                    logger.info(f"✅ Batch {batch_num} terminé")
                    
                    # Petite pause entre les batches
                    if i + self.batch_size < len(sections):
                        time.sleep(0.5)
                
                except Exception as e:
                    logger.error(f"❌ Erreur batch {batch_num}: {e}")
                    stats['failed'] += len(batch)
            
            # Résumé
            logger.info("=" * 60)
            logger.info("📊 RÉSUMÉ DE LA GÉNÉRATION D'EMBEDDINGS")
            logger.info("=" * 60)
            logger.info(f"✅ Succès: {stats['success']}")
            logger.info(f"❌ Échecs: {stats['failed']}")
            logger.info(f"📝 Total traité: {stats['success'] + stats['failed']}")
            
            return stats
            
        except Exception as e:
            logger.error(f"❌ Erreur globale: {e}")
            return stats
    
    def regenerate_embeddings_for_plante(
        self,
        nom_scientifique: str
    ) -> bool:
        """
        Régénère les embeddings pour toutes les sections d'une plante
        
        Args:
            nom_scientifique: Nom scientifique de la plante
            
        Returns:
            True si succès
        """
        logger.info(f"🔄 Régénération des embeddings pour: {nom_scientifique}")
        
        # Récupérer la plante
        plante = self.db.get_plante_by_nom_scientifique(nom_scientifique)
        if not plante:
            logger.error(f"❌ Plante non trouvée: {nom_scientifique}")
            return False
        
        # Récupérer les sections
        sections = self.db.get_sections_by_plante(plante.id)
        if not sections:
            logger.warning(f"⚠️ Aucune section pour: {nom_scientifique}")
            return False
        
        logger.info(f"📊 {len(sections)} sections à traiter")
        
        # Générer les embeddings
        plantes_dict = {str(plante.id): plante}
        embeddings = self.generate_embeddings_for_sections(sections, plantes_dict)
        
        # Mettre à jour
        success_count = 0
        for section, embedding in zip(sections, embeddings):
            if self.update_section_embedding(str(section.id), embedding):
                success_count += 1
        
        logger.info(f"✅ {success_count}/{len(sections)} embeddings mis à jour")
        return success_count == len(sections)
    
    def get_embedding_stats(self) -> Dict[str, int]:
        """Retourne les statistiques sur les embeddings"""
        try:
            # Total sections (nom de table corrigé)
            result = self.db.client.table('sections_plantes')\
                .select("*", count='exact')\
                .execute()
            total = result.count if result.count is not None else len(result.data or [])
            
            # Sections avec embedding
            result = self.db.client.table('sections_plantes')\
                .select("*", count='exact')\
                .not_.is_('embedding', 'null')\
                .execute()
            with_embedding = result.count if result.count is not None else len(result.data or [])
            
            # Sections sans embedding
            without_embedding = total - with_embedding
            
            return {
                'total': total,
                'with_embedding': with_embedding,
                'without_embedding': without_embedding,
                'percentage': round((with_embedding / total * 100) if total > 0 else 0, 2)
            }
        except Exception as e:
            logger.error(f"❌ Erreur stats: {e}")
            return {'total': 0, 'with_embedding': 0, 'without_embedding': 0, 'percentage': 0.0}


# Fonction helper
def generate_all_embeddings(skip_existing: bool = True, limit: Optional[int] = None):
    """
    Génère les embeddings pour toutes les sections
    
    Args:
        skip_existing: Ignorer les sections existantes
        limit: Limiter le nombre de sections
    """
    pipeline = EmbeddingPipeline(batch_size=32)
    return pipeline.process_all_sections(skip_existing=skip_existing, limit=limit)


# Test du pipeline
if __name__ == "__main__":
    from utils.logger import setup_logger
    
    setup_logger()
    
    logger.info("🧪 Test du pipeline d'embeddings")
    
    pipeline = EmbeddingPipeline(batch_size=16)
    
    # Afficher les stats
    stats = pipeline.get_embedding_stats()
    logger.info(f"📊 Stats actuelles: {stats}")
    
    # Traiter 10 sections pour test
    logger.info("\n🧪 Test sur 10 sections...")
    results = pipeline.process_all_sections(skip_existing=True, limit=10)
    
    logger.info(f"\n✅ Test terminé: {results}")