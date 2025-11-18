def interactive_mode(use_llm: bool = True):
    """Lance le mode interactif de questions/réponses"""
    logger.info("🤖 Mode interactif RAG")
    
    rag = RAGSystem(use_llm=use_llm, llm_model=settings.OPENROUTER_MODEL)
    rag.interactive_session()


def import_pdf(pdf_path: str, plante: str = None, chunk_size: int = 1000):
    """Importe un PDF dans la base"""
    logger.info(f"📄 Import PDF: {pdf_path}")
    
    pdf_file = Path(pdf_path)
    if not pdf_file.exists():
        logger.error(f"❌ Fichier non trouvé: {pdf_path}")
        return
    
    pipeline = PDFPipeline()
    stats = pipeline.import_pdf(
        pdf_file,
        plante_nom=plante,
        chunk_size=chunk_size,
        generate_embeddings=True
    )
    
    if stats['success']:
        logger.info(f"✅ Import réussi!")
        logger.info(f"📦 Chunks: {stats['chunks_created']}")
        logger.info(f"🎯 Embeddings: {stats['embeddings_generated']}")
    else:
        logger.error(f"❌ Import échoué: {stats.get('error', 'Erreur inconnue')}")


def import_pdf_directory(directory: str, recursive: bool = True):
    """Importe tous les PDFs d'un répertoire"""
    logger.info(f"📁 Import du répertoire: {directory}")
    
    dir_path = Path(directory)
    if not dir_path.exists():
        logger.error(f"❌ Répertoire non trouvé: {directory}")
        return
    
    pipeline = PDFPipeline()
    stats = pipeline.import_directory(
        dir_path,
        recursive=recursive,
        generate_embeddings=True
    )
    
    logger.info(f"\n✅ {stats['success']}/{stats['total']} PDFs importés")


def list_pdfs():
    """Liste les PDFs importés"""
    logger.info("📋 PDFs importés")
    
    pipeline = PDFPipeline()
    pdfs = pipeline.list_imported_pdfs()
    
    if not pdfs:
        logger.info("⚠️ Aucun PDF importé")
        return
    
    logger.info(f"\n📊 {len(pdfs)} PDFs trouvés:\n")
    
    for i, pdf in enumerate(pdfs, 1):
        logger.info(f"{i}. {pdf['nom_fichier']}")
        logger.info(f"   Pages: {pdf['nombre_pages']}")
        logger.info(f"   Statut: {pdf['statut_extraction']}")
        logger.info(f"   Date: {pdf.get('created_at', 'N/A')}")
        
        # Compter les chunks
        pipeline_instance = PDFPipeline()
        chunks = pipeline_instance.get_pdf_chunks(pdf['id'])
        logger.info(f"   Chunks: {len(chunks)}")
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
    """
Fichier: main.py (À LA RACINE)
Script principal pour exécuter le scraping
"""

import argparse
from loguru import logger

from utils.logger import setup_logger
from config.settings import settings
from pipeline.scraping_pipeline import ScrapingPipeline
from pipeline.embedding_pipeline import EmbeddingPipeline
from pipeline.pdf_pipeline import PDFPipeline
from database.supabase_client import DatabaseManager
from processing.search_engine import SearchEngine
from processing.rag_system import RAGSystem
from pathlib import Path
from processing.search_engine import SearchEngine

from pipeline.embedding_pipeline import EmbeddingPipeline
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
        has_embedding = "✅" if section.embedding else "❌"
        logger.info(f"\n  🔹 {section.titre}")
        logger.info(f"     Type: {section.type_section}")
        logger.info(f"     Caractères: {section.nombre_caracteres}")
        logger.info(f"     Embedding: {has_embedding}")
        logger.info(f"     Contenu: {section.contenu[:200]}...")


def generate_embeddings(limit: int = None, skip_existing: bool = True):
    """Génère les embeddings pour les sections"""
    logger.info("🧠 Génération des embeddings")
    
    if limit:
        logger.info(f"⚠️  Limitation à {limit} sections")
    
    pipeline = EmbeddingPipeline(batch_size=32)
    
    # Afficher les stats avant
    stats_before = pipeline.get_embedding_stats()
    logger.info(f"\n📊 Stats avant:")
    logger.info(f"  Total sections: {stats_before['total']}")
    logger.info(f"  Avec embedding: {stats_before['with_embedding']} ({stats_before['percentage']}%)")
    logger.info(f"  Sans embedding: {stats_before['without_embedding']}")
    
    # Générer
    results = pipeline.process_all_sections(
        skip_existing=skip_existing,
        limit=limit
    )
    
    # Afficher les stats après
    stats_after = pipeline.get_embedding_stats()
    logger.info(f"\n📊 Stats après:")
    logger.info(f"  Total sections: {stats_after['total']}")
    logger.info(f"  Avec embedding: {stats_after['with_embedding']} ({stats_after['percentage']}%)")
    logger.info(f"  Sans embedding: {stats_after['without_embedding']}")
    
    return results


