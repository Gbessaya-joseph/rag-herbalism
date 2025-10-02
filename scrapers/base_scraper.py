"""
Fichier: scrapers/base_scraper.py
Classe de base abstraite pour tous les scrapers
"""

from abc import ABC, abstractmethod
import requests
from bs4 import BeautifulSoup
import time
from typing import Optional, Dict, List
from loguru import logger

from config.settings import settings


class BaseScraper(ABC):
    """Classe de base pour tous les scrapers"""
    
    def __init__(self, delay: float = None, max_retries: int = None):
        """
        Initialise le scraper
        
        Args:
            delay: Délai entre les requêtes (secondes)
            max_retries: Nombre maximum de tentatives
        """
        self.delay = delay or settings.REQUEST_DELAY
        self.max_retries = max_retries or settings.MAX_RETRIES
        self.headers = {
            'User-Agent': settings.USER_AGENT
        }
        self.session = requests.Session()
        self.last_request_time = 0
    
    def _wait_before_request(self):
        """Applique un délai entre les requêtes"""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.delay:
            sleep_time = self.delay - elapsed
            logger.debug(f"⏳ Attente de {sleep_time:.2f}s avant la prochaine requête")
            time.sleep(sleep_time)
    
    def fetch_page(self, url: str) -> Optional[BeautifulSoup]:
        """
        Récupère et parse une page web
        
        Args:
            url: URL à scraper
            
        Returns:
            BeautifulSoup object ou None si erreur
        """
        for attempt in range(self.max_retries):
            try:
                self._wait_before_request()
                
                logger.debug(f"🌐 Requête {attempt + 1}/{self.max_retries}: {url}")
                
                response = self.session.get(
                    url, 
                    headers=self.headers, 
                    timeout=settings.REQUEST_TIMEOUT
                )
                
                self.last_request_time = time.time()
                response.raise_for_status()
                
                soup = BeautifulSoup(response.content, 'html.parser')
                logger.debug(f"✅ Page récupérée: {url}")
                
                return soup
                
            except requests.exceptions.RequestException as e:
                logger.warning(f"⚠️ Tentative {attempt + 1} échouée: {e}")
                
                if attempt < self.max_retries - 1:
                    wait_time = 2 ** attempt  # Backoff exponentiel
                    logger.info(f"⏳ Nouvelle tentative dans {wait_time}s...")
                    time.sleep(wait_time)
                else:
                    logger.error(f"❌ Échec après {self.max_retries} tentatives: {url}")
                    return None
            
            except Exception as e:
                logger.error(f"❌ Erreur inattendue: {e}")
                return None
        
        return None
    
    @abstractmethod
    def scrape_list(self) -> List[str]:
        """
        Récupère la liste des URLs à scraper
        
        Returns:
            Liste d'URLs
        """
        pass
    
    @abstractmethod
    def scrape_item(self, url: str) -> Optional[Dict]:
        """
        Scrape un item individuel
        
        Args:
            url: URL de l'item
            
        Returns:
            Dictionnaire de données ou None
        """
        pass
    
    def scrape_all(self) -> List[Dict]:
        """
        Scrape tous les items
        
        Returns:
            Liste de dictionnaires de données
        """
        logger.info("🚀 Début du scraping complet")
        
        # Récupérer la liste des URLs
        urls = self.scrape_list()
        logger.info(f"📋 {len(urls)} URLs à scraper")
        
        results = []
        for i, url in enumerate(urls, 1):
            logger.info(f"📄 [{i}/{len(urls)}] Scraping: {url}")
            
            data = self.scrape_item(url)
            if data:
                results.append(data)
                logger.info(f"✅ Succès ({len(results)} items récupérés)")
            else:
                logger.warning(f"⚠️ Échec du scraping pour: {url}")
        
        logger.info(f"🎉 Scraping terminé: {len(results)}/{len(urls)} items récupérés")
        return results
    
    def close(self):
        """Ferme la session"""
        self.session.close()
        logger.debug("🔌 Session fermée")