"""
Fichier: pipeline/scraping_pipeline.py
Pipeline complet de scraping et sauvegarde dans Supabase
"""

from typing import List, Optional, Dict
from loguru import logger
from tqdm import tqdm

from scrapers.vidal_scraper import VidalScraper
from database.supabase_client import DatabaseManager
from database.models import Plante, SectionPlante, Source
from config.settings import settings


class ScrapingPipeline:
    """Pipeline de scraping vers Supabase"""
    
    def __init__(self):
        self.db = DatabaseManager()
        self.scraper = VidalScraper()
        self.source = None
        
    def _ensure_source_exists(self) -> Optional[Source]:
        """S'assure que la source VIDAL existe dans la base"""
        try:
            # Chercher la source
            source = self.db.get_source_by_nom(settings.VIDAL_SOURCE_NAME)
            
            if not source:
                logger.info("📝 Création de la source VIDAL")
                source = Source(
                    nom=settings.VIDAL_SOURCE_NAME,
                    type='web',
                    url_base=settings.VIDAL_BASE_URL,
                    description='Base de données pharmaceutique française - Section phytothérapie'
                )
                source = self.db.create_source(source)
            
            self.source = source
            logger.info(f"✅ Source: {source.nom} (ID: {source.id})")
            return source
            
        except Exception as e:
            logger.error(f"❌ Erreur gestion source: {e}")
            return None
    
    def _convert_scraped_data_to_models(self, data: Dict) -> tuple:
        """
        Convertit les données scrapées en modèles Pydantic
        
        Args:
            data: Données brutes du scraper
            
        Returns:
            Tuple (Plante, List[Dict]) - sections comme dicts temporaires
        """
        # Créer l'objet Plante
        plante = Plante(
            nom_commun=data['nom_commun'],
            nom_scientifique=data['nom_scientifique'],
            url_source=data['url'],
            source_id=self.source.id if self.source else None
        )
        
        # Créer les données de sections (pas encore les objets Pydantic)
        sections_data = []
        for section_data in data.get('sections', []):
            section_dict = {
                'type_section': section_data['type_section'],
                'titre': section_data['titre'],
                'contenu': section_data['contenu'],
                'nombre_caracteres': section_data['nombre_caracteres'],
                'metadata': {
                    'source': data['source'],
                    'url': data['url']
                }
            }
            sections_data.append(section_dict)
        
        return plante, sections_data
    
    def scrape_and_save_single(self, url: str) -> bool:
        """
        Scrape une plante et la sauvegarde dans Supabase
        
        Args:
            url: URL de la plante
            
        Returns:
            True si succès, False sinon
        """
        try:
            logger.info(f"🌿 Traitement: {url}")
            
            # S'assurer que la source existe
            if not self.source:
                self._ensure_source_exists()
            
            # Scraper la plante
            data = self.scraper.scrape_single(url)
            if not data:
                logger.error(f"❌ Échec du scraping: {url}")
                return False
            
            # Convertir en modèles
            plante, sections_data = self._convert_scraped_data_to_models(data)
            
            # Sauvegarder la plante d'abord
            saved_plante = self.db.upsert_plante(plante)
            if not saved_plante:
                logger.error(f"❌ Échec sauvegarde plante: {plante.nom_commun}")
                return False
            
            # Créer les objets SectionPlante maintenant qu'on a l'ID
            sections = []
            for section_data in sections_data:
                section = SectionPlante(
                    plante_id=saved_plante.id,
                    **section_data
                )
                sections.append(section)
            
            # Sauvegarder les sections
            if sections:
                # Supprimer les anciennes sections
                self.db.delete_sections_by_plante(saved_plante.id)
                
                # Insérer les nouvelles sections
                success = self.db.insert_sections_batch(sections)
                if not success:
                    logger.error(f"❌ Échec sauvegarde sections: {plante.nom_commun}")
                    return False
            
            logger.info(
                f"✅ Sauvegardé: {plante.nom_commun} "
                f"({len(sections)} sections)"
            )
            return True
                
        except Exception as e:
            logger.error(f"❌ Erreur traitement {url}: {e}", exc_info=True)
            return False
    
    def scrape_and_save_all(
        self, 
        limit: Optional[int] = None,
        skip_existing: bool = True
    ) -> Dict[str, int]:
        """
        Scrape toutes les plantes VIDAL et les sauvegarde
        
        Args:
            limit: Nombre maximum de plantes à scraper (None = toutes)
            skip_existing: Si True, ignore les plantes déjà en base
            
        Returns:
            Dictionnaire avec les statistiques
        """
        logger.info("🚀 Démarrage du pipeline de scraping complet")
        
        # S'assurer que la source existe
        if not self._ensure_source_exists():
            logger.error("❌ Impossible de créer/récupérer la source")
            return {'success': 0, 'failed': 0, 'skipped': 0}
        
        # Récupérer la liste des URLs
        logger.info("📋 Récupération de la liste des plantes...")
        urls = self.scraper.scrape_list()
        
        if not urls:
            logger.error("❌ Aucune URL trouvée")
            return {'success': 0, 'failed': 0, 'skipped': 0}
        
        logger.info(f"✅ {len(urls)} plantes trouvées")
        
        # Limiter si nécessaire
        if limit:
            urls = urls[:limit]
            logger.info(f"⚠️ Limitation à {limit} plantes")
        
        # Statistiques
        stats = {'success': 0, 'failed': 0, 'skipped': 0}
        
        # Scraper chaque plante
        for url in tqdm(urls, desc="Scraping des plantes"):
            try:
                # Extraire le nom scientifique de l'URL pour vérifier l'existence
                nom_commun, nom_scientifique = self.scraper.extraire_noms_depuis_url(url)
                
                if skip_existing:
                    existing = self.db.get_plante_by_nom_scientifique(nom_scientifique)
                    if existing:
                        logger.info(f"⏭️  Plante déjà en base: {nom_commun}")
                        stats['skipped'] += 1
                        continue
                
                # Scraper et sauvegarder
                success = self.scrape_and_save_single(url)
                
                if success:
                    stats['success'] += 1
                else:
                    stats['failed'] += 1
                    
            except Exception as e:
                logger.error(f"❌ Erreur sur {url}: {e}")
                stats['failed'] += 1
        
        # Résumé
        logger.info("=" * 60)
        logger.info("📊 RÉSUMÉ DU SCRAPING")
        logger.info("=" * 60)
        logger.info(f"✅ Succès: {stats['success']}")
        logger.info(f"❌ Échecs: {stats['failed']}")
        logger.info(f"⏭️  Ignorées: {stats['skipped']}")
        logger.info(f"📝 Total traité: {sum(stats.values())}")
        
        return stats
    
    def scrape_urls_list(self, urls: List[str]) -> Dict[str, int]:
        """
        Scrape une liste spécifique d'URLs
        
        Args:
            urls: Liste d'URLs à scraper
            
        Returns:
            Statistiques
        """
        logger.info(f"🚀 Scraping de {len(urls)} URLs spécifiques")
        
        if not self._ensure_source_exists():
            return {'success': 0, 'failed': 0, 'skipped': 0}
        
        stats = {'success': 0, 'failed': 0, 'skipped': 0}
        
        for url in tqdm(urls, desc="Scraping"):
            success = self.scrape_and_save_single(url)
            if success:
                stats['success'] += 1
            else:
                stats['failed'] += 1
        
        logger.info(f"✅ Terminé: {stats['success']}/{len(urls)} succès")
        return stats
    
    def close(self):
        """Ferme les connexions"""
        self.scraper.close()
        logger.info("🔌 Pipeline fermé")


# Fonction helper
def run_scraping_pipeline(limit: Optional[int] = None, skip_existing: bool = True):
    """
    Exécute le pipeline de scraping
    
    Args:
        limit: Nombre de plantes à scraper
        skip_existing: Ignorer les plantes existantes
    """
    pipeline = ScrapingPipeline()
    try:
        return pipeline.scrape_and_save_all(limit=limit, skip_existing=skip_existing)
    finally:
        pipeline.close()


# Test du pipeline
if __name__ == "__main__":
    from utils.logger import setup_logger
    
    setup_logger()
    
    logger.info("🧪 Test du pipeline de scraping")
    
    # Test sur une seule plante
    pipeline = ScrapingPipeline()
    try:
        test_url = "https://www.vidal.fr/parapharmacie/phytotherapie-plantes/ail-allium-sativum.html"
        success = pipeline.scrape_and_save_single(test_url)
        
        if success:
            logger.info("✅ Test réussi!")
            
            # Afficher les stats
            stats = pipeline.db.get_stats()
            logger.info(f"📊 Stats: {stats}")
        else:
            logger.error("❌ Test échoué")
    finally:
        pipeline.close()