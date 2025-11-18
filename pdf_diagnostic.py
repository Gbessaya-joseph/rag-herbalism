#!/usr/bin/env python3
"""
Script de diagnostic pour les PDFs problématiques
"""

import sys
from pathlib import Path
from loguru import logger

# Ajouter le répertoire parent au path pour les imports
sys.path.insert(0, str(Path(__file__).parent))

from utils.logger import setup_logger
from processing.pdf_processor import PDFProcessor


def main():
    """Diagnostic d'un PDF"""
    
    setup_logger()
    
    if len(sys.argv) < 2:
        logger.error("❌ Usage: python pdf_diagnostic.py <chemin_du_pdf>")
        sys.exit(1)
    
    pdf_path = Path(sys.argv[1])
    
    if not pdf_path.exists():
        logger.error(f"❌ Fichier non trouvé: {pdf_path}")
        sys.exit(1)
    
    logger.info("🔍 Diagnostic PDF")
    logger.info(f"📄 Fichier: {pdf_path}")
    
    processor = PDFProcessor()
    
    # Diagnostic complet
    diagnostic = processor.diagnose_pdf(pdf_path)
    
    logger.info("\n" + "=" * 60)
    logger.info("📊 RÉSULTATS DU DIAGNOSTIC")
    logger.info("=" * 60)
    
    logger.info(f"📄 Fichier: {diagnostic['fichier']}")
    logger.info(f"📏 Taille: {diagnostic['taille']:,} octets")
    
    logger.info(f"\n🔧 Méthodes testées:")
    for method, info in diagnostic['methodes'].items():
        status = "✅" if info['success'] else "❌"
        logger.info(f"  {status} {method}: {info['pages_extraites']} pages")
        if info['erreur']:
            logger.info(f"     Erreur: {info['erreur']}")
    
    logger.info(f"\n💡 Recommandation: {diagnostic['recommandation']}")
    
    # Test d'extraction avec la méthode recommandée
    if diagnostic['recommandation'] and diagnostic['recommandation'] != "Aucune méthode ne fonctionne - PDF potentiellement corrompu":
        logger.info(f"\n🚀 Test d'extraction avec {diagnostic['recommandation']}")
        
        try:
            method_map = {
                'PyPDF2': 'pypdf2',
                'pdfplumber': 'pdfplumber',
                'PyMuPDF': 'pymupdf'
            }
            
            method = method_map.get(diagnostic['recommandation'], 'auto')
            
            # Supprimer temporairement les avertissements pour ce test
            import warnings
            warnings.filterwarnings("ignore")
            
            document = processor.extract_text(pdf_path, method=method)
            
            warnings.resetwarnings()
            
            logger.info(f"✅ Extraction réussie:")
            logger.info(f"   📄 Pages: {document.nombre_pages}")
            logger.info(f"   📊 Méthode utilisée: {document.metadata.get('method_used', method)}")
            
            # Analyser le contenu
            analysis = processor.analyze_document_structure(document)
            logger.info(f"   📝 Mots: {analysis['nombre_mots']:,}")
            logger.info(f"   📑 Sections détectées: {analysis['sections_detectees']}")
            logger.info(f"   🌿 Plantes mentionnées: {analysis['plantes_mentionnees']}")
            
            # Afficher un échantillon du contenu
            if document.pages:
                sample_text = document.pages[0].texte[:300]
                logger.info(f"\n📝 Échantillon du contenu (page 1):")
                logger.info(f"   {sample_text}...")
            
        except Exception as e:
            logger.error(f"❌ Erreur lors de l'extraction: {e}")
    
    logger.info("\n" + "=" * 60)
    logger.info("🏁 Diagnostic terminé")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()