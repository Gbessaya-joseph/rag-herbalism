"""
Fichier: api/main.py
API REST pour le système RAG Herboristerie
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Literal
import uvicorn
from loguru import logger

from processing.rag_system import RAGSystem
from processing.search_engine import SearchEngine
from database.supabase_client import DatabaseManager
from config.settings import settings
from utils.logger import setup_logger

# Configuration du logger
setup_logger(log_level=settings.LOG_LEVEL)

# Initialisation de l'app
app = FastAPI(
    title="Herboristerie RAG API",
    description="API pour interroger la base de connaissances sur les plantes médicinales",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # À restreindre en production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Instances globales
db = DatabaseManager()
search_engine = SearchEngine()
rag_system = RAGSystem(use_llm=True, llm_model=settings.OPENROUTER_MODEL)


# =====================================================
# MODÈLES PYDANTIC
# =====================================================

class QuestionRequest(BaseModel):
    """Requête pour poser une question"""
    question: str = Field(..., min_length=3, max_length=500, description="Question de l'utilisateur")
    search_method: Literal['vectorial', 'hybrid', 'fulltext'] = Field(
        default='hybrid',
        description="Méthode de recherche"
    )
    use_llm: bool = Field(default=True, description="Utiliser le LLM pour générer la réponse")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0, description="Température du LLM")
    max_context_tokens: int = Field(default=4000, ge=500, le=8000, description="Tokens max de contexte")


class SearchRequest(BaseModel):
    """Requête pour rechercher dans les plantes"""
    query: str = Field(..., min_length=2, max_length=200, description="Requête de recherche")
    method: Literal['vectorial', 'hybrid', 'fulltext'] = Field(
        default='hybrid',
        description="Méthode de recherche"
    )
    limit: int = Field(default=10, ge=1, le=50, description="Nombre de résultats")
    section_type: Optional[str] = Field(None, description="Filtrer par type de section")


class SourceResponse(BaseModel):
    """Réponse source"""
    plante_nom: str
    plante_nom_scientifique: str
    section_titre: str
    section_type: str
    score: float
    contenu_extrait: str


class QuestionResponse(BaseModel):
    """Réponse à une question"""
    question: str
    answer: str
    sources: List[SourceResponse]
    metadata: Dict


class SearchResultResponse(BaseModel):
    """Résultat de recherche"""
    id: str
    plante_nom: str
    plante_nom_scientifique: str
    section_type: str
    titre: str
    contenu: str
    score: float


class PlanteInfo(BaseModel):
    """Information sur une plante"""
    id: str
    nom_commun: str
    nom_scientifique: str
    url_source: Optional[str]
    nombre_sections: int


class StatsResponse(BaseModel):
    """Statistiques de la base"""
    total_plantes: int
    total_sections: int
    total_sources: int
    sections_avec_embeddings: int
    pourcentage_embeddings: float


class HealthResponse(BaseModel):
    """État de santé de l'API"""
    status: str
    version: str
    database_connected: bool
    llm_available: bool
    embeddings_model: str


# =====================================================
# ROUTES
# =====================================================

