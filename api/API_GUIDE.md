# 🌐 Guide API REST - Herboristerie RAG

## 🚀 Démarrage

### Installation

```bash
# Installer les dépendances
pip install fastapi uvicorn[standard]

# Ou depuis requirements.txt
pip install -r requirements.txt
```

### Lancer l'API

```bash
# Depuis le répertoire api/
cd api
python main.py

# Ou avec uvicorn directement
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

L'API sera accessible sur :
- 🌐 **URL** : http://localhost:8000
- 📚 **Documentation interactive** : http://localhost:8000/docs
- 📖 **ReDoc** : http://localhost:8000/redoc

## 📡 Endpoints

### 1. Health Check

```http
GET /health
```

**Réponse** :
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "database_connected": true,
  "llm_available": true,
  "embeddings_model": "paraphrase-multilingual-MiniLM-L12-v2"
}
```

### 2. Statistiques

```http
GET /stats
```

**Réponse** :
```json
{