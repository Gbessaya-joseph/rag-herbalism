"""
Fichier: scrapers/vidal_scraper.py
Scraper pour les plantes médicinales du site VIDAL
"""

from typing import Optional, Dict, List
from loguru import logger

from scrapers.base_scraper import BaseScraper
from config.settings import settings


class VidalScraper(BaseScraper):
    """Scraper pour VIDAL phytothérapie"""
    
    def __init__(self):
        super().__init__()
        self.base_url = settings.VIDAL_BASE_URL
        self.source_name = settings.VIDAL_SOURCE_NAME
    
    def extraire_noms_depuis_url(self, url: str) -> tuple:
        """
        Extrait le nom commun et scientifique depuis l'URL
        
        Args:
            url: URL de la plante
            
        Returns:
            Tuple (nom_commun, nom_scientifique)
        """
        try:
            # Extraire la dernière partie de l'URL
            derniere_partie = url.rstrip('/').split('/')[-1]
            # Retirer .html
            nom_complet = derniere_partie.replace('.html', '')
            
            # Séparer par tiret
            parties = nom_complet.split('-')
            
            if len(parties) >= 2:
                # Le nom scientifique = les 2 DERNIERS mots
                nom_scientifique = ' '.join(parties[-2:])
                # Le nom commun = tout sauf les 2 derniers mots
                nom_commun = ' '.join(parties[:-2])
                return nom_commun, nom_scientifique
            else:
                return nom_complet, ""
        
        except Exception as e:
            logger.error(f"❌ Erreur extraction noms depuis URL: {e}")
            return "", ""
    
    def scrape_list(self) -> List[str]:
        """
        Récupère la liste de toutes les plantes sur VIDAL
        
        Returns:
            Liste des URLs des plantes
        """
        logger.info(f"🔍 Récupération de la liste des plantes depuis {self.base_url}")
        
        soup = self.fetch_page(self.base_url)
        if not soup:
            logger.error("❌ Impossible de récupérer la page principale")
            return []
        
        urls = []
        
        # Chercher tous les liens vers les plantes
        # VIDAL utilise une structure de liste avec des liens
        links = soup.find_all('a', href=True)
        
        for link in links:
            href = link['href']
            
            # Filtrer les liens de plantes (contiennent phytotherapie-plantes)
            # et se terminent par .html (mais pas la page principale)
            if 'phytotherapie-plantes' in href and href.endswith('.html'):
                # Ignorer la page principale elle-même
                if href == 'parapharmacie/phytotherapie-plantes.html':
                    continue
                
                # Construire l'URL complète si nécessaire
                if href.startswith('http'):
                    full_url = href
                elif href.startswith('/'):
                    full_url = f"https://www.vidal.fr{href}"
                else:
                    # URL relative sans / - ajouter juste le domaine
                    full_url = f"https://www.vidal.fr/{href}"
                
                if full_url not in urls:
                    urls.append(full_url)
        
        # Dédupliquer et trier
        urls = sorted(list(set(urls)))
        
        logger.info(f"✅ {len(urls)} plantes trouvées")
        
        # Afficher les 5 premières pour debug
        if urls:
            logger.debug("📋 Premières plantes trouvées:")
            for i, url in enumerate(urls[:5], 1):
                nom_commun, nom_scientifique = self.extraire_noms_depuis_url(url)
                logger.debug(f"  {i}. {nom_commun} ({nom_scientifique})")
        
        return urls
    
    def scrape_item(self, url: str) -> Optional[Dict]:
        """
        Scrape une page de plante VIDAL
        
        Args:
            url: URL de la plante
            
        Returns:
            Dictionnaire contenant les données de la plante
        """
        logger.info(f"🌿 Scraping: {url}")
        
        soup = self.fetch_page(url)
        if not soup:
            return None
        
        try:
            # Extraire les noms
            nom_commun, nom_scientifique = self.extraire_noms_depuis_url(url)
            
            logger.info(f"📌 Plante: {nom_commun} ({nom_scientifique})")
            
            # Structure des données
            plante_data = {
                'nom_commun': nom_commun,
                'nom_scientifique': nom_scientifique,
                'url': url,
                'source': self.source_name,
                'sections': []
            }
            
            # Mapping des types de sections
            section_mapping = {
                'origine': 'origine_usages',
                'usage': 'origine_usages',
                'agit': 'mecanisme_action',
                'efficacité': 'efficacite',
                'efficacite': 'efficacite',
                'utiliser': 'utilisation'
            }
            
            # Trouver toutes les sections h2 (sections principales)
            sections_h2 = soup.find_all('h2')
            
            for section in sections_h2:
                titre = section.get_text(strip=True)
                titre_lower = titre.lower()
                
                # Récupérer le contenu de la section
                contenu_elements = []
                for sibling in section.find_next_siblings():
                    # Arrêter à la prochaine section h2
                    if sibling.name == 'h2':
                        break
                    
                    # Récupérer le texte
                    texte = sibling.get_text(strip=True)
                    if texte:
                        contenu_elements.append(texte)
                
                if not contenu_elements:
                    continue
                
                contenu = '\n\n'.join(contenu_elements)
                
                # Déterminer le type de section
                type_section = 'autre'
                for keyword, section_type in section_mapping.items():
                    if keyword in titre_lower:
                        type_section = section_type
                        break
                
                section_data = {
                    'type_section': type_section,
                    'titre': titre,
                    'contenu': contenu,
                    'nombre_caracteres': len(contenu)
                }
                
                plante_data['sections'].append(section_data)
                logger.debug(
                    f"  ✅ {type_section}: {len(contenu)} caractères"
                )
            
            logger.info(
                f"✅ {len(plante_data['sections'])} sections extraites"
            )
            
            return plante_data
        
        except Exception as e:
            logger.error(f"❌ Erreur lors du scraping: {e}", exc_info=True)
            return None
    
    def scrape_single(self, url: str) -> Optional[Dict]:
        """
        Scrape une seule plante (méthode helper)
        
        Args:
            url: URL de la plante
            
        Returns:
            Données de la plante
        """
        return self.scrape_item(url)


# Fonction helper pour utilisation directe
def scraper_plante_vidal(url: str) -> Optional[Dict]:
    """
    Fonction helper pour scraper une plante VIDAL
    
    Args:
        url: URL de la plante
        
    Returns:
        Données de la plante
    """
    scraper = VidalScraper()
    try:
        return scraper.scrape_single(url)
    finally:
        scraper.close()


# Test du scraper
if __name__ == "__main__":
    from utils.logger import setup_logger
    
    # Configurer le logger
    setup_logger()
    
    # Test sur l'ail
    test_url = "https://www.vidal.fr/parapharmacie/phytotherapie-plantes/ail-allium-sativum.html"
    
    logger.info("🧪 Test du scraper VIDAL")
    result = scraper_plante_vidal(test_url)
    
    if result:
        logger.info("=" * 60)
        logger.info("📊 RÉSULTAT DU TEST")
        logger.info("=" * 60)
        logger.info(f"Nom commun: {result['nom_commun']}")
        logger.info(f"Nom scientifique: {result['nom_scientifique']}")
        logger.info(f"Nombre de sections: {len(result['sections'])}")
        
        for section in result['sections']:
            logger.info(
                f"  - {section['type_section']}: "
                f"{section['nombre_caracteres']} caractères"
            )
    else:
        logger.error("❌ Test échoué")