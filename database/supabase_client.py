"""
Fichier: database/supabase_client.py
Client et gestionnaire pour Supabase
"""

from supabase import create_client, Client
from loguru import logger
from typing import Optional, List, Dict, Any
from uuid import UUID

from config.settings import settings
from database.models import (
    Plante, SectionPlante, Source, PlanteComplete,
    DocumentPDF, ChunkPDF, ResultatRecherche
)


class SupabaseClient:
    """Client singleton pour Supabase"""
    
    _instance = None
    _client: Client = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialize()
        return cls._instance
    
    def _initialize(self):
        """Initialise la connexion Supabase"""
        if not settings.SUPABASE_URL or not settings.SUPABASE_KEY:
            raise ValueError(
                "SUPABASE_URL et SUPABASE_KEY doivent être définis dans .env"
            )
        
        try:
            # Créer le client avec les paramètres de base uniquement
            self._client = create_client(
                supabase_url=settings.SUPABASE_URL,
                supabase_key=settings.SUPABASE_KEY
            )
            logger.info("✅ Connexion Supabase établie")
        except Exception as e:
            logger.error(f"❌ Erreur connexion Supabase: {e}")
            raise
    
    @property
    def client(self) -> Client:
        """Retourne le client Supabase"""
        return self._client
    
    def test_connection(self) -> bool:
        """Test la connexion à Supabase"""
        try:
            result = self._client.table('sources').select("count").execute()
            logger.info("✅ Test de connexion réussi")
            return True
        except Exception as e:
            logger.error(f"❌ Test de connexion échoué: {e}")
            return False


