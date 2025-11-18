"""
Fichier: test_pdf.py (À LA RACINE)
Tests du système de traitement des PDFs
"""

from pathlib import Path
from utils.logger import setup_logger
from processing.pdf_processor import PDFProcessor
from pipeline.pdf_pipeline import PDFPipeline
from loguru import logger


def test_pdf_extraction():
    """Test de l'extraction de texte"""
    logger.info("=" * 60)
    logger.info("TEST 1: Extraction de texte PDF")
    logger.info("=" * 60)
    
    processor = PDFProcessor()
    
    # Chercher un PDF de test
    test_pdf = Path("data/pdfs/herbiers/la-pharmacopee-des-plantes-medicinales-de-lafrique-de-louestok.pdf")
    
    if not test_pdf.exists():
        logger.warning("⚠️ PDF de test non trouvé")
        logger.info("💡 Placez un PDF dans data/pdfs/test.pdf")
        return False
    
    try:
        # Extraire
        document = processor.extract_text(test_pdf)
        
        logger.info(f"✅ Extraction réussie")
        logger.info(f"📄 Fichier: {document.nom_fichier}")
        logger.info(f"📊 Pages: {document.nombre_pages}")
        logger.info(f"📏 Taille: {document.metadata['taille_fichier']} bytes")
        
        # Afficher un extrait de la première page
        if document.pages:
            logger.info(f"\n📖 Extrait de la page 1:")
            logger.info(document.pages[0].texte[:300] + "...")
        
        return True
    except Exception as e:
        logger.error(f"❌ Erreur: {e}")
        return False


def test_pdf_analysis():
    """Test de l'analyse structurelle"""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 2: Analyse structurelle")
    logger.info("=" * 60)
    
    processor = PDFProcessor()
    test_pdf = Path("data/pdfs/herbiers/la-pharmacopee-des-plantes-medicinales-de-lafrique-de-louestok.pdf")
    
    if not test_pdf.exists():
        logger.warning("⚠️ PDF de test non trouvé")
        return False
    
    try:
        document = processor.extract_text(test_pdf)
        analysis = processor.analyze_document_structure(document)
        
        logger.info(f"✅ Analyse terminée")
        logger.info(f"\n📈 Statistiques:")
        logger.info(f"  Mots: {analysis['nombre_mots']}")
        logger.info(f"  Caractères: {analysis['nombre_caracteres']}")
        logger.info(f"  Mots/page: {analysis['mots_par_page']}")
        logger.info(f"  Sections détectées: {analysis['sections_detectees']}")
        logger.info(f"  Plantes mentionnées: {analysis['plantes_mentionnees']}")
        
        if analysis['sections']:
            logger.info(f"\n📋 Sections trouvées:")
            for i, section in enumerate(analysis['sections'][:5], 1):
                logger.info(f"  {i}. {section}")
        
        if analysis['plantes']:
            logger.info(f"\n🌿 Plantes trouvées:")
            for i, plante in enumerate(analysis['plantes'][:10], 1):
                logger.info(f"  {i}. {plante}")
        
        return True
    except Exception as e:
        logger.error(f"❌ Erreur: {e}")
        return False


def test_pdf_chunking():
    """Test du découpage en chunks"""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 3: Découpage en chunks")
    logger.info("=" * 60)
    
    processor = PDFProcessor()
    test_pdf = Path("data/pdfs/herbiers/la-pharmacopee-des-plantes-medicinales-de-lafrique-de-louestok.pdf")
    
    if not test_pdf.exists():
        logger.warning("⚠️ PDF de test non trouvé")
        return False
    
    try:
        document = processor.extract_text(test_pdf)
        
        # Test par chunks
        logger.info("\n🔹 Découpage par chunks (800 caractères):")
        chunks = processor.chunk_document(
            document,
            chunk_size=800,
            overlap=100,
            by_page=False
        )
        logger.info(f"  Chunks créés: {len(chunks)}")
        
        if chunks:
            logger.info(f"  Premier chunk ({len(chunks[0]['texte'])} caractères):")
            logger.info(f"  {chunks[0]['texte'][:200]}...")
        
        # Test par pages
        logger.info("\n🔹 Découpage par pages:")
        chunks_pages = processor.chunk_document(
            document,
            by_page=True
        )
        logger.info(f"  Chunks créés: {len(chunks_pages)}")
        
        return True
    except Exception as e:
        logger.error(f"❌ Erreur: {e}")
        return False


