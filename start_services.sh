#!/bin/bash
# Script de lancement pour l'API et Streamlit

set -e

# Configuration
API_PORT=8000
STREAMLIT_PORT=8501
PROJECT_DIR="/run/media/joseph/data/Python/RAG/herbalist"

echo "🚀 Lancement du système Herboristerie RAG"
echo "=========================================="

# Fonction de nettoyage
cleanup() {
    echo "🛑 Arrêt des services..."
    pkill -f "uvicorn api.main" 2>/dev/null || true
    pkill -f "streamlit run" 2>/dev/null || true
    exit 0
}

# Capturer Ctrl+C
trap cleanup INT TERM

# Se placer dans le répertoire du projet
cd "$PROJECT_DIR"

# Activer l'environnement conda
source /home/joseph/.conda/etc/profile.d/conda.sh
conda activate rag_conda_env

echo "📡 Démarrage de l'API FastAPI sur le port $API_PORT..."
nohup python -m uvicorn api.main:app --host 0.0.0.0 --port $API_PORT --reload > api.log 2>&1 &
API_PID=$!

# Attendre que l'API soit prête
echo "⏳ Attente du démarrage de l'API..."
for i in {1..10}; do
    if curl -s http://localhost:$API_PORT/stats > /dev/null 2>&1; then
        echo "✅ API démarrée avec succès !"
        break
    fi
    sleep 1
    if [ $i -eq 10 ]; then
        echo "❌ Échec du démarrage de l'API"
        exit 1
    fi
done

echo "🌐 Démarrage de l'interface Streamlit sur le port $STREAMLIT_PORT..."
nohup streamlit run streamlit_app.py --server.port $STREAMLIT_PORT --server.address 0.0.0.0 > streamlit.log 2>&1 &
STREAMLIT_PID=$!

# Attendre que Streamlit soit prêt
echo "⏳ Attente du démarrage de Streamlit..."
sleep 3

echo ""
echo "🎉 Système démarré avec succès !"
echo "================================="
echo "📡 API FastAPI: http://localhost:$API_PORT"
echo "   - Documentation: http://localhost:$API_PORT/docs"
echo "   - Stats: http://localhost:$API_PORT/stats"
echo ""
echo "🌐 Interface Streamlit: http://localhost:$STREAMLIT_PORT"
echo ""
echo "📋 Logs:"
echo "   - API: tail -f $PROJECT_DIR/api.log"
echo "   - Streamlit: tail -f $PROJECT_DIR/streamlit.log"
echo ""
echo "🛑 Pour arrêter: Ctrl+C"
echo ""

# Garder le script en vie
wait