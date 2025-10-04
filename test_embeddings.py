"""
Fichier: test_embeddings.py (À LA RACINE)
Test de la génération d'embeddings et de la recherche
"""

from utils.logger import setup_logger
from processing.embeddings_generator import EmbeddingGenerator
from database.supabase_client import DatabaseManager
from loguru import logger

def test_embedding_generation():
    """Test de génération d'embeddings"""
    setup_logger()
    
    logger.info("🧪 Test de génération d'embeddings")
    
    # Initialiser le générateur
    generator = EmbeddingGenerator()
    
    # Tester sur quelques textes
    texts = [
        "L'ail améliore la circulation sanguine et réduit le cholestérol",
        "Le thym a des propriétés antiseptiques et antibactériennes",
        "La camomille aide à la relaxation et favorise le sommeil",
        "Le gingembre soulage les nausées et a des effets anti-inflammatoires"
    ]
    
    logger.info(f"\n📝 Génération d'embeddings pour {len(texts)} textes...")
    embeddings = generator.generate_embeddings_batch(texts, show_progress=True)
    
    logger.info(f"\n✅ {len(embeddings)} embeddings générés")
    logger.info(f"📐 Dimension: {len(embeddings[0])}")
    
    # Tester les similarités
    logger.info("\n📊 Calcul des similarités:")
    
    query = "plante pour le système cardiovasculaire"
    query_embedding = generator.generate_embedding(query)
    
    logger.info(f"\n🔍 Requête: '{query}'")
    logger.info("\nSimilarités avec les plantes:")
    
    for i, text in enumerate(texts):
        sim = generator.similarity(query_embedding, embeddings[i])
        logger.info(f"  {i+1}. {text[:60]}... → Similarité: {sim:.3f}")
    
    # Trouver les plus similaires
    most_similar = generator.find_most_similar(query_embedding, embeddings, top_k=2)
    
    logger.info(f"\n🏆 Top 2 résultats:")
    for idx, score in most_similar:
        logger.info(f"  {idx+1}. Score: {score:.3f} - {texts[idx][:60]}...")


def test_database_embeddings():
    """Test des embeddings dans la base"""
    setup_logger()
    
    logger.info("🧪 Test des embeddings en base de données")
    
    db = DatabaseManager()
    
    # Récupérer une section avec embedding
    result = db.client.table('sections_plantes')\
        .select("*, plantes!inner(nom_commun, nom_scientifique)")\
        .not_.is_('embedding', 'null')\
        .limit(1)\
        .execute()
    
    if not result.data:
        logger.warning("⚠️ Aucune section avec embedding trouvée")
        logger.info("💡 Exécutez: python main.py generate-embeddings --limit 10")
        return
    
    section = result.data[0]
    plante = section['plantes']
    
    logger.info(f"\n🌿 Plante: {plante['nom_commun']} ({plante['nom_scientifique']})")
    logger.info(f"📄 Section: {section['titre']}")
    logger.info(f"📐 Embedding: {len(section['embedding'])} dimensions")
    logger.info(f"✅ Embedding présent et valide")
    
    # Tester une recherche simple
    logger.info("\n🔍 Test de recherche...")
    
    generator = EmbeddingGenerator()
    query = "propriétés médicinales cardiovasculaires"
    query_embedding = generator.generate_embedding(query)
    
    # Récupérer quelques sections avec embeddings
    results = db.client.table('sections_plantes')\
        .select("*, plantes!inner(nom_commun)")\
        .not_.is_('embedding', 'null')\
        .limit(10)\
        .execute()
    
    if results.data:
        logger.info(f"\n📊 Comparaison avec {len(results.data)} sections:")
        
        similarities = []
        for r in results.data:
            sim = generator.similarity(query_embedding, r['embedding'])
            similarities.append((r['plantes']['nom_commun'], r['titre'], sim))
        
        # Trier par similarité
        similarities.sort(key=lambda x: x[2], reverse=True)
        
        logger.info(f"\nTop 5 sections pour '{query}':")
        for i, (plante, titre, sim) in enumerate(similarities[:5], 1):
            logger.info(f"  {i}. {plante} - {titre[:40]}... (similarité: {sim:.3f})")


if __name__ == "__main__":
    logger.info("=" * 60)
    logger.info("TEST 1: Génération d'embeddings")
    logger.info("=" * 60)
    test_embedding_generation()
    
    logger.info("\n\n" + "=" * 60)
    logger.info("TEST 2: Embeddings en base de données")
    logger.info("=" * 60)
    test_database_embeddings()
    
    logger.info("\n\n✅ Tests terminés!")