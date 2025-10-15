# 🌿 Herboristerie RAG - Interface Streamlit

Une interface web moderne et intuitive pour exploiter la base de connaissances sur les plantes médicinales via l'IA.

## 🚀 Démarrage Rapide

### Méthode 1: Script automatique (Recommandée)
```bash
# Démarrer API + Streamlit automatiquement
./start_services.sh
```

### Méthode 2: Démarrage manuel
```bash
# Terminal 1: API
conda activate rag_conda_env
python -m uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2: Streamlit  
conda activate rag_conda_env
streamlit run streamlit_app.py --server.port 8501
```

## 🎯 Accès aux interfaces

| Service | URL | Description |
|---------|-----|-------------|
| **🌐 Interface Streamlit** | http://localhost:8501 | Interface utilisateur principale |
| **📡 API FastAPI** | http://localhost:8000 | API REST backend |
| **📚 Documentation API** | http://localhost:8000/docs | Swagger/OpenAPI docs |
| **📊 Stats API** | http://localhost:8000/stats | Statistiques de la base |

## 📱 Fonctionnalités de l'Interface

### 🏠 Page d'Accueil & Stats
- **📊 Statistiques en temps réel** de la base de connaissances
- **64 plantes** médicinales disponibles
- **320 sections** détaillées avec **100% d'embeddings IA**
- **Graphiques de progression** et métriques visuelles

### 💬 Assistant RAG IA
- **Chat interactif** avec l'expert IA en herboristerie
- **Réponses contextuelles** basées sur la recherche vectorielle
- **Sources citées** pour chaque réponse
- **Historique de conversation** persistant
- **Configuration flexible** (avec/sans LLM, méthodes de recherche)

#### Exemple de questions :
- *"Comment utiliser la valériane pour dormir ?"*
- *"Quelle plante pour réduire le cholestérol ?"*  
- *"Dosage et précautions pour l'échinacée ?"*
- *"Plantes pour l'anxiété et le stress ?"*

### 🔍 Recherche Avancée
- **Recherche sémantique** via embeddings IA
- **Recherche hybride** (vectorielle + mots-clés)
- **Filtrage par plantes** et types de sections
- **Scoring de pertinence** pour chaque résultat
- **Aperçu du contenu** avec mise en forme

### ⚙️ Configuration
- **Test de connexion API** en temps réel
- **Paramètres système** et informations de debug
- **Thème et apparence** (via paramètres Streamlit)

## 🛠 Architecture Technique

```
┌─────────────────┐    HTTP/JSON    ┌──────────────────┐
│   Streamlit     │ ◄─────────────► │    FastAPI       │
│   Interface     │                 │    API           │
│   (Port 8501)   │                 │   (Port 8000)    │
└─────────────────┘                 └──────────────────┘
         │                                     │
         │                                     ▼
         └──────────── Supabase ◄─────── RAG System
                      Database           + LLM (Claude/GPT)
                                        + Embeddings (ST)
```

## 🎨 Interface Utilisateur

### Design Moderne
- **🌿 Palette verte** inspirée de la nature
- **Cards responsive** avec ombres et bordures
- **Navigation intuitive** via sidebar
- **CSS personnalisé** pour une expérience optimale

### Composants Interactifs
- **Métriques animées** pour les statistiques
- **Barres de progression** pour la couverture IA
- **Chat en temps réel** avec typing indicators
- **Expandeurs** pour les sources et détails
- **Badges colorés** pour les métadonnées

## 🔧 Paramètres de Recherche

| Méthode | Description | Usage Recommandé |
|---------|-------------|------------------|
| **Hybrid** | Combine vectoriel + mots-clés | Questions complexes, recherche générale |
| **Vectorial** | Recherche sémantique pure | Concepts abstraits, synonymes |
| **Fulltext** | Recherche par mots-clés | Noms exacts, termes spécifiques |

## 📊 Métriques et Stats

- **Total Plantes**: 64 plantes médicinales référencées
- **Sections Détaillées**: 320 sections (usages, dosages, précautions)
- **Embeddings IA**: 100% de couverture pour recherche sémantique
- **Sources**: Base de données expertement constituée

## 🚨 Résolution de Problèmes

### API non accessible (localhost:8000)
```bash
# Vérifier l'API
curl http://localhost:8000/stats

# Redémarrer l'API si nécessaire
conda activate rag_conda_env
python -m uvicorn api.main:app --port 8000 --reload
```

### Interface Streamlit non accessible (localhost:8501)
```bash
# Vérifier les processus Streamlit
ps aux | grep streamlit

# Redémarrer Streamlit
conda activate rag_conda_env
streamlit run streamlit_app.py --server.port 8501
```

### Problèmes de dépendances
```bash
# Réinstaller les dépendances Streamlit
pip install -r requirements_streamlit.txt

# Ou individuellement
pip install streamlit requests plotly altair
```

## 🔗 Endpoints API Utilisés

| Endpoint | Méthode | Description |
|----------|---------|-------------|
| `/stats` | GET | Statistiques de la base |
| `/ask` | POST | Questions RAG avec IA |
| `/search` | POST | Recherche dans les plantes |

## 💡 Conseils d'Utilisation

### Pour les Questions RAG
1. **Soyez spécifiques** : "Comment utiliser X pour Y ?"
2. **Mentionnez l'usage** : "plante pour dormir", "réduire l'inflammation"
3. **Activez le LLM** pour des réponses structurées et expertes

### Pour la Recherche
1. **Utilisez "hybrid"** pour la plupart des cas
2. **Variez les termes** : "valériane", "troubles du sommeil", "insomnie"
3. **Ajustez la limite** selon vos besoins (5-20 résultats)

## 🎯 Prochaines Fonctionnalités

- [ ] **Export PDF** des réponses
- [ ] **Favoris** et historique persistant
- [ ] **Mode comparaison** entre plantes
- [ ] **Graphiques** de relations entre plantes
- [ ] **API publique** avec authentification

---

**🌿 Herboristerie RAG** - Intelligence Artificielle au service de la Phytothérapie