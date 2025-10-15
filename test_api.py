"""
Fichier: test_api.py (À LA RACINE)
Tests de l'API REST
"""

import requests
import json
from loguru import logger

BASE_URL = "http://localhost:8000"


def test_health():
    """Test du endpoint health"""
    logger.info("=" * 60)
    logger.info("TEST 1: Health Check")
    logger.info("=" * 60)
    
    response = requests.get(f"{BASE_URL}/health")
    
    if response.status_code == 200:
        data = response.json()
        logger.info(f"✅ Status: {data['status']}")
        logger.info(f"📊 Database: {data['database_connected']}")
        logger.info(f"🤖 LLM: {data['llm_available']}")
        return True
    else:
        logger.error(f"❌ Health check failed: {response.status_code}")
        return False


def test_stats():
    """Test du endpoint stats"""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 2: Statistiques")
    logger.info("=" * 60)
    
    response = requests.get(f"{BASE_URL}/stats")
    
    if response.status_code == 200:
        data = response.json()
        logger.info(f"📊 Plantes: {data['total_plantes']}")
        logger.info(f"📄 Sections: {data['total_sections']}")
        logger.info(f"🎯 Embeddings: {data['pourcentage_embeddings']}%")
        return True
    else:
        logger.error(f"❌ Stats failed: {response.status_code}")
        return False


def test_search():
    """Test du endpoint search"""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 3: Recherche")
    logger.info("=" * 60)
    
    payload = {
        "query": "circulation sanguine",
        "method": "hybrid",
        "limit": 5
    }
    
    response = requests.post(
        f"{BASE_URL}/search",
        json=payload,
        headers={"Content-Type": "application/json"}
    )
    
    if response.status_code == 200:
        results = response.json()
        logger.info(f"✅ {len(results)} résultats trouvés")
        
        for i, r in enumerate(results[:3], 1):
            logger.info(f"\n{i}. {r['plante_nom']} ({r['plante_nom_scientifique']})")
            logger.info(f"   Score: {r['score']:.3f}")
            logger.info(f"   {r['titre'][:50]}...")
        
        return True
    else:
        logger.error(f"❌ Search failed: {response.status_code}")
        logger.error(response.text)
        return False


def test_ask_without_llm():
    """Test du endpoint ask sans LLM"""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 4: Question sans LLM")
    logger.info("=" * 60)
    
    payload = {
        "question": "Quelle plante pour mieux dormir ?",
        "search_method": "hybrid",
        "use_llm": False
    }
    
    response = requests.post(
        f"{BASE_URL}/ask",
        json=payload,
        headers={"Content-Type": "application/json"}
    )
    
    if response.status_code == 200:
        data = response.json()
        logger.info(f"✅ Question: {data['question']}")
        logger.info(f"\n💬 Réponse ({len(data['answer'])} caractères):")
        logger.info(data['answer'][:300] + "...")
        logger.info(f"\n📚 {len(data['sources'])} sources")
        return True
    else:
        logger.error(f"❌ Ask failed: {response.status_code}")
        logger.error(response.text)
        return False


def test_ask_with_llm():
    """Test du endpoint ask avec LLM"""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 5: Question avec LLM")
    logger.info("=" * 60)
    
    payload = {
        "question": "Comment utiliser l'ail pour le cholestérol ?",
        "search_method": "hybrid",
        "use_llm": True,
        "temperature": 0.7
    }
    
    response = requests.post(
        f"{BASE_URL}/ask",
        json=payload,
        headers={"Content-Type": "application/json"},
        timeout=60
    )
    
    if response.status_code == 200:
        data = response.json()
        logger.info(f"✅ Question: {data['question']}")
        logger.info(f"\n💬 Réponse LLM ({len(data['answer'])} caractères):")
        logger.info(data['answer'][:400] + "...")
        logger.info(f"\n📚 Sources:")
        for i, s in enumerate(data['sources'][:3], 1):
            logger.info(f"  {i}. {s['plante_nom']} - {s['section_titre']}")
        logger.info(f"\n📊 LLM utilisé: {data['metadata']['used_llm']}")
        logger.info(f"🤖 Modèle: {data['metadata'].get('llm_model', 'N/A')}")
        return True
    else:
        logger.error(f"❌ Ask with LLM failed: {response.status_code}")
        logger.error(response.text)
        return False


def test_list_plantes():
    """Test du endpoint list plantes"""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 6: Liste des plantes")
    logger.info("=" * 60)
    
    response = requests.get(f"{BASE_URL}/plantes?limit=10")
    
    if response.status_code == 200:
        plantes = response.json()
        logger.info(f"✅ {len(plantes)} plantes récupérées")
        
        for i, p in enumerate(plantes[:5], 1):
            logger.info(f"{i}. {p['nom_commun']} ({p['nom_scientifique']}) - {p['nombre_sections']} sections")
        
        return True
    else:
        logger.error(f"❌ List plantes failed: {response.status_code}")
        return False


def test_get_plante():
    """Test du endpoint get plante"""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 7: Détails d'une plante")
    logger.info("=" * 60)
    
    response = requests.get(f"{BASE_URL}/plantes/allium%20sativum")
    
    if response.status_code == 200:
        data = response.json()
        plante = data['plante']
        sections = data['sections']
        
        logger.info(f"✅ Plante: {plante['nom_commun']}")
        logger.info(f"📄 {len(sections)} sections:")
        
        for s in sections:
            logger.info(f"  - {s['titre']} ({s['nombre_caracteres']} caractères)")
        
        return True
    else:
        logger.error(f"❌ Get plante failed: {response.status_code}")
        return False


def test_search_plante_by_name():
    """Test du endpoint search plante by name"""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 8: Recherche par nom")
    logger.info("=" * 60)
    
    response = requests.get(f"{BASE_URL}/plantes/search/ail")
    
    if response.status_code == 200:
        plantes = response.json()
        logger.info(f"✅ {len(plantes)} plantes trouvées")
        
        for p in plantes:
            logger.info(f"  - {p['nom_commun']} ({p['nom_scientifique']})")
        
        return True
    else:
        logger.error(f"❌ Search by name failed: {response.status_code}")
        return False


def run_all_tests():
    """Exécute tous les tests"""
    logger.info("🧪 TESTS DE L'API REST")
    logger.info("=" * 60)
    logger.info(f"URL: {BASE_URL}")
    logger.info(f"💡 Assurez-vous que l'API est démarrée: python api/main.py\n")
    
    tests = [
        ("Health Check", test_health),
        ("Statistiques", test_stats),
        ("Recherche", test_search),
        ("Question sans LLM", test_ask_without_llm),
        ("Question avec LLM", test_ask_with_llm),
        ("Liste plantes", test_list_plantes),
        ("Détails plante", test_get_plante),
        ("Recherche par nom", test_search_plante_by_name)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            success = test_func()
            results.append((test_name, success))
            if success:
                logger.info(f"✅ {test_name} - OK")
            else:
                logger.warning(f"⚠️ {test_name} - Échec")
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
    else:
        logger.warning(f"\n⚠️ {total - success_count} test(s) ont échoué")


if __name__ == "__main__":
    try:
        run_all_tests()
    except requests.exceptions.ConnectionError:
        logger.error("❌ Impossible de se connecter à l'API")
        logger.info("💡 Démarrez l'API avec: python api/main.py")
    except KeyboardInterrupt:
        logger.info("\n👋 Tests interrompus")