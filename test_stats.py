#!/usr/bin/env python3
"""
Test rapide des stats de la base de données
"""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent))

from utils.logger import setup_logger
from database.supabase_client import DatabaseManager

def test_stats():
    """Teste les statistiques de la base"""
    setup_logger()
    
    print("🧪 Test des statistiques de la base de données")
    
    # Initialiser le gestionnaire de base
    db = DatabaseManager()
    
    # Tester les stats
    stats = db.get_stats()
    print(f"📊 Stats récupérées: {stats}")
    
    # Tester manuellement chaque table
    try:
        print("\n🔍 Tests manuels des tables:")
        
        # Test table plantes
        result = db.client.table('plantes').select('*', count='exact').limit(1).execute()
        print(f"  - Table plantes: count={result.count}, data_len={len(result.data or [])}")
        
        # Test table sections_plante
        result = db.client.table('sections_plante').select('*', count='exact').limit(1).execute()
        print(f"  - Table sections_plante: count={result.count}, data_len={len(result.data or [])}")
        
        # Test table sources
        result = db.client.table('sources').select('*', count='exact').limit(1).execute()
        print(f"  - Table sources: count={result.count}, data_len={len(result.data or [])}")
        
    except Exception as e:
        print(f"❌ Erreur lors du test manuel: {e}")

if __name__ == "__main__":
    test_stats()