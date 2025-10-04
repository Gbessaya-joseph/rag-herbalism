"""
Fichier: database/models.py
Modèles Pydantic pour la validation des données
"""

import json
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any, Union
from datetime import datetime
from uuid import UUID, uuid4


class Source(BaseModel):
    """Modèle pour une source de données"""
    id: Optional[UUID] = None
    nom: str
    type: str  # 'web', 'pdf', 'api'
    url_base: Optional[str] = None
    description: Optional[str] = None
    actif: bool = True
    created_at: Optional[datetime] = None


class Plante(BaseModel):
    """Modèle pour une plante"""
    id: Optional[UUID] = None
    nom_commun: str
    nom_scientifique: str
    synonymes: Optional[List[str]] = []
    famille_botanique: Optional[str] = None
    source_id: Optional[UUID] = None
    url_source: Optional[str] = None
    date_scraping: Optional[datetime] = None
    created_at: Optional[datetime] = None
    
    @validator('nom_commun', 'nom_scientifique')
    def clean_text(cls, v):
        """Nettoie les espaces"""
        return v.strip() if v else v
    
    class Config:
        json_schema_extra = {
            "example": {
                "nom_commun": "ail",
                "nom_scientifique": "allium sativum",
                "synonymes": ["ail commun", "ail cultivé"],
                "famille_botanique": "Amaryllidaceae",
                "url_source": "https://www.vidal.fr/parapharmacie/phytotherapie-plantes/ail-allium-sativum.html"
            }
        }


class SectionPlante(BaseModel):
    """Modèle pour une section de plante"""
    id: Optional[UUID] = None
    plante_id: UUID
    type_section: str  # 'origine_usages', 'mecanisme_action', 'efficacite', 'utilisation'
    titre: str
    contenu: str
    nombre_caracteres: Optional[int] = None
    embedding: Optional[List[float]] = None
    metadata: Optional[Dict[str, Any]] = {}
    created_at: Optional[datetime] = None
    
    @validator('embedding', pre=True)
    def parse_embedding(cls, v):
        """Convertit une chaîne JSON en liste de floats si nécessaire"""
        if v is None:
            return None
        if isinstance(v, str):
            try:
                # Essayer de parser comme JSON
                parsed = json.loads(v)
                if isinstance(parsed, list):
                    return [float(x) for x in parsed]
                return None
            except (json.JSONDecodeError, ValueError, TypeError):
                return None
        if isinstance(v, list):
            return [float(x) for x in v]
        return None
    
    @validator('nombre_caracteres', always=True)
    def calculate_length(cls, v, values):
        """Calcule automatiquement la longueur si non fournie"""
        if v is None and 'contenu' in values:
            return len(values['contenu'])
        return v
    
    @validator('type_section')
    def validate_type(cls, v):
        """Valide le type de section"""
        valid_types = [
            'origine_usages', 
            'mecanisme_action', 
            'efficacite', 
            'utilisation',
            'autre'
        ]
        if v not in valid_types:
            raise ValueError(f"Type de section invalide. Doit être parmi: {valid_types}")
        return v


class DocumentPDF(BaseModel):
    """Modèle pour un document PDF"""
    id: Optional[UUID] = None
    nom_fichier: str
    chemin_stockage: Optional[str] = None
    source_id: Optional[UUID] = None
    nombre_pages: Optional[int] = None
    statut_extraction: str = 'en_attente'  # 'en_attente', 'extrait', 'erreur'
    metadata: Optional[Dict[str, Any]] = {}
    created_at: Optional[datetime] = None


class ChunkPDF(BaseModel):
    """Modèle pour un chunk de PDF"""
    id: Optional[UUID] = None
    document_id: UUID
    plante_id: Optional[UUID] = None
    contenu: str
    numero_page: Optional[int] = None
    position_debut: Optional[int] = None
    position_fin: Optional[int] = None
    embedding: Optional[List[float]] = None
    metadata: Optional[Dict[str, Any]] = {}
    created_at: Optional[datetime] = None


class PlanteComplete(BaseModel):
    """Modèle pour une plante avec ses sections"""
    plante: Plante
    sections: List[SectionPlante] = []
    
    class Config:
        json_schema_extra = {
            "example": {
                "plante": {
                    "nom_commun": "ail",
                    "nom_scientifique": "allium sativum"
                },
                "sections": [
                    {
                        "type_section": "origine_usages",
                        "titre": "Origine et usages de l'ail",
                        "contenu": "Originaire d'Asie centrale..."
                    }
                ]
            }
        }


class ResultatRecherche(BaseModel):
    """Modèle pour les résultats de recherche"""
    id: UUID
    plante_nom: str
    titre: str
    contenu: str
    similarite: float
    score_fulltext: float
    score_combine: float
    
    class Config:
        json_schema_extra = {
            "example": {
                "plante_nom": "ail",
                "titre": "Efficacité pour l'ail",
                "contenu": "L'ail est efficace pour...",
                "similarite": 0.85,
                "score_fulltext": 0.72,
                "score_combine": 0.81
            }
        }