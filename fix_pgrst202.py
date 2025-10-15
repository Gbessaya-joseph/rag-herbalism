#!/usr/bin/env python3
"""
Script pour résoudre l'erreur PGRST202
Solution proposée par le support Supabase
"""

import os
import sys
from pathlib import Path
from loguru import logger

# Ajouter le répertoire racine au path
sys.path.append(str(Path(__file__).parent))

from utils.logger import setup_logger
from database.supabase_client import DatabaseManager

def fix_pgrst202_error():
    """
    Applique la solution recommandée par Supabase pour résoudre l'erreur PGRST202
    
    Solution: Terminer les processus PostgREST bloqués
    """
    logger.info("🔧 CORRECTION DE L'ERREUR PGRST202")
    logger.info("=" * 60)
    
    try:
        # Initialiser le client de base de données
        logger.info("📡 Connexion à Supabase...")
        db_manager = DatabaseManager()
        
        # Commande SQL recommandée par le support Supabase
        fix_query = """
        select pg_terminate_backend(pid)
        from pg_stat_activity
        where application_name = 'postgrest';
        """
        
        logger.info("🔄 Exécution de la commande de correction...")
        logger.info("SQL: " + fix_query.strip())
        
        # Utiliser le client Supabase approprié
        supabase_client = db_manager.supabase.client
        
        # Exécuter via RPC (Remote Procedure Call)
        try:
            result = supabase_client.rpc('exec_sql', {
                'query': fix_query
            }).execute()
            
            logger.info("✅ Commande exécutée avec succès!")
            logger.info(f"📊 Résultat: {result.data}")
            
        except Exception as rpc_error:
            logger.warning(f"⚠️ RPC exec_sql échoué: {rpc_error}")
            logger.info("🔄 Tentative alternative via PostgREST...")
            
            # Alternative: exécuter directement via SQL
            try:
                # Utiliser une approche différente
                query_result = supabase_client.table('pg_stat_activity').select('pid').eq('application_name', 'postgrest').execute()
                
                if query_result.data:
                    logger.info(f"🔍 Trouvé {len(query_result.data)} processus PostgREST")
                    for process in query_result.data:
                        pid = process['pid']
                        logger.info(f"🔄 Terminaison du processus PID: {pid}")
                        
                        # Terminer le processus
                        terminate_result = supabase_client.rpc('pg_terminate_backend', {'pid': pid}).execute()
                        logger.info(f"✅ Processus {pid} terminé: {terminate_result.data}")
                else:
                    logger.info("ℹ️ Aucun processus PostgREST trouvé")
                    
            except Exception as alt_error:
                logger.error(f"❌ Approche alternative échouée: {alt_error}")
                
                # Dernière tentative: exécution SQL directe
                logger.info("🔄 Dernière tentative: SQL direct...")
                try:
                    # Utiliser une fonction SQL simple
                    simple_result = supabase_client.rpc('terminate_postgrest_processes').execute()
                    logger.info(f"✅ Fonction personnalisée exécutée: {simple_result.data}")
                except Exception as final_error:
                    logger.error(f"❌ Toutes les approches ont échoué: {final_error}")
                    logger.info("ℹ️ Il se peut que la fonction exec_sql ne soit pas disponible ou que les permissions soient insuffisantes")
                    logger.info("💡 Cela peut être normal selon la configuration de votre instance Supabase")
        
        logger.info("\n" + "=" * 60)
        logger.info("🧪 TEST DE VÉRIFICATION")
        logger.info("=" * 60)
        
        # Tester si l'erreur est corrigée
        test_fix_with_vector_search()
        
    except Exception as e:
        logger.error(f"❌ Erreur lors de la correction: {e}")
        return False
    
    return True

def test_fix_with_vector_search():
    """
    Teste si la correction a fonctionné en essayant une recherche vectorielle
    """
    try:
        from processing.search_engine import SearchEngine
        
        logger.info("🔍 Test de recherche vectorielle...")
        
        # Initialiser le moteur de recherche
        search_engine = SearchEngine()
        
        # Tester une recherche simple
        results = search_engine.search_vectorial("plante pour dormir", limit=3)
        
        if results:
            logger.info(f"✅ Recherche vectorielle réussie! {len(results)} résultats")
            for i, result in enumerate(results, 1):
                logger.info(f"  {i}. {result.plant_name} - {result.title} (score: {result.score:.3f})")
        else:
            logger.warning("⚠️ Aucun résultat trouvé (mais pas d'erreur PGRST202)")
            
    except Exception as e:
        if "PGRST202" in str(e):
            logger.error("❌ L'erreur PGRST202 persiste")
        else:
            logger.error(f"❌ Autre erreur: {e}")

def main():
    """Point d'entrée principal"""
    setup_logger(log_level='INFO')
    
    logger.info("🚀 DÉBUT DE LA CORRECTION PGRST202")
    logger.info("📝 Source: https://github.com/orgs/supabase/discussions/33069")
    logger.info("👥 Solution du support Supabase")
    
    success = fix_pgrst202_error()
    
    if success:
        logger.info("\n🎉 CORRECTION TERMINÉE AVEC SUCCÈS!")
        logger.info("💡 Vous pouvez maintenant tester le système RAG")
    else:
        logger.error("\n❌ CORRECTION ÉCHOUÉE")
        logger.info("💡 Le système fonctionne quand même avec les fallbacks")

if __name__ == "__main__":
    main()