class DatabaseManager:
    """Gère les opérations sur la base de données"""
    
    def __init__(self):
        self.supabase = SupabaseClient()
        self.client = self.supabase.client
    
    # ===== SOURCES =====
    
    def get_source_by_nom(self, nom: str) -> Optional[Source]:
        """Récupère une source par son nom"""
        try:
            result = self.client.table('sources')\
                .select("*")\
                .eq('nom', nom)\
                .execute()
            
            if result.data:
                return Source(**result.data[0])
            return None
        except Exception as e:
            logger.error(f"❌ Erreur récupération source: {e}")
            return None
    
    def create_source(self, source: Source) -> Optional[Source]:
        """Crée une nouvelle source"""
        try:
            data = source.model_dump(exclude={'id', 'created_at'}, exclude_none=True)
            result = self.client.table('sources').insert(data).execute()
            
            if result.data:
                logger.info(f"✅ Source créée: {source.nom}")
                return Source(**result.data[0])
            return None
        except Exception as e:
            logger.error(f"❌ Erreur création source: {e}")
            return None
    
    # ===== PLANTES =====
    
    def get_plante_by_nom_scientifique(self, nom_scientifique: str) -> Optional[Plante]:
        """Récupère une plante par son nom scientifique"""
        try:
            result = self.client.table('plantes')\
                .select("*")\
                .eq('nom_scientifique', nom_scientifique)\
                .execute()
            
            if result.data:
                return Plante(**result.data[0])
            return None
        except Exception as e:
            logger.error(f"❌ Erreur récupération plante: {e}")
            return None
    
    def upsert_plante(self, plante: Plante) -> Optional[Plante]:
        """Insère ou met à jour une plante"""
        try:
            # Vérifier si la plante existe
            existing = self.get_plante_by_nom_scientifique(plante.nom_scientifique)
            
            # Préparer les données
            data = plante.model_dump(
                exclude={'id', 'created_at'}, 
                exclude_none=True
            )
            
            # Convertir UUID en string si nécessaire
            if 'source_id' in data and data['source_id']:
                data['source_id'] = str(data['source_id'])
            
            if existing:
                # Mise à jour
                result = self.client.table('plantes')\
                    .update(data)\
                    .eq('id', str(existing.id))\
                    .execute()
                logger.info(f"✅ Plante mise à jour: {plante.nom_commun}")
            else:
                # Insertion
                result = self.client.table('plantes')\
                    .insert(data)\
                    .execute()
                logger.info(f"✅ Plante insérée: {plante.nom_commun}")
            
            if result.data:
                return Plante(**result.data[0])
            return None
            
        except Exception as e:
            logger.error(f"❌ Erreur upsert plante: {e}")
            raise
    
    def get_all_plantes(self, limit: Optional[int] = None) -> List[Plante]:
        """Récupère toutes les plantes"""
        try:
            query = self.client.table('plantes').select("*")
            
            if limit:
                query = query.limit(limit)
            
            result = query.execute()
            return [Plante(**p) for p in result.data]
        except Exception as e:
            logger.error(f"❌ Erreur récupération plantes: {e}")
            return []
    
    # ===== SECTIONS =====
    
    def insert_section(self, section: SectionPlante) -> Optional[SectionPlante]:
        """Insère une section de plante"""
        try:
            data = section.model_dump(
                exclude={'id', 'created_at'}, 
                exclude_none=True
            )
            
            # Convertir UUID en string
            data['plante_id'] = str(data['plante_id'])
            
            result = self.client.table('sections_plantes')\
                .insert(data)\
                .execute()
            
            if result.data:
                logger.debug(f"✅ Section insérée: {section.type_section}")
                return SectionPlante(**result.data[0])
            return None
        except Exception as e:
            logger.error(f"❌ Erreur insertion section: {e}")
            raise
    
    def insert_sections_batch(self, sections: List[SectionPlante]) -> bool:
        """Insère plusieurs sections en batch"""
        try:
            data_list = []
            for section in sections:
                data = section.model_dump(
                    exclude={'id', 'created_at'}, 
                    exclude_none=True
                )
                data['plante_id'] = str(data['plante_id'])
                data_list.append(data)
            
            result = self.client.table('sections_plantes')\
                .insert(data_list)\
                .execute()
            
            logger.info(f"✅ {len(sections)} sections insérées")
            return True
        except Exception as e:
            logger.error(f"❌ Erreur insertion batch sections: {e}")
            return False
    
    def get_sections_by_plante(self, plante_id: UUID) -> List[SectionPlante]:
        """Récupère toutes les sections d'une plante"""
        try:
            result = self.client.table('sections_plantes')\
                .select("*")\
                .eq('plante_id', str(plante_id))\
                .execute()
            
            return [SectionPlante(**s) for s in result.data]
        except Exception as e:
            logger.error(f"❌ Erreur récupération sections: {e}")
            return []
    
    def delete_sections_by_plante(self, plante_id: UUID) -> bool:
        """Supprime toutes les sections d'une plante"""
        try:
            self.client.table('sections_plantes')\
                .delete()\
                .eq('plante_id', str(plante_id))\
                .execute()
            
            logger.info(f"✅ Sections supprimées pour plante {plante_id}")
            return True
        except Exception as e:
            logger.error(f"❌ Erreur suppression sections: {e}")
            return False
    
    # ===== PLANTES COMPLÈTES =====
    
    def get_plante_complete(self, nom_scientifique: str) -> Optional[PlanteComplete]:
        """Récupère une plante avec toutes ses sections"""
        try:
            plante = self.get_plante_by_nom_scientifique(nom_scientifique)
            if not plante:
                return None
            
            sections = self.get_sections_by_plante(plante.id)
            
            return PlanteComplete(plante=plante, sections=sections)
        except Exception as e:
            logger.error(f"❌ Erreur récupération plante complète: {e}")
            return None
    
    def save_plante_complete(
        self, 
        plante: Plante, 
        sections: List[SectionPlante],
        replace_sections: bool = True
    ) -> Optional[PlanteComplete]:
        """
        Sauvegarde une plante avec ses sections
        
        Args:
            plante: Objet Plante
            sections: Liste de sections
            replace_sections: Si True, remplace les sections existantes
            
        Returns:
            PlanteComplete ou None
        """
        try:
            # Sauvegarder la plante
            saved_plante = self.upsert_plante(plante)
            if not saved_plante:
                return None
            
            # Supprimer les anciennes sections si nécessaire
            if replace_sections:
                self.delete_sections_by_plante(saved_plante.id)
            
            # Associer les sections à la plante
            for section in sections:
                section.plante_id = saved_plante.id
            
            # Sauvegarder les sections
            if sections:
                success = self.insert_sections_batch(sections)
                if not success:
                    logger.warning("⚠️ Erreur lors de la sauvegarde des sections")
            
            # Récupérer la plante complète
            return self.get_plante_complete(saved_plante.nom_scientifique)
            
        except Exception as e:
            logger.error(f"❌ Erreur sauvegarde plante complète: {e}")
            return None
    
    # ===== RECHERCHE =====
    
    def recherche_texte(self, query: str, limit: int = 10) -> List[Dict]:
        """Recherche full-text simple"""
        try:
            result = self.client.table('sections_plantes')\
                .select("*, plantes!inner(nom_commun)")\
                .text_search('contenu', query, config='french')\
                .limit(limit)\
                .execute()
            
            return result.data
        except Exception as e:
            logger.error(f"❌ Erreur recherche texte: {e}")
            return []
    
    def recherche_hybride(
        self, 
        query: str, 
        embedding: List[float], 
        limit: int = 10
    ) -> List[ResultatRecherche]:
        """Recherche hybride (full-text + vectorielle)"""
        try:
            result = self.client.rpc(
                'recherche_hybride',
                {
                    'query_text': query,
                    'query_embedding': embedding,
                    'limit_resultat': limit
                }
            ).execute()
            
            return [ResultatRecherche(**r) for r in result.data]
        except Exception as e:
            logger.error(f"❌ Erreur recherche hybride: {e}")
            return []
    
    # ===== STATS =====
    
    def get_stats(self) -> Dict[str, int]:
        """Récupère les statistiques de la base"""
        try:
            stats = {}
            
            # Nombre de plantes
            result = self.client.table('plantes').select("*", count='exact').execute()
            stats['plantes'] = result.count if result.count is not None else len(result.data or [])
            
            # Nombre de sections (nom de table corrigé)
            result = self.client.table('sections_plantes').select("*", count='exact').execute()
            stats['sections'] = result.count if result.count is not None else len(result.data or [])
            
            # Nombre de sources
            result = self.client.table('sources').select("*", count='exact').execute()
            stats['sources'] = result.count if result.count is not None else len(result.data or [])
            
            logger.info(f"📊 Stats récupérées: {stats}")
            return stats
        except Exception as e:
            logger.error(f"❌ Erreur récupération stats: {e}")
            # Retourner des valeurs par défaut plutôt qu'un dict vide
            return {
                'plantes': 0,
                'sections': 0,
                'sources': 0
            }


# Test du client
if __name__ == "__main__":
    from utils.logger import setup_logger
    
    setup_logger()
    
    logger.info("🧪 Test du DatabaseManager")
    
    db = DatabaseManager()
    
    # Test connexion
    if db.supabase.test_connection():
        logger.info("✅ Connexion OK")
        
        # Afficher les stats
        stats = db.get_stats()
        logger.info(f"📊 Stats: {stats}")
    else:
        logger.error("❌ Connexion échouée")