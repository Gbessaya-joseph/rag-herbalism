"""
Fichier: config/settings.py
Configuration globale de l'application
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Charger les variables d'environnement
load_dotenv()

# Répertoire racine du projet
BASE_DIR = Path(__file__).resolve().parent.parent

class Settings:
    """Configuration de l'application"""
    
    # === SUPABASE ===
    SUPABASE_URL = os.getenv("SUPABASE_URL")
    SUPABASE_KEY = os.getenv("SUPABASE_KEY")
    
    # === EMBEDDINGS ===
    EMBEDDING_MODEL = os.getenv(
        "EMBEDDING_MODEL", 
        "paraphrase-multilingual-MiniLM-L12-v2"
    )
    EMBEDDING_DIMENSION = 384  # Pour MiniLM-L12
    
    # === SCRAPING ===
    USER_AGENT = os.getenv(
        "USER_AGENT",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    )
    REQUEST_DELAY = float(os.getenv("REQUEST_DELAY", "2"))  # secondes
    MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))
    REQUEST_TIMEOUT = 30  # secondes
    
    # === VIDAL ===
    VIDAL_BASE_URL = "https://www.vidal.fr/parapharmacie/phytotherapie-plantes.html"
    VIDAL_SOURCE_NAME = "VIDAL"
    
    # === LOGGING ===
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE = os.getenv("LOG_FILE", str(BASE_DIR / "logs" / "herboristerie.log"))
    
    # === PATHS ===
    DATA_DIR = BASE_DIR / "data"
    PDF_DIR = DATA_DIR / "pdfs"
    TEMP_DIR = DATA_DIR / "temp"
    
    # === PROCESSING ===
    CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "1000"))
    CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "200"))
    MAX_EMBEDDING_TOKENS = int(os.getenv("MAX_EMBEDDING_TOKENS", "2048"))  # Plus généreux pour les plantes

     # === LLM (OpenRouter) ===
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
    OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "gpt-4o")
    LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.7"))
    LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "2000"))
    
    @classmethod
    def validate(cls):
        """Valide que les configurations requises sont présentes"""
        errors = []
        
        if not cls.SUPABASE_URL:
            errors.append("SUPABASE_URL manquant dans .env")
        if not cls.SUPABASE_KEY:
            errors.append("SUPABASE_KEY manquant dans .env")
        
        if errors:
            raise ValueError(
                "Configuration invalide:\n" + "\n".join(f"  - {e}" for e in errors)
            )
        
        return True
    
    @classmethod
    def create_directories(cls):
        """Crée les répertoires nécessaires"""
        cls.DATA_DIR.mkdir(parents=True, exist_ok=True)
        cls.PDF_DIR.mkdir(parents=True, exist_ok=True)
        cls.TEMP_DIR.mkdir(parents=True, exist_ok=True)
        Path(cls.LOG_FILE).parent.mkdir(parents=True, exist_ok=True)


# Instance globale
settings = Settings()

# Validation au chargement (commenté pour éviter les erreurs au setup initial)
# settings.validate()
settings.create_directories()