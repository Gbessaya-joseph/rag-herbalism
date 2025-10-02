#!/bin/bash

# Script de création de la structure du projet

echo "🚀 Création de la structure du projet herboristerie-rag..."

# Créer les répertoires principaux
mkdir -p config
mkdir -p scrapers
mkdir -p database
mkdir -p database/migrations
mkdir -p processing
mkdir -p pipeline
mkdir -p utils
mkdir -p tests
mkdir -p logs
mkdir -p data/pdfs
mkdir -p data/temp

# Créer les fichiers __init__.py
touch config/__init__.py
touch scrapers/__init__.py
touch database/__init__.py
touch processing/__init__.py
touch pipeline/__init__.py
touch utils/__init__.py
touch tests/__init__.py

# Créer le fichier .env (vide)
touch .env

# Créer le .gitignore
cat > .gitignore << 'EOF'
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
env/
venv/
ENV/
build/
dist/
*.egg-info/

# Environment
.env
.env.local

# Logs
logs/
*.log

# Data
data/
*.db
*.sqlite

# IDE
.vscode/
.idea/
*.swp
*.swo

# OS
.DS_Store
Thumbs.db
EOF

echo "✅ Structure créée avec succès!"
echo ""
echo "📂 Structure du projet:"
tree -L 2 -I '__pycache__|*.pyc'