def test_pdf_import():
    """Test de l'import complet dans la base"""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 4: Import dans la base")
    logger.info("=" * 60)
    
    pipeline = PDFPipeline()
    test_pdf = Path("data/pdfs/herbiers/la-pharmacopee-des-plantes-medicinales-de-lafrique-de-louestok.pdf")
    
    if not test_pdf.exists():
        logger.warning("⚠️ PDF de test non trouvé")
        return False
    
    try:
        stats = pipeline.import_pdf(
            test_pdf,
            chunk_size=800,
            overlap=100,
            generate_embeddings=False  # Rapide pour le test
        )
        
        if stats['success']:
            logger.info(f"✅ Import réussi!")
            logger.info(f"  Document ID: {stats['document_id']}")
            logger.info(f"  Chunks: {stats['chunks_created']}")
            logger.info(f"  Embeddings: {stats['embeddings_generated']}")
            return True
        else:
            logger.error(f"❌ Import échoué: {stats.get('error')}")
            return False
            
    except Exception as e:
        logger.error(f"❌ Erreur: {e}")
        return False


def test_list_pdfs():
    """Test du listing des PDFs"""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 5: Liste des PDFs")
    logger.info("=" * 60)
    
    pipeline = PDFPipeline()
    
    try:
        pdfs = pipeline.list_imported_pdfs()
        
        logger.info(f"✅ {len(pdfs)} PDFs trouvés")
        
        for i, pdf in enumerate(pdfs[:5], 1):
            logger.info(f"\n{i}. {pdf['nom_fichier']}")
            logger.info(f"   ID: {pdf['id']}")
            logger.info(f"   Pages: {pdf['nombre_pages']}")
            logger.info(f"   Statut: {pdf['statut_extraction']}")
            
            # Compter les chunks
            chunks = pipeline.get_pdf_chunks(pdf['id'])
            logger.info(f"   Chunks: {len(chunks)}")
        
        return True
    except Exception as e:
        logger.error(f"❌ Erreur: {e}")
        return False


def run_all_tests():
    """Exécute tous les tests"""
    setup_logger(log_level='INFO')
    
    logger.info("🧪 TESTS DU SYSTÈME PDF")
    logger.info("=" * 60)
    
    tests = [
        ("Extraction de texte", test_pdf_extraction),
        ("Analyse structurelle", test_pdf_analysis),
        ("Découpage en chunks", test_pdf_chunking),
        ("Import dans la base", test_pdf_import),
        ("Liste des PDFs", test_list_pdfs)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            logger.info(f"\n▶️  Lancement: {test_name}")
            success = test_func()
            results.append((test_name, success))
            if success:
                logger.info(f"✅ {test_name} - OK")
            else:
                logger.warning(f"⚠️  {test_name} - Échec")
        except Exception as e:
            logger.error(f"❌ {test_name} - ERREUR: {e}")
            results.append((test_name, False))
    
    # Résumé
    logger.info("\n" + "=" * 60)
    logger.info("📊 RÉSUMÉ DES TESTS")
    logger.info("=" * 60)
    
    success_count = sum(1 for _, success in results if success)
    total = len(results)
    
    for test_name, success in results:
        status = "✅" if success else "❌"
        logger.info(f"{status} {test_name}")
    
    logger.info(f"\n📈 Score: {success_count}/{total} tests réussis")
    
    if success_count == total:
        logger.info("\n🎉 Tous les tests sont passés avec succès!")
    else:
        logger.warning(f"\n⚠️  {total - success_count} test(s) ont échoué")
        logger.info("💡 Assurez-vous d'avoir un PDF dans data/pdfs/test.pdf")


if __name__ == "__main__":
    run_all_tests()