def embedding_stats():
    """Affiche les statistiques sur les embeddings"""
    logger.info("📊 Statistiques des embeddings")
    
    pipeline = EmbeddingPipeline()
    stats = pipeline.get_embedding_stats()
    
    logger.info("\n" + "=" * 60)
    logger.info("📈 STATISTIQUES DES EMBEDDINGS")
    logger.info("=" * 60)
    logger.info(f"Total de sections: {stats['total']}")
    logger.info(f"Avec embedding: {stats['with_embedding']} ({stats['percentage']}%)")
    logger.info(f"Sans embedding: {stats['without_embedding']}")
    
    if stats['without_embedding'] > 0:
        logger.info(f"\n💡 Exécutez 'python main.py generate-embeddings' pour compléter")


def regenerate_embeddings_plante(nom_scientifique: str):
    """Régénère les embeddings pour une plante"""
    logger.info(f"🔄 Régénération des embeddings pour: {nom_scientifique}")
    
    pipeline = EmbeddingPipeline()
    success = pipeline.regenerate_embeddings_for_plante(nom_scientifique)
    
    if success:
        logger.info("✅ Embeddings régénérés avec succès")
    else:
        logger.error("❌ Échec de la régénération")


def search_plantes(query: str, method: str = 'hybrid', limit: int = 5):
    """Recherche dans les plantes"""
    logger.info(f"🔍 Recherche: '{query}' (méthode: {method})")
    
    engine = SearchEngine()
    
    if method == 'vectorial':
        results = engine.search_vectorial(query, limit=limit)
    elif method == 'fulltext':
        results = engine.search_fulltext(query, limit=limit)
    else:
        results = engine.search_hybrid(query, limit=limit)
    
    if not results:
        logger.warning("⚠️ Aucun résultat trouvé")
        return
    
    logger.info(f"\n✅ {len(results)} résultats trouvés:\n")
    
    for i, result in enumerate(results, 1):
        logger.info(f"{i}. {result.plante_nom} ({result.plante_nom_scientifique})")
        logger.info(f"   📄 {result.titre}")
        logger.info(f"   📊 Score: {result.score:.3f}")
        logger.info(f"   📝 {result.contenu[:150]}...\n")


def ask_question(question: str, method: str = 'hybrid', use_llm: bool = True):
    """Pose une question au système RAG"""
    logger.info(f"❓ Question: {question}")
    
    # Initialiser le RAG avec ou sans LLM
    rag = RAGSystem(use_llm=use_llm, llm_model=settings.OPENROUTER_MODEL)
    
    response = rag.answer_question(
        question, 
        search_method=method,
        temperature=settings.LLM_TEMPERATURE
    )
    
    logger.info("\n" + "=" * 60)
    logger.info("💬 RÉPONSE")
    logger.info("=" * 60)
    logger.info(response.answer)
    
    logger.info("\n" + "=" * 60)
    logger.info("📚 SOURCES")
    logger.info("=" * 60)
    
    for i, source in enumerate(response.sources[:5], 1):
        logger.info(f"\n{i}. {source.plante_nom} ({source.plante_nom_scientifique})")
        logger.info(f"   Section: {source.titre}")
        logger.info(f"   Score: {source.score:.3f}")
        logger.info(f"   Type: {source.section_type}")
    
    logger.info("\n" + "=" * 60)
    logger.info("📊 MÉTADONNÉES")
    logger.info("=" * 60)
    logger.info(f"Méthode: {response.metadata['search_method']}")
    logger.info(f"Sources trouvées: {response.metadata['sources_count']}")
    logger.info(f"Taille contexte: {response.metadata['context_length']} caractères")
    logger.info(f"LLM utilisé: {'Oui' if response.metadata['used_llm'] else 'Non'}")
    if response.metadata.get('llm_model'):
        logger.info(f"Modèle: {response.metadata['llm_model']}")


def interactive_mode(use_llm: bool = True):
    """Lance le mode interactif de questions/réponses"""
    logger.info("🤖 Mode interactif RAG")
    
    rag = RAGSystem(use_llm=use_llm, llm_model=settings.OPENROUTER_MODEL)
    rag.interactive_session()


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
  
  # Générer les embeddings
  python main.py generate-embeddings
  
  # Générer pour 100 sections seulement
  python main.py generate-embeddings --limit 100
  
  # Statistiques sur les embeddings
  python main.py embedding-stats
  
  # Régénérer les embeddings d'une plante
  python main.py regenerate-embeddings "allium sativum"
  
  # Rechercher dans les plantes
  python main.py search "plante pour la circulation"
  python main.py search "propriétés antiseptiques" --method vectorial
  
  # Poser une question (RAG)
  python main.py ask "Quelle plante pour améliorer la digestion ?"
  
  # Mode interactif
  python main.py interactive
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
    
    # commande: import-pdf
    parser_import_pdf = subparsers.add_parser('import-pdf', help='Importer un PDF')
    parser_import_pdf.add_argument('pdf_path', help='Chemin vers le fichier PDF')
    parser_import_pdf.add_argument('--plante', type=str, 
                                   help='Nom scientifique de la plante associée')
    parser_import_pdf.add_argument('--chunk-size', type=int, default=1000,
                                   help='Taille des chunks en caractères')
    # Commande: list
    subparsers.add_parser('list', help='Lister les plantes en base')
    
    # Commande: show
    parser_show = subparsers.add_parser('show', help='Afficher une plante')
    parser_show.add_argument('nom_scientifique', help='Nom scientifique de la plante')
    
    # Commande: generate-embeddings
    parser_embed = subparsers.add_parser('generate-embeddings', 
                                         help='Générer les embeddings pour les sections')
    parser_embed.add_argument('--limit', type=int, help='Nombre maximum de sections')
    parser_embed.add_argument('--no-skip', action='store_true',
                             help='Régénérer même les embeddings existants')
    
    # Commande: embedding-stats
    subparsers.add_parser('embedding-stats', help='Statistiques sur les embeddings')
    
    # Commande: regenerate-embeddings
    parser_regen = subparsers.add_parser('regenerate-embeddings',
                                         help='Régénérer les embeddings d\'une plante')
    parser_regen.add_argument('nom_scientifique', help='Nom scientifique de la plante')
    
    # Commande: search
    parser_search = subparsers.add_parser('search', help='Rechercher dans les plantes')
    parser_search.add_argument('query', help='Requête de recherche')
    parser_search.add_argument('--method', choices=['vectorial', 'hybrid', 'fulltext'],
                               default='hybrid', help='Méthode de recherche')
    parser_search.add_argument('--limit', type=int, default=5, help='Nombre de résultats')
    
    # Commande: ask
    parser_ask = subparsers.add_parser('ask', help='Poser une question (RAG)')
    parser_ask.add_argument('question', help='Question à poser')
    parser_ask.add_argument('--method', choices=['vectorial', 'hybrid', 'fulltext'],
                           default='hybrid', help='Méthode de recherche')
    parser_ask.add_argument('--no-llm', action='store_true',
                           help='Désactiver le LLM (mode fallback)')
    
    # Commande: interactive
    parser_interactive = subparsers.add_parser('interactive', 
                                               help='Mode interactif de questions/réponses')
    parser_interactive.add_argument('--no-llm', action='store_true',
                                   help='Désactiver le LLM')
    parser_interactive.add_argument('--method', choices=['vectorial', 'hybrid', 'fulltext'],
                                   default='hybrid', help='Méthode de recherche')

    # Commande: interactive
    subparsers.add_parser('interactive', help='Mode interactif de questions/réponses')
    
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
    
    elif args.command == 'generate-embeddings':
        skip_existing = not args.no_skip
        generate_embeddings(limit=args.limit, skip_existing=skip_existing)
    
    elif args.command == 'embedding-stats':
        embedding_stats()
    
    elif args.command == 'regenerate-embeddings':
        regenerate_embeddings_plante(args.nom_scientifique)
    
    elif args.command == 'search':
        search_plantes(args.query, method=args.method, limit=args.limit)
    
    elif args.command == 'ask':
        use_llm = not args.no_llm
        ask_question(args.question, method=args.method, use_llm=use_llm)
    
    elif args.command == 'interactive':
        use_llm = not args.no_llm
        interactive_mode(use_llm=use_llm)

    elif args.command == 'import-pdf':
        import_pdf(args.pdf_path, plante=args.plante, chunk_size=args.chunk_size)

    else:
        parser.print_help()


if __name__ == "__main__":
    main()