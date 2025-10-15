"""
Fichier: test_openrouter.py (À LA RACINE)
Test de l'intégration OpenRouter avec GPT-4o
"""

from utils.logger import setup_logger
from processing.llm_client import OpenRouterClient, LLMManager
from processing.rag_system import RAGSystem
from loguru import logger


def test_openrouter_basic():
    """Test de base de connexion OpenRouter"""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 1: Connexion basique OpenRouter")
    logger.info("=" * 60)
    
    try:
        # Utiliser GPT-4o-mini pour le test (moins cher)
        client = OpenRouterClient(default_model='gpt-4o-mini')
        
        response = client.chat_completion(
            prompt="What is phytotherapy in one sentence?",
            model="gpt-4o",
            max_tokens=100
        )
        
        logger.info(f"✅ Réponse reçue: {response.content}")
        logger.info(f"📊 Tokens: {response.tokens_prompt} + {response.tokens_completion}")
        
        return True
    except Exception as e:
        logger.error(f"❌ Échec: {e}")
        return False


def test_gpt4o():
    """Test avec GPT-4o"""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 2: Génération avec GPT-4o")
    logger.info("=" * 60)
    
    try:
        client = OpenRouterClient(default_model='gpt-4o')
        
        response = client.chat_completion(
            prompt="Explique en 2 phrases ce qu'est la phytothérapie.",
            system_prompt="Tu es un expert en herboristerie. Réponds de manière concise et précise.",
            temperature=0.7,
            max_tokens=150
        )
        
        logger.info(f"\n💬 Réponse GPT-4o:")
        logger.info(response.content)
        logger.info(f"\n📊 Tokens: {response.tokens_prompt} + {response.tokens_completion}")
        
        return True
    except Exception as e:
        logger.error(f"❌ Échec: {e}")
        return False


def test_rag_with_llm():
    """Test du système RAG complet avec LLM"""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 3: RAG avec GPT-4o")
    logger.info("=" * 60)
    
    try:
        # Utiliser GPT-4o-mini pour les tests (économique)
        rag = RAGSystem(use_llm=True, llm_model='gpt-4o-mini')
        
        question = "Quelle plante utiliser pour mieux dormir ?"
        logger.info(f"\n❓ Question: {question}")
        
        response = rag.answer_question(
            question=question,
            search_method='hybrid',
            temperature=0.7
        )
        
        logger.info(f"\n💬 Réponse ({len(response.answer)} caractères):")
        logger.info(response.answer)
        
        logger.info(f"\n📚 Sources utilisées: {len(response.sources)}")
        for i, source in enumerate(response.sources[:3], 1):
            logger.info(f"  {i}. {source.plante_nom} - {source.titre}")
        
        logger.info(f"\n📊 Métadonnées:")
        logger.info(f"  LLM utilisé: {response.metadata['used_llm']}")
        logger.info(f"  Modèle: {response.metadata.get('llm_model', 'N/A')}")
        logger.info(f"  Sources: {response.metadata['sources_count']}")
        
        return True
    except Exception as e:
        logger.error(f"❌ Échec: {e}")
        return False


def test_comparison_with_without_llm():
    """Comparaison avec et sans LLM"""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 4: Comparaison avec/sans LLM")
    logger.info("=" * 60)
    
    question = "Comment utiliser l'ail pour le cholestérol ?"
    
    try:
        # Sans LLM (fallback)
        logger.info("\n🔸 SANS LLM (fallback):")
        rag_no_llm = RAGSystem(use_llm=False)
        response_no_llm = rag_no_llm.answer_question(question)
        logger.info(response_no_llm.answer[:300] + "...")
        
        # Avec LLM
        logger.info("\n🔸 AVEC LLM (GPT-4o-mini):")
        rag_with_llm = RAGSystem(use_llm=True, llm_model='gpt-4o-mini')
        response_with_llm = rag_with_llm.answer_question(question, temperature=0.7)
        logger.info(response_with_llm.answer[:300] + "...")
        
        logger.info(f"\n📊 Comparaison:")
        logger.info(f"  Sans LLM: {len(response_no_llm.answer)} caractères")
        logger.info(f"  Avec LLM: {len(response_with_llm.answer)} caractères")
        
        return True
    except Exception as e:
        logger.error(f"❌ Échec: {e}")
        return False


def test_different_models():
    """Test avec différents modèles"""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 5: Différents modèles")
    logger.info("=" * 60)
    
    models = ['gpt-4o-mini', 'gpt-4o']
    prompt = "Dis 'Bonjour' en 1 mot."
    
    for model in models:
        try:
            logger.info(f"\n🤖 Modèle: {model}")
            
            manager = LLMManager(model=model)
            response = manager.generate_simple(prompt, temperature=0)
            
            logger.info(f"  Réponse: {response}")
            
        except Exception as e:
            logger.error(f"  ❌ Erreur avec {model}: {e}")
    
    return True


def run_all_tests():
    """Exécute tous les tests"""
    setup_logger(log_level='INFO')
    
    logger.info("🧪 TESTS D'INTÉGRATION OPENROUTER + GPT-4o")
    logger.info("=" * 60)
    
    tests = [
        ("Connexion basique", test_openrouter_basic),
        ("GPT-4o simple", test_gpt4o),
        ("RAG avec LLM", test_rag_with_llm),
        ("Comparaison avec/sans LLM", test_comparison_with_without_llm),
        ("Différents modèles", test_different_models)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            logger.info(f"\n▶️  Lancement: {test_name}")
            success = test_func()
            results.append((test_name, success))
            if success:
                logger.info(f"✅ {test_name} - OK")
            else:
                logger.warning(f"⚠️  {test_name} - Échec")
        except Exception as e:
            logger.error(f"❌ {test_name} - ERREUR: {e}")
            results.append((test_name, False))
    
    # Résumé
    logger.info("\n" + "=" * 60)
    logger.info("📊 RÉSUMÉ DES TESTS")
    logger.info("=" * 60)
    
    success_count = sum(1 for _, success in results if success)
    total = len(results)
    
    for test_name, success in results:
        status = "✅" if success else "❌"
        logger.info(f"{status} {test_name}")
    
    logger.info(f"\n📈 Score: {success_count}/{total} tests réussis")
    
    if success_count == total:
        logger.info("\n🎉 Tous les tests sont passés avec succès!")
        logger.info("💡 Vous pouvez maintenant utiliser:")
        logger.info("   python main.py ask \"Votre question ici\"")
    else:
        logger.warning(f"\n⚠️  {total - success_count} test(s) ont échoué")
        logger.info("💡 Vérifiez votre OPENROUTER_API_KEY dans .env")


if __name__ == "__main__":
    run_all_tests()