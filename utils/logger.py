"""
Fichier: utils/logger.py
Configuration du système de logging avec loguru
"""

from loguru import logger
import sys
import os
from pathlib import Path

def setup_logger(log_level: str = "INFO", log_file: str = "logs/herboristerie.log"):
    """
    Configure le logger pour l'application
    
    Args:
        log_level: Niveau de log (DEBUG, INFO, WARNING, ERROR)
        log_file: Chemin du fichier de log
    """
    # Créer le répertoire logs s'il n'existe pas
    log_path = Path(log_file).parent
    log_path.mkdir(parents=True, exist_ok=True)
    
    # Supprimer la config par défaut
    logger.remove()
    
    # Console avec couleurs
    logger.add(
        sys.stdout,
        colorize=True,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
        level=log_level
    )
    
    # Fichier de log (rotation quotidienne)
    logger.add(
        log_file,
        rotation="1 day",
        retention="30 days",
        compression="zip",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level=log_level
    )
    
    logger.info(f"✅ Logger configuré - Niveau: {log_level}")
    logger.info(f"📝 Fichier de log: {log_file}")
    
    return logger


# Configuration par défaut
def get_logger():
    """Retourne le logger configuré"""
    log_level = os.getenv("LOG_LEVEL", "INFO")
    log_file = os.getenv("LOG_FILE", "logs/herboristerie.log")
    return setup_logger(log_level, log_file)