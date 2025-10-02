"""
Fichier: main.py (À LA RACINE)
Script principal pour exécuter le scraping
"""

import argparse
from loguru import logger

from utils.logger import setup_logger
from config.settings import settings
from pipeline.scraping_pipeline import ScrapingPipeline
from database.supabase_client import DatabaseManager


def test_connection():
    """Test la connexion à Supabase"""
    logger.info("🔍 Test de connexion à Supabase...")
    
    try:
        db = DatabaseManager()
        if db.supabase.test_connection():
            logger.info("✅ Connexion Supabase OK")
            
            # Afficher les stats
            stats = db.get_stats()
            logger.info("📊 Statistiques de la base:")
            logger.info(f"  - Sources: {stats.get('sources', 0)}")
            logger.info(f"  - Plantes: {stats.get('plantes', 0)}")
            logger.info(f"  - Sections: {stats.get('sections', 0)}")
            return True
        else:
            logger.error("❌ Connexion Supabase échouée")
            return False
    except Exception as e:
        logger.error(f"❌ Erreur: {e}")
        return False


def scrape_single(url: str):
    """Scrape une seule plante"""
    logger.info(f"🌿 Scraping d'une plante: {url}")
    
    pipeline = ScrapingPipeline()
    try:
        success = pipeline.scrape_and_save_single(url)
        if success:
            logger.info("✅ Plante scrapée et sauvegardée avec succès")
        else:
            logger.error("❌ Échec du scraping")
    finally:
        pipeline.close()


def scrape_all(limit: int = None, skip_existing: bool = True):
    """Scrape toutes les plantes VIDAL"""
    logger.info("🚀 Scraping de toutes les plantes VIDAL")
    
    if limit:
        logger.info(f"⚠️  Limitation à {limit} plantes")
    
    pipeline = ScrapingPipeline()
    try:
        stats = pipeline.scrape_and_save_all(
            limit=limit, 
            skip_existing=skip_existing
        )
        
        logger.info("\n" + "=" * 60)
        logger.info("🎉 SCRAPING TERMINÉ")
        logger.info("=" * 60)
        logger.info(f"✅ Succès: {stats['success']}")
        logger.info(f"❌ Échecs: {stats['failed']}")
        logger.info(f"⏭️  Ignorées: {stats['skipped']}")
        
        return stats
    finally:
        pipeline.close()


def list_plantes():
    """Liste toutes les plantes en base"""
    logger.info("📋 Liste des plantes en base de données")
    
    db = DatabaseManager()
    plantes = db.get_all_plantes()
    
    if not plantes:
        logger.info("⚠️  Aucune plante en base")
        return
    
    logger.info(f"📊 {len(plantes)} plantes trouvées:\n")
    
    for i, plante in enumerate(plantes, 1):
        # Récupérer les sections
        sections = db.get_sections_by_plante(plante.id)
        
        logger.info(f"{i}. {plante.nom_commun} ({plante.nom_scientifique})")
        logger.info(f"   URL: {plante.url_source}")
        logger.info(f"   Sections: {len(sections)}")
        logger.info("")


def show_plante(nom_scientifique: str):
    """Affiche les détails d'une plante"""
    logger.info(f"🔍 Recherche de la plante: {nom_scientifique}")
    
    db = DatabaseManager()
    plante_complete = db.get_plante_complete(nom_scientifique)
    
    if not plante_complete:
        logger.error(f"❌ Plante non trouvée: {nom_scientifique}")
        return
    
    plante = plante_complete.plante
    sections = plante_complete.sections
    
    logger.info("\n" + "=" * 60)
    logger.info(f"🌿 {plante.nom_commun.upper()}")
    logger.info("=" * 60)
    logger.info(f"Nom scientifique: {plante.nom_scientifique}")
    logger.info(f"URL: {plante.url_source}")
    logger.info(f"Date scraping: {plante.date_scraping}")
    logger.info(f"\n📚 {len(sections)} sections:")
    
    for section in sections:
        logger.info(f"\n  🔹 {section.titre}")
        logger.info(f"     Type: {section.type_section}")
        logger.info(f"     Caractères: {section.nombre_caracteres}")
        logger.info(f"     Contenu: {section.contenu[:200]}...")


def main():
    """Fonction principale avec CLI"""
    parser = argparse.ArgumentParser(
        description='Scraper de plantes médicinales VIDAL vers Supabase',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemples d'utilisation:
  # Tester la connexion
  python main.py test
  
  # Scraper une plante
  python main.py scrape-one https://www.vidal.fr/parapharmacie/phytotherapie-plantes/ail-allium-sativum.html
  
  # Scraper 10 plantes
  python main.py scrape-all --limit 10
  
  # Scraper toutes les plantes
  python main.py scrape-all
  
  # Lister les plantes en base
  python main.py list
  
  # Afficher une plante
  python main.py show "allium sativum"
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Commandes disponibles')
    
    # Commande: test
    subparsers.add_parser('test', help='Tester la connexion Supabase')
    
    # Commande: scrape-one
    parser_one = subparsers.add_parser('scrape-one', help='Scraper une plante')
    parser_one.add_argument('url', help='URL de la plante')
    
    # Commande: scrape-all
    parser_all = subparsers.add_parser('scrape-all', help='Scraper toutes les plantes')
    parser_all.add_argument('--limit', type=int, help='Nombre maximum de plantes')
    parser_all.add_argument('--no-skip', action='store_true', 
                           help='Ne pas ignorer les plantes existantes')
    
    # Commande: list
    subparsers.add_parser('list', help='Lister les plantes en base')
    
    # Commande: show
    parser_show = subparsers.add_parser('show', help='Afficher une plante')
    parser_show.add_argument('nom_scientifique', help='Nom scientifique de la plante')
    
    # Options globales
    parser.add_argument('--log-level', default='INFO', 
                       choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
                       help='Niveau de log')
    
    args = parser.parse_args()
    
    # Configurer le logger
    setup_logger(log_level=args.log_level)
    
    # Valider la configuration
    try:
        settings.validate()
    except ValueError as e:
        logger.error(f"❌ Configuration invalide: {e}")
        logger.error("⚠️  Assurez-vous que le fichier .env est correctement configuré")
        return
    
    # Exécuter la commande
    if args.command == 'test':
        test_connection()
    
    elif args.command == 'scrape-one':
        scrape_single(args.url)
    
    elif args.command == 'scrape-all':
        skip_existing = not args.no_skip
        scrape_all(limit=args.limit, skip_existing=skip_existing)
    
    elif args.command == 'list':
        list_plantes()
    
    elif args.command == 'show':
        show_plante(args.nom_scientifique)
    
    else:
        parser.print_help()


if __name__ == "__main__":
    main()