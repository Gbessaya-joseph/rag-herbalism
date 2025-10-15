import streamlit as st
import requests
import json
from typing import Optional, Dict, Any, List
import time

# Configuration de la page
st.set_page_config(
    page_title="Herboristerie RAG",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Configuration de l'API
API_BASE_URL = "http://localhost:8000"

class RAGClient:
    """Client pour l'API RAG"""
    
    def __init__(self, base_url: str = API_BASE_URL):
        self.base_url = base_url
    
    def get_stats(self) -> Optional[Dict[str, Any]]:
        """Récupère les statistiques de la base"""
        try:
            response = requests.get(f"{self.base_url}/stats")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            st.error(f"❌ Erreur lors de la récupération des stats: {e}")
            return None
    
    def ask_question(self, question: str, method: str = "hybrid", use_llm: bool = True) -> Optional[Dict[str, Any]]:
        """Pose une question au système RAG"""
        try:
            payload = {
                "question": question,
                "search_method": method,
                "use_llm": use_llm
            }
            
            response = requests.post(
                f"{self.base_url}/ask",
                json=payload,
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            st.error(f"❌ Erreur lors de la question: {e}")
            return None
    
    def search(self, query: str, method: str = "hybrid", limit: int = 10) -> Optional[List[Dict[str, Any]]]:
        """Effectue une recherche simple"""
        try:
            payload = {
                "query": query,
                "method": method,
                "limit": limit
            }
            
            response = requests.post(
                f"{self.base_url}/search",
                json=payload,
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            st.error(f"❌ Erreur lors de la recherche: {e}")
            return None

# CSS personnalisé pour le style
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(90deg, #2E7D32, #4CAF50);
        padding: 2rem;
        border-radius: 10px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
    }
    
    .stat-card {
        background: white;
        padding: 1.5rem;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        border-left: 4px solid #4CAF50;
        margin: 0.5rem 0;
    }
    
    .question-box {
        background: #F8F9FA;
        padding: 1rem;
        border-radius: 8px;
        border: 1px solid #E0E0E0;
        margin: 1rem 0;
    }
    
    .answer-box {
        background: #E8F5E8;
        padding: 1.5rem;
        border-radius: 8px;
        border-left: 4px solid #4CAF50;
        margin: 1rem 0;
    }
    
    .source-item {
        background: #F5F5F5;
        padding: 0.8rem;
        border-radius: 6px;
        margin: 0.3rem 0;
        border-left: 3px solid #81C784;
    }
    
    .search-method {
        background: #E3F2FD;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        display: inline-block;
        margin: 0.2rem;
        font-size: 0.8rem;
    }
</style>
""", unsafe_allow_html=True)

def main():
    """Interface principale"""
    
    # Header principal
    st.markdown("""
    <div class="main-header">
        <h1>🌿 Herboristerie RAG</h1>
        <p>Intelligence Artificielle pour la Phytothérapie</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Initialiser le client RAG
    client = RAGClient()
    
    # Sidebar pour la navigation
    st.sidebar.title("🧭 Navigation")
    page = st.sidebar.selectbox(
        "Choisir une page",
        ["🏠 Accueil & Stats", "💬 Assistant RAG", "🔍 Recherche", "⚙️ Configuration"]
    )
    
    if page == "🏠 Accueil & Stats":
        show_home_page(client)
    elif page == "💬 Assistant RAG":
        show_chat_page(client)
    elif page == "🔍 Recherche":
        show_search_page(client)
    elif page == "⚙️ Configuration":
        show_config_page()

def show_home_page(client: RAGClient):
    """Page d'accueil avec les statistiques"""
    
    st.header("📊 Statistiques de la Base de Connaissances")
    
    # Récupérer les stats
    with st.spinner("🔄 Chargement des statistiques..."):
        stats = client.get_stats()
    
    if stats:
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.markdown(f"""
            <div class="stat-card">
                <h3>🌱 {stats['total_plantes']}</h3>
                <p>Plantes Médicinales</p>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            st.markdown(f"""
            <div class="stat-card">
                <h3>📚 {stats['total_sections']}</h3>
                <p>Sections Détaillées</p>
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            st.markdown(f"""
            <div class="stat-card">
                <h3>🔗 {stats['sections_avec_embeddings']}</h3>
                <p>Embeddings Générés</p>
            </div>
            """, unsafe_allow_html=True)
        
        with col4:
            st.markdown(f"""
            <div class="stat-card">
                <h3>✨ {stats['pourcentage_embeddings']:.1f}%</h3>
                <p>Couverture IA</p>
            </div>
            """, unsafe_allow_html=True)
        
        # Graphique de progression
        st.subheader("📈 Couverture des Embeddings")
        progress = stats['pourcentage_embeddings'] / 100.0
        st.progress(progress)
        st.write(f"**{stats['sections_avec_embeddings']}** sur **{stats['total_sections']}** sections ont des embeddings générés")
        
    else:
        st.error("❌ Impossible de récupérer les statistiques de la base")
    
    # Section d'aide
    st.header("🎯 Comment utiliser l'Assistant RAG")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        ### 💬 Assistant RAG
        - Posez vos questions en langage naturel
        - Obtenez des réponses expertes avec sources
        - Choisissez entre différents modes de recherche
        """)
    
    with col2:
        st.markdown("""
        ### 🔍 Recherche
        - Recherche vectorielle intelligente
        - Recherche par mots-clés
        - Filtrage par plantes spécifiques
        """)

def show_chat_page(client: RAGClient):
    """Page de chat avec l'assistant RAG"""
    
    st.header("💬 Assistant Herboriste IA")
    
    # Configuration dans la sidebar
    st.sidebar.subheader("⚙️ Paramètres")
    
    use_llm = st.sidebar.toggle("🤖 Utiliser l'IA (LLM)", value=True)
    search_method = st.sidebar.selectbox(
        "🔍 Méthode de recherche",
        ["hybrid", "vectorial", "fulltext"],
        help="🔀 Hybrid: combine vectoriel + texte\n🧠 Vectorial: recherche sémantique IA\n🔍 Fulltext: recherche par mots-clés"
    )
    
    # Interface de chat
    if "messages" not in st.session_state:
        st.session_state.messages = []
    
    # Afficher l'historique des messages
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    
    # Zone de saisie
    if prompt := st.chat_input("Posez votre question sur les plantes médicinales..."):
        
        # Ajouter la question utilisateur
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        
        # Réponse de l'assistant
        with st.chat_message("assistant"):
            with st.spinner("🌿 Recherche dans la base de connaissances..."):
                response = client.ask_question(prompt, method=search_method, use_llm=use_llm)
            
            if response:
                # Afficher la réponse
                st.markdown(f"**Réponse:**")
                st.markdown(response['answer'])
                
                # Afficher les métadonnées
                col1, col2, col3 = st.columns(3)
                with col1:
                    method_badge = f'<span class="search-method">🔍 {response["metadata"]["search_method"]}</span>'
                    st.markdown(method_badge, unsafe_allow_html=True)
                
                with col2:
                    llm_badge = f'<span class="search-method">🤖 {"LLM" if response["metadata"]["llm_used"] else "Fallback"}</span>'
                    st.markdown(llm_badge, unsafe_allow_html=True)
                
                with col3:
                    sources_badge = f'<span class="search-method">📚 {len(response["sources"])} sources</span>'
                    st.markdown(sources_badge, unsafe_allow_html=True)
                
                # Afficher les sources
                if response['sources']:
                    with st.expander(f"📚 Voir les {len(response['sources'])} sources"):
                        for i, source in enumerate(response['sources'], 1):
                            st.markdown(f"""
                            <div class="source-item">
                                <strong>{i}. {source.get('plante_nom', source.get('plant_name', 'N/A'))}</strong><br>
                                <em>{source.get('section_titre', source.get('section_title', 'N/A'))}</em><br>
                                Score: {source.get('score', 0):.3f} • Type: {source.get('section_type', 'N/A')}
                            </div>
                            """, unsafe_allow_html=True)
                
                # Ajouter la réponse à l'historique
                full_response = f"{response['answer']}\n\n*Sources: {len(response['sources'])} • Méthode: {response['metadata']['search_method']}*"
                st.session_state.messages.append({"role": "assistant", "content": full_response})
            
            else:
                st.error("❌ Erreur lors de la génération de la réponse")
    
    # Bouton pour effacer l'historique
    if st.sidebar.button("🗑️ Effacer l'historique"):
        st.session_state.messages = []
        st.rerun()

def show_search_page(client: RAGClient):
    """Page de recherche simple"""
    
    st.header("🔍 Recherche dans la Base de Connaissances")
    
    # Interface de recherche
    col1, col2 = st.columns([3, 1])
    
    with col1:
        query = st.text_input("🔍 Rechercher une plante ou une information...", 
                             placeholder="Ex: valériane pour dormir, ail cholestérol, etc.")
    
    with col2:
        search_method = st.selectbox("Méthode", ["hybrid", "vectorial", "fulltext"])
    
    limit = st.slider("📊 Nombre de résultats", 1, 20, 10)
    
    if query and st.button("🚀 Rechercher", type="primary"):
        with st.spinner("🔍 Recherche en cours..."):
            results = client.search(query, method=search_method, limit=limit)
        
        if results and len(results) > 0:
            st.success(f"✅ {len(results)} résultats trouvés")
            
            for i, result in enumerate(results, 1):
                with st.container():
                    col1, col2 = st.columns([3, 1])
                    
                    with col1:
                        st.markdown(f"""
                        ### {i}. 🌱 {result['plante_nom']}
                        **{result['titre']}**
                        
                        {result['contenu'][:300]}...
                        """)
                    
                    with col2:
                        st.metric("Score", f"{result.get('score', 0):.3f}")
                        st.write(f"Type: {result['section_type']}")
                    
                    st.divider()
        
        elif results:
            st.warning("🤷‍♂️ Aucun résultat trouvé pour cette recherche")
        else:
            st.error("❌ Erreur lors de la recherche")

def show_config_page():
    """Page de configuration"""
    
    st.header("⚙️ Configuration")
    
    st.subheader("🔗 Configuration API")
    
    # Configuration de l'API
    api_url = st.text_input("URL de l'API", value=API_BASE_URL)
    
    if st.button("🧪 Tester la connexion"):
        try:
            response = requests.get(f"{api_url}/stats", timeout=5)
            if response.status_code == 200:
                st.success("✅ Connexion API réussie!")
            else:
                st.error(f"❌ Erreur API: {response.status_code}")
        except Exception as e:
            st.error(f"❌ Impossible de se connecter à l'API: {e}")
    
    st.subheader("📊 Informations Système")
    
    # Informations sur le système
    system_info = {
        "Version Streamlit": st.__version__,
        "URL API": api_url,
        "Mode Debug": "Activé" if st.get_option("global.developmentMode") else "Désactivé"
    }
    
    for key, value in system_info.items():
        st.text(f"{key}: {value}")
    
    st.subheader("🎨 Thème et Apparence")
    
    # Options d'apparence
    st.selectbox("Thème", ["Clair", "Sombre", "Auto"], disabled=True, help="Utilisez les paramètres de Streamlit")
    
    st.subheader("ℹ️ À Propos")
    
    st.markdown("""
    ### 🌿 Herboristerie RAG
    
    Cette application utilise un système RAG (Retrieval-Augmented Generation) 
    pour fournir des informations précises sur les plantes médicinales.
    
    **Fonctionnalités:**
    - 🤖 Assistant IA conversationnel
    - 🔍 Recherche vectorielle intelligente
    - 📚 Base de 64+ plantes médicinales
    - 🔬 320+ sections détaillées
    - ✨ Embeddings IA pour recherche sémantique
    
    **Technologies:**
    - Streamlit pour l'interface
    - FastAPI pour l'API backend  
    - Supabase pour la base de données
    - OpenAI/Anthropic pour l'IA
    - Sentence Transformers pour les embeddings
    """)

if __name__ == "__main__":
    main()