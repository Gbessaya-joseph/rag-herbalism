#!/usr/bin/env python3
"""
Démo des fonctionnalités de l'interface Streamlit
"""

import requests
import json
import time

API_BASE_URL = "http://localhost:8000"

def demo_interface():
    """Démo interactive des fonctionnalités"""
    
    print("🌿 DÉMO INTERFACE STREAMLIT HERBORISTERIE RAG")
    print("=" * 60)
    
    # Stats
    print("\n📊 STATISTIQUES DE LA BASE:")
    try:
        response = requests.get(f"{API_BASE_URL}/stats")
        if response.status_code == 200:
            stats = response.json()
            print(f"   🌱 Plantes médicinales: {stats['total_plantes']}")
            print(f"   📚 Sections détaillées: {stats['total_sections']}")  
            print(f"   🔗 Embeddings générés: {stats['sections_avec_embeddings']}")
            print(f"   ✨ Couverture IA: {stats['pourcentage_embeddings']:.1f}%")
    except Exception as e:
        print(f"   ❌ Erreur: {e}")
    
    # Questions exemples
    questions = [
        "Comment utiliser la valériane pour dormir ?",
        "Quelle plante pour réduire le cholestérol ?",
        "Dosage de l'échinacée pour l'immunité ?",
        "Plantes pour l'anxiété et le stress ?"
    ]
    
    print(f"\n💬 ASSISTANT RAG - Exemples de questions:")
    for i, q in enumerate(questions, 1):
        print(f"   {i}. {q}")
    
    # Test question
    print(f"\n🧪 Test question: '{questions[0]}'")
    try:
        payload = {
            "question": questions[0],
            "search_method": "hybrid", 
            "use_llm": True
        }
        response = requests.post(f"{API_BASE_URL}/ask", json=payload)
        if response.status_code == 200:
            result = response.json()
            print(f"   ✅ Réponse générée avec {len(result.get('sources', []))} sources")
            print(f"   🤖 LLM utilisé: {result.get('metadata', {}).get('llm_used', False)}")
            answer = result.get('answer', '')[:200]
            print(f"   📝 Extrait: {answer}...")
    except Exception as e:
        print(f"   ❌ Erreur: {e}")
    
    # Recherche
    print(f"\n🔍 RECHERCHE - Test avec 'valériane':")
    try:
        payload = {
            "query": "valériane",
            "method": "hybrid",
            "limit": 3
        }
        response = requests.post(f"{API_BASE_URL}/search", json=payload)
        if response.status_code == 200:
            results = response.json()
            print(f"   ✅ {len(results)} résultats trouvés:")
            for i, result in enumerate(results[:2], 1):
                plant = result.get('plante_nom', 'N/A')
                title = result.get('titre', 'N/A')
                print(f"      {i}. {plant} - {title}")
    except Exception as e:
        print(f"   ❌ Erreur: {e}")
    
    print(f"\n🌐 ACCÈS À L'INTERFACE:")
    print(f"   Interface Streamlit: http://localhost:8501")
    print(f"   Documentation API: http://localhost:8000/docs")
    print(f"   Stats en direct: http://localhost:8000/stats")
    
    print(f"\n🎯 FONCTIONNALITÉS INTERFACE:")
    features = [
        "💬 Chat interactif avec l'IA expert",
        "🔍 Recherche sémantique avancée", 
        "📊 Statistiques en temps réel",
        "⚙️ Configuration flexible (LLM, méthodes)",
        "📱 Design responsive et moderne",
        "📚 Sources citées et vérifiables"
    ]
    
    for feature in features:
        print(f"   {feature}")
    
    print(f"\n🚀 Démarrage:")
    print(f"   ./start_services.sh")
    print(f"   ou manuellement: streamlit run streamlit_app.py")

if __name__ == "__main__":
    demo_interface()