"""
Fichier: test_rag.py (À LA RACINE)
Tests complets du système RAG
"""

from utils.logger import setup_logger
from processing.search_engine import SearchEngine
from processing.rag_system import RAGSystem
from loguru import logger
import time


def test_search_vectorial():
    """Test de la recherche vectorielle"""
    logger.info("=" * 60)
    logger.info("TEST 1: Recherche vectorielle")
    logger.info("=" * 60)
    
    engine = SearchEngine()
    
    queries = [
        "plante pour le cœur et la circulation sanguine",
        "propriétés antiseptiques et antibactériennes",
        "aide à la relaxation et au sommeil",
        "anti-inflammatoire et douleurs articulaires"
    ]
    
    for query in queries:
        logger.info(f"\n🔍 Requête: '{query}'")
        
        start_time = time.time()
        results = engine.search_vectorial(query, limit=3, threshold=0.3)
        elapsed = time.time() - start_time
        
        logger.info(f"⏱️  Temps: {elapsed:.2f}s")
        logger.info(f"📊 Résultats: {len(results)}\n")
        
        for i, result in enumerate(results, 1):
            logger.info(f"{i}. {result.plante_nom} ({result.plante_nom_scientifique})")
            logger.info(f"   Section: {result.titre}")
            logger.info(f"   Score: {result.score:.3f}")
            logger.info(f"   Extrait: {result.contenu[:100]}...\n")


def test_search_hybrid():
    """Test de la recherche hybride"""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 2: Recherche hybride (vectorielle + full-text)")
    logger.info("=" * 60)
    
    engine = SearchEngine()
    
    query = "efficacité cardiovasculaire cholestérol"
    
    logger.info(f"\n🔍 Requête: '{query}'")
    
    # Recherche hybride
    start_time = time.time()
    results = engine.search_hybrid(query, limit=5, vector_weight=0.7)
    elapsed = time.time() - start_time
    
    logger.info(f"⏱️  Temps: {elapsed:.2f}s")
    logger.info(f"📊 Résultats: {len(results)}\n")
    
    for i, result in enumerate(results, 1):
        vec_icon = "🎯" if result.similarite_vectorielle else ""
        text_icon = "📝" if result.score_fulltext else ""
        
        logger.info(f"{i}. {vec_icon}{text_icon} {result.plante_nom}")
        logger.info(f"   Score combiné: {result.score:.3f}")
        if result.similarite_vectorielle:
            logger.info(f"   Score vectoriel: {result.similarite_vectorielle:.3f}")
        if result.score_fulltext:
            logger.info(f"   Score texte: {result.score_fulltext:.3f}")
        logger.info(f"   {result.titre[:50]}...\n")


def test_search_by_plante():
    """Test de la recherche par plante"""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 3: Recherche dans une plante spécifique")
    logger.info("=" * 60)
    
    engine = SearchEngine()
    
    plante_name = "ail"
    query = "efficacité"
    
    logger.info(f"\n🌿 Plante: '{plante_name}'")
    logger.info(f"🔍 Recherche: '{query}'")
    
    results = engine.search_by_plante(plante_name, query=query)
    
    logger.info(f"📊 Sections trouvées: {len(results)}\n")
    
    for i, result in enumerate(results, 1):
        logger.info(f"{i}. {result.titre}")
        logger.info(f"   Type: {result.section_type}")
        logger.info(f"   Score: {result.score:.3f}")
        logger.info(f"   {result.contenu[:150]}...\n")


def test_rag_context():
    """Test de la génération de contexte RAG"""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 4: Génération de contexte RAG")
    logger.info("=" * 60)
    
    engine = SearchEngine()
    
    question = "Quelle plante utiliser pour améliorer la circulation sanguine ?"
    
    logger.info(f"\n❓ Question: {question}")
    
    context = engine.get_context_for_rag(
        question,
        max_tokens=2000,
        search_method='hybrid'
    )
    
    logger.info(f"\n📚 Contexte généré:")
    logger.info(f"   Longueur: {len(context)} caractères")
    logger.info(f"   Tokens estimés: ~{len(context.split()) * 1.3:.0f}")
    logger.info(f"\n📄 Aperçu du contexte:")
    logger.info(context[:500] + "...")


def test_rag_answer():
    """Test de génération de réponse RAG"""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 5: Génération de réponse RAG")
    logger.info("=" * 60)
    
    rag = RAGSystem()
    
    questions = [
        "Quelle plante pour améliorer la circulation sanguine ?",
        "Quelles sont les propriétés de l'ail ?",
        "Y a-t-il des contre-indications pour le thym ?",
    ]
    
    for question in questions:
        logger.info(f"\n❓ Question: {question}")
        
        start_time = time.time()
        response = rag.answer_question(question, search_method='hybrid')
        elapsed = time.time() - start_time
        
        logger.info(f"⏱️  Temps: {elapsed:.2f}s")
        logger.info(f"\n💬 Réponse ({len(response.answer)} caractères):")
        logger.info(response.answer[:300] + "...")
        
        logger.info(f"\n📚 Sources ({len(response.sources)}):")
        for i, source in enumerate(response.sources[:3], 1):
            logger.info(f"  {i}. {source.plante_nom} - {source.titre} (score: {source.score:.2f})")
        
        logger.info("\n" + "-" * 60)


def test_comparison():
    """Comparaison des différentes méthodes"""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 6: Comparaison des méthodes de recherche")
    logger.info("=" * 60)
    
    engine = SearchEngine()
    
    query = "plante efficace pour le système digestif"
    
    logger.info(f"\n🔍 Requête: '{query}'")
    
    methods = {
        'Vectorielle': lambda: engine.search_vectorial(query, limit=5),
        'Full-text': lambda: engine.search_fulltext(query, limit=5),
        'Hybride': lambda: engine.search_hybrid(query, limit=5)
    }
    
    results_comparison = {}
    
    for method_name, method_func in methods.items():
        logger.info(f"\n📊 Méthode: {method_name}")
        
        start_time = time.time()
        results = method_func()
        elapsed = time.time() - start_time
        
        logger.info(f"   ⏱️  Temps: {elapsed:.3f}s")
        logger.info(f"   📈 Résultats: {len(results)}")
        
        if results:
            logger.info(f"   🏆 Top résultat: {results[0].plante_nom} (score: {results[0].score:.3f})")
            results_comparison[method_name] = results
    
    # Analyse des différences
    logger.info(f"\n📊 Analyse comparative:")
    
    all_plantes = set()
    for method_results in results_comparison.values():
        for r in method_results:
            all_plantes.add(r.plante_nom)
    
    logger.info(f"   Total de plantes uniques trouvées: {len(all_plantes)}")
    logger.info(f"   Plantes: {', '.join(sorted(all_plantes))}")


def run_all_tests():
    """Exécute tous les tests"""
    setup_logger(log_level='INFO')
    
    logger.info("🧪 TESTS COMPLETS DU SYSTÈME RAG")
    logger.info("=" * 60)
    
    tests = [
        ("Recherche vectorielle", test_search_vectorial),
        ("Recherche hybride", test_search_hybrid),
        ("Recherche par plante", test_search_by_plante),
        ("Génération de contexte", test_rag_context),
        ("Génération de réponse", test_rag_answer),
        ("Comparaison des méthodes", test_comparison)
    ]
    
    success = 0
    failed = 0
    
    for test_name, test_func in tests:
        try:
            logger.info(f"\n▶️  Lancement: {test_name}")
            test_func()
            success += 1
            logger.info(f"✅ {test_name} - OK")
        except Exception as e:
            failed += 1
            logger.error(f"❌ {test_name} - ÉCHEC: {e}")
    
    # Résumé
    logger.info("\n" + "=" * 60)
    logger.info("📊 RÉSUMÉ DES TESTS")
    logger.info("=" * 60)
    logger.info(f"✅ Réussis: {success}/{len(tests)}")
    logger.info(f"❌ Échoués: {failed}/{len(tests)}")
    
    if failed == 0:
        logger.info("\n🎉 Tous les tests sont passés avec succès!")
    else:
        logger.warning(f"\n⚠️  {failed} test(s) ont échoué")


if __name__ == "__main__":
    run_all_tests()