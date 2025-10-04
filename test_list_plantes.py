"""
Fichier: test_list_plantes.py (À LA RACINE)
Script de test pour vérifier la récupération de la liste des plantes
"""

from utils.logger import setup_logger
from scrapers.vidal_scraper import VidalScraper
from loguru import logger

def main():
    setup_logger(log_level='DEBUG')
    
    logger.info("🧪 Test de récupération de la liste des plantes VIDAL")
    
    scraper = VidalScraper()
    
    try:
        # Récupérer la liste
        urls = scraper.scrape_list()
        
        if not urls:
            logger.error("❌ Aucune URL trouvée")
            logger.info("💡 Vérifions la structure de la page...")
            
            # Debug: regarder la page principale
            soup = scraper.fetch_page(scraper.base_url)
            if soup:
                # Trouver tous les liens
                all_links = soup.find_all('a', href=True)
                logger.info(f"📊 Total de liens trouvés: {len(all_links)}")
                
                # Filtrer ceux qui contiennent 'plantes'
                plantes_links = [l for l in all_links if 'plantes' in l.get('href', '')]
                logger.info(f"🌿 Liens contenant 'plantes': {len(plantes_links)}")
                
                if plantes_links:
                    logger.info("📋 Exemples de liens trouvés:")
                    for i, link in enumerate(plantes_links[:10], 1):
                        href = link.get('href')
                        text = link.get_text(strip=True)
                        logger.info(f"  {i}. {text} → {href}")
            return
        
        logger.info(f"\n✅ {len(urls)} plantes trouvées!\n")
        
        # Afficher les 20 premières
        logger.info("📋 Liste des 20 premières plantes:")
        for i, url in enumerate(urls[:20], 1):
            nom_commun, nom_scientifique = scraper.extraire_noms_depuis_url(url)
            logger.info(f"  {i:2d}. {nom_commun:30s} ({nom_scientifique})")
        
        if len(urls) > 20:
            logger.info(f"\n  ... et {len(urls) - 20} autres plantes")
        
        logger.info(f"\n🎉 Prêt à scraper {len(urls)} plantes!")
        
    finally:
        scraper.close()

if __name__ == "__main__":
    main()