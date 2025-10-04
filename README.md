# 🌿 Herboristerie RAG - Scraper VIDAL

Système de scraping et d'indexation de plantes médicinales pour la création d'un RAG (Retrieval-Augmented Generation) spécialisé en herboristerie.

## 📋 Table des matières

- [Fonctionnalités](#fonctionnalités)
- [Architecture](#architecture)
- [Installation](#installation)
- [Configuration](#configuration)
- [Utilisation](#utilisation)
- [Structure du projet](#structure-du-projet)

## ✨ Fonctionnalités

- ✅ Scraping automatique des plantes médicinales depuis VIDAL
- ✅ Extraction structurée en sections (origine, mécanisme, efficacité, utilisation)
- ✅ Stockage dans Supabase avec PostgreSQL + pgvector
- ✅ Génération d'embeddings vectoriels (modèles open-source multilingues)
- ✅ Recherche hybride (full-text + vectorielle)
- ✅ Système RAG complet pour répondre aux questions
- ✅ Mode interactif de questions/réponses
- ✅ Pipeline automatisé avec gestion d'erreurs
- ✅ Support futur pour PDFs et autres sources

## 🏗️ Architecture

```
┌─────────────┐
│   VIDAL     │ ──┐
│  (Website)  │   │
└─────────────┘   │
                  ├─→ ┌──────────────┐    ┌─────────────┐
┌─────────────┐   │   │   Scraper    │───→│  Supabase   │
│   PDFs      │ ──┤   │   Pipeline   │    │  (Postgres) │
└─────────────┘   │   └──────────────┘    └─────────────┘
                  │          ↓                    ↓
┌─────────────┐   │   ┌──────────────┐    ┌─────────────┐
│  Autres     │ ──┘   │  Embeddings  │    │  pgvector   │
│  Sources    │       │  (SentTrans) │    │   Index     │
└─────────────┘       └──────────────┘    └─────────────┘
```

## 🚀 Installation

### 1. Cloner et créer la structure

```bash
# Créer la structure du projet
chmod +x setup.sh
./setup.sh
```

### 2. Créer l'environnement virtuel

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate  # Windows
```

### 3. Installer les dépendances

```bash
pip install -r requirements.txt
```

### 4. Configurer Supabase

1. Créer un projet sur [Supabase](https://supabase.com)
2. Copier l'URL et la clé API
3. Exécuter le schéma SQL :
   - Ouvrir l'éditeur SQL dans Supabase
   - Copier le contenu de `database/migrations/001_init_schema.sql`
   - Exécuter le script

### 5. Configurer les variables d'environnement

```bash
cp .env.example .env
# Éditer .env avec vos credentials
```

Fichier `.env` :
```env
SUPABASE_URL=https://xxxxx.supabase.co
SUPABASE_KEY=votre_cle_anon_ici
LOG_LEVEL=INFO
REQUEST_DELAY=2
```

## ⚙️ Configuration

### Modèle d'embeddings

Par défaut, le projet utilise `paraphrase-multilingual-MiniLM-L12-v2` (384 dimensions).

Pour changer de modèle, modifier dans `.env` :
```env
EMBEDDING_MODEL=distiluse-base-multilingual-cased-v2
```

**Modèles recommandés pour le français :**
- `paraphrase-multilingual-MiniLM-L12-v2` (384 dim) - ⚡ Rapide
- `distiluse-base-multilingual-cased-v2` (512 dim) - 🎯 Équilibré
- `paraphrase-multilingual-mpnet-base-v2` (768 dim) - 🔬 Précis

⚠️ **Important :** Si vous changez de modèle, modifiez aussi la dimension dans le schéma SQL.

## 📖 Utilisation

### Tester la connexion

```bash
python main.py test
```

### Scraper une plante

```bash
python main.py scrape-one https://www.vidal.fr/parapharmacie/phytotherapie-plantes/ail-allium-sativum.html
```

### Scraper toutes les plantes (avec limite)

```bash
# Scraper 10 plantes
python main.py scrape-all --limit 10

# Scraper toutes les plantes
python main.py scrape-all
```

### Lister les plantes en base

```bash
python main.py list
```

### Afficher une plante

```bash
python main.py show "allium sativum"
```

### Options avancées

```bash
# Ne pas ignorer les plantes existantes
python main.py scrape-all --no-skip

# Activer le mode debug
python main.py --log-level DEBUG scrape-all
```

## 📁 Structure du projet

```
herboristerie-rag/
├── config/
│   ├── __init__.py
│   └── settings.py              # Configuration globale
├── scrapers/
│   ├── __init__.py
│   ├── base_scraper.py          # Classe abstraite
│   └── vidal_scraper.py         # Scraper VIDAL
├── database/
│   ├── __init__.py
│   ├── models.py                # Modèles Pydantic
│   ├── supabase_client.py       # Client Supabase
│   └── migrations/
│       └── 001_init_schema.sql  # Schéma initial
├── pipeline/
│   ├── __init__.py
│   └── scraping_pipeline.py     # Pipeline complet
├── utils/
│   ├── __init__.py
│   └── logger.py                # Configuration logging
├── logs/                        # Logs de l'application
├── data/                        # Données temporaires
├── .env                         # Variables d'environnement
├── requirements.txt             # Dépendances Python
├── setup.sh                     # Script de setup
├── main.py                      # Point d'entrée
└── README.md                    # Cette documentation
```

## 🗄️ Schéma de base de données

### Tables principales

- **sources** : Sources de données (VIDAL, PDFs, etc.)
- **plantes** : Catalogue des plantes médicinales
- **sections_plantes** : Sections de contenu (chunks pour RAG)
- **documents_pdf** : Documents PDF importés (futur)
- **chunks_pdf** : Chunks extraits des PDFs (futur)

### Recherche

Le système supporte :
- 🔍 **Recherche full-text** (PostgreSQL tsvector)
- 🎯 **Recherche vectorielle** (pgvector + cosine similarity)
- 🚀 **Recherche hybride** (combinaison des deux)

## 🔧 Développement

### Ajouter un nouveau scraper

1. Créer une classe héritant de `BaseScraper`
2. Implémenter `scrape_list()` et `scrape_item()`
3. Intégrer dans le pipeline

Exemple :
```python
from scrapers.base_scraper import BaseScraper

class MonScraper(BaseScraper):
    def scrape_list(self):
        # Retourner liste d'URLs
        pass
    
    def scrape_item(self, url):
        # Retourner dictionnaire de données
        pass
```

### Tests

```bash
# Tester le scraper
python scrapers/vidal_scraper.py

# Tester le pipeline
python pipeline/scraping_pipeline.py

# Tester la connexion Supabase
python database/supabase_client.py
```

## 📊 Statistiques

Après le scraping, vous pouvez voir les stats :

```bash
python main.py test
```

Output :
```
📊 Statistiques de la base:
  - Sources: 1
  - Plantes: 150
  - Sections: 600
```

## 🐛 Troubleshooting

### Erreur de connexion Supabase

Vérifier que :
- Le fichier `.env` est correctement configuré
- Les credentials Supabase sont valides
- L'extension `vector` est activée dans Supabase

### Erreur lors du scraping

- Vérifier la connexion internet
- Augmenter `REQUEST_DELAY` dans `.env`
- Vérifier que l'URL VIDAL est accessible

### Problème avec les embeddings

- Vérifier que le modèle est téléchargé
- Vérifier l'espace disque disponible
- Pour GPU : installer `torch` avec support CUDA

## 📝 Logs

Les logs sont stockés dans `logs/herboristerie.log` avec rotation quotidienne (conservation 30 jours).

## 🔜 Roadmap

- [ ] Génération d'embeddings automatique après scraping
- [ ] Support des PDFs
- [ ] Interface web pour la recherche
- [ ] API REST pour le RAG
- [ ] Support d'autres sources (Wikipedia, etc.)
- [ ] Export des données (CSV, JSON)

## 📄 Licence

Projet à usage personnel/éducatif. Respecter les conditions d'utilisation de VIDAL.

## 👤 Auteur

Développé pour la création d'un RAG d'herboristerie.

---

**Note :** Ce projet est en phase de collecte de données. La génération d'embeddings et l'intégration RAG complète seront ajoutées dans les prochaines versions.