#!/usr/bin/env python3
"""
Script de test pour vérifier la compatibilité API/Streamlit
"""

import requests
import json

API_BASE_URL = "http://localhost:8000"

def test_api_compatibility():
    """Teste la compatibilité de l'API avec l'interface Streamlit"""
    
    print("🧪 Test de compatibilité API/Streamlit")
    print("=====================================")
    
    # Test 1: Stats
    print("\n1. Test des statistiques...")
    try:
        response = requests.get(f"{API_BASE_URL}/stats")
        if response.status_code == 200:
            stats = response.json()
            print(f"✅ Stats OK: {stats['total_plantes']} plantes, {stats['total_sections']} sections")
        else:
            print(f"❌ Erreur stats: {response.status_code}")
    except Exception as e:
        print(f"❌ Erreur connexion stats: {e}")
    
    # Test 2: Question simple (sans LLM pour rapidité)
    print("\n2. Test de question RAG...")
    try:
        payload = {
            "question": "plante pour dormir",
            "search_method": "hybrid",
            "use_llm": False
        }
        response = requests.post(f"{API_BASE_URL}/ask", json=payload)
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Question OK: {len(result.get('sources', []))} sources trouvées")
            print(f"   Réponse: {result.get('answer', '')[:100]}...")
        else:
            print(f"❌ Erreur question: {response.status_code}")
            print(f"   Détail: {response.text}")
    except Exception as e:
        print(f"❌ Erreur connexion question: {e}")
    
    # Test 3: Recherche
    print("\n3. Test de recherche...")
    try:
        payload = {
            "query": "valériane",
            "method": "hybrid",
            "limit": 5
        }
        response = requests.post(f"{API_BASE_URL}/search", json=payload)
        if response.status_code == 200:
            results = response.json()
            print(f"✅ Recherche OK: {len(results)} résultats")
            if results:
                print(f"   Exemple: {results[0].get('plante_nom', 'N/A')}")
        else:
            print(f"❌ Erreur recherche: {response.status_code}")
            print(f"   Détail: {response.text}")
    except Exception as e:
        print(f"❌ Erreur connexion recherche: {e}")
    
    print("\n🎉 Tests terminés !")

if __name__ == "__main__":
    test_api_compatibility()