@app.get("/", response_model=Dict)
async def root():
    """Page d'accueil de l'API"""
    return {
        "message": "Bienvenue sur l'API Herboristerie RAG",
        "version": "1.0.0",
        "documentation": "/docs",
        "health": "/health"
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Vérification de l'état de l'API"""
    try:
        # Test connexion DB
        db_ok = db.supabase.test_connection()
        
        # Test LLM
        llm_ok = rag_system.use_llm
        
        return HealthResponse(
            status="healthy" if db_ok else "degraded",
            version="1.0.0",
            database_connected=db_ok,
            llm_available=llm_ok,
            embeddings_model=settings.EMBEDDING_MODEL
        )
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail=f"Service unavailable: {str(e)}")


@app.get("/stats", response_model=StatsResponse)
async def get_stats():
    """Statistiques de la base de données"""
    try:
        # Récupérer les stats de base
        stats = db.get_stats()
        logger.info(f"DB stats: {stats}")
        
        # Stats embeddings
        try:
            from pipeline.embedding_pipeline import EmbeddingPipeline
            emb_pipeline = EmbeddingPipeline()
            emb_stats = emb_pipeline.get_embedding_stats()
            logger.info(f"Embedding stats: {emb_stats}")
        except Exception as emb_error:
            logger.warning(f"Erreur récupération stats embeddings: {emb_error}")
            emb_stats = {'with_embedding': 0, 'percentage': 0.0}
        
        return StatsResponse(
            total_plantes=stats.get('plantes', 0) or 0,
            total_sections=stats.get('sections', 0) or 0,
            total_sources=stats.get('sources', 0) or 0,
            sections_avec_embeddings=emb_stats.get('with_embedding', 0) or 0,
            pourcentage_embeddings=emb_stats.get('percentage', 0.0) or 0.0
        )
    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        # Retourner des stats par défaut au lieu d'une erreur HTTP
        return StatsResponse(
            total_plantes=0,
            total_sections=0,
            total_sources=0,
            sections_avec_embeddings=0,
            pourcentage_embeddings=0.0
        )


@app.post("/ask", response_model=QuestionResponse)
async def ask_question(request: QuestionRequest):
    """
    Poser une question au système RAG
    
    Exemple:
    ```json
    {
        "question": "Quelle plante pour mieux dormir ?",
        "search_method": "hybrid",
        "use_llm": true,
        "temperature": 0.7
    }
    ```
    """
    try:
        logger.info(f"Question reçue: {request.question}")
        
        # Créer le système RAG selon les paramètres
        if not request.use_llm:
            rag = RAGSystem(use_llm=False)
        else:
            rag = rag_system
        
        # Générer la réponse
        response = rag.answer_question(
            question=request.question,
            search_method=request.search_method,
            temperature=request.temperature,
            max_context_tokens=request.max_context_tokens
        )
        
        # Formater les sources
        sources = [
            SourceResponse(
                plante_nom=s.plante_nom,
                plante_nom_scientifique=s.plante_nom_scientifique,
                section_titre=s.titre,
                section_type=s.section_type,
                score=s.score,
                contenu_extrait=s.contenu[:300] + "..." if len(s.contenu) > 300 else s.contenu
            )
            for s in response.sources[:5]
        ]
        
        return QuestionResponse(
            question=response.question,
            answer=response.answer,
            sources=sources,
            metadata=response.metadata
        )
        
    except Exception as e:
        logger.error(f"Error processing question: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/search", response_model=List[SearchResultResponse])
async def search_plantes(request: SearchRequest):
    """
    Rechercher dans les plantes
    
    Exemple:
    ```json
    {
        "query": "circulation sanguine",
        "method": "hybrid",
        "limit": 10
    }
    ```
    """
    try:
        logger.info(f"Recherche: {request.query}")
        
        # Effectuer la recherche
        if request.method == 'vectorial':
            results = search_engine.search_vectorial(
                request.query,
                limit=request.limit,
                section_type=request.section_type
            )
        elif request.method == 'fulltext':
            results = search_engine.search_fulltext(
                request.query,
                limit=request.limit,
                section_type=request.section_type
            )
        else:
            results = search_engine.search_hybrid(
                request.query,
                limit=request.limit,
                section_type=request.section_type
            )
        
        # Formater les résultats
        return [
            SearchResultResponse(
                id=r.id,
                plante_nom=r.plante_nom,
                plante_nom_scientifique=r.plante_nom_scientifique,
                section_type=r.section_type,
                titre=r.titre,
                contenu=r.contenu[:500] + "..." if len(r.contenu) > 500 else r.contenu,
                score=r.score
            )
            for r in results
        ]
        
    except Exception as e:
        logger.error(f"Error searching: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/plantes", response_model=List[PlanteInfo])
async def list_plantes(
    limit: int = Query(50, ge=1, le=500, description="Nombre de plantes"),
    offset: int = Query(0, ge=0, description="Offset pour pagination")
):
    """
    Lister toutes les plantes
    
    Pagination : ?limit=50&offset=0
    """
    try:
        # Récupérer les plantes
        plantes = db.get_all_plantes(limit=limit)
        
        # Formater la réponse
        result = []
        for p in plantes:
            sections = db.get_sections_by_plante(p.id)
            result.append(
                PlanteInfo(
                    id=str(p.id),
                    nom_commun=p.nom_commun,
                    nom_scientifique=p.nom_scientifique,
                    url_source=p.url_source,
                    nombre_sections=len(sections)
                )
            )
        
        return result
        
    except Exception as e:
        logger.error(f"Error listing plantes: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/plantes/{nom_scientifique}")
async def get_plante(nom_scientifique: str):
    """
    Récupérer les détails d'une plante
    
    Exemple: /plantes/allium%20sativum
    """
    try:
        plante_complete = db.get_plante_complete(nom_scientifique)
        
        if not plante_complete:
            raise HTTPException(status_code=404, detail=f"Plante non trouvée: {nom_scientifique}")
        
        return {
            "plante": {
                "id": str(plante_complete.plante.id),
                "nom_commun": plante_complete.plante.nom_commun,
                "nom_scientifique": plante_complete.plante.nom_scientifique,
                "url_source": plante_complete.plante.url_source,
                "date_scraping": plante_complete.plante.date_scraping
            },
            "sections": [
                {
                    "id": str(s.id),
                    "type": s.type_section,
                    "titre": s.titre,
                    "contenu": s.contenu,
                    "nombre_caracteres": s.nombre_caracteres,
                    "has_embedding": s.embedding is not None
                }
                for s in plante_complete.sections
            ]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting plante: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/plantes/search/{nom}")
async def search_plante_by_name(
    nom: str,
    limit: int = Query(10, ge=1, le=50)
):
    """
    Rechercher des plantes par nom (commun ou scientifique)
    
    Exemple: /plantes/search/ail
    """
    try:
        # Recherche dans les plantes
        query = db.client.table('plantes')\
            .select("*")\
            .or_(f"nom_commun.ilike.%{nom}%,nom_scientifique.ilike.%{nom}%")\
            .limit(limit)
        
        result = query.execute()
        
        if not result.data:
            return []
        
        return [
            PlanteInfo(
                id=str(p['id']),
                nom_commun=p['nom_commun'],
                nom_scientifique=p['nom_scientifique'],
                url_source=p.get('url_source'),
                nombre_sections=len(db.get_sections_by_plante(p['id']))
            )
            for p in result.data
        ]
        
    except Exception as e:
        logger.error(f"Error searching plante by name: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =====================================================
# MAIN
# =====================================================

if __name__ == "__main__":
    logger.info("🚀 Démarrage de l'API Herboristerie RAG")
    logger.info(f"📍 URL: http://localhost:8000")
    logger.info(f"📚 Documentation: http://localhost:8000/docs")
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )