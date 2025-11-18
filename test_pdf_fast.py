#!/usr/bin/env python3
"""
Test rapide PyMuPDF pour le PDF problématique
"""

import sys
from pathlib import Path
from loguru import logger

# Ajouter le répertoire parent au path pour les imports
sys.path.insert(0, str(Path(__file__).parent))

from utils.logger import setup_logger
from processing.pdf_processor import PDFProcessor


def main():
    """Test rapide avec PyMuPDF seulement"""
    
    setup_logger()
    
    pdf_path = Path("data/pdfs/herbiers/la-pharmacopee-des-plantes-medicinales-de-lafrique-de-louestok.pdf")
    
    if not pdf_path.exists():
        logger.error(f"❌ Fichier non trouvé: {pdf_path}")
        sys.exit(1)
    
    logger.info("🚀 Test PyMuPDF rapide")
    logger.info(f"📄 Fichier: {pdf_path}")
    
    processor = PDFProcessor()
    
    try:
        # Test PyMuPDF directement
        logger.info("🔧 Test PyMuPDF...")
        pages = processor.extract_with_pymupdf(pdf_path)
        
        if pages:
            logger.info(f"✅ PyMuPDF: {len(pages)} pages extraites")
            
            # Échantillon du contenu
            if pages:
                sample = pages[0].texte[:500]
                logger.info(f"📝 Échantillon (page 1):\n{sample}...")
        else:
            logger.error("❌ PyMuPDF: Aucune page extraite")
        
        # Test PyPDF2 pour comparaison
        logger.info("🔧 Test PyPDF2...")
        pages_pypdf = processor.extract_with_pypdf2(pdf_path, strict=False)
        
        if pages_pypdf:
            logger.info(f"✅ PyPDF2: {len(pages_pypdf)} pages extraites")
        else:
            logger.error("❌ PyPDF2: Aucune page extraite")
        
        # Comparaison
        logger.info("\n" + "=" * 60)
        logger.info("📊 RÉSULTATS COMPARATIFS")
        logger.info("=" * 60)
        logger.info(f"PyMuPDF: {len(pages) if pages else 0} pages")
        logger.info(f"PyPDF2: {len(pages_pypdf) if pages_pypdf else 0} pages")
        
        if pages and pages_pypdf:
            # Comparer la qualité du premier échantillon
            sample_pymupdf = pages[0].texte[:200]
            sample_pypdf2 = pages_pypdf[0].texte[:200]
            
            logger.info(f"\n📝 Échantillon PyMuPDF:\n{sample_pymupdf}...")
            logger.info(f"\n📝 Échantillon PyPDF2:\n{sample_pypdf2}...")
        
        # Recommandation
        if pages and len(pages) >= len(pages_pypdf if pages_pypdf else []):
            logger.info("\n💡 Recommandation: Utiliser PyMuPDF")
        elif pages_pypdf:
            logger.info("\n💡 Recommandation: Utiliser PyPDF2")
        else:
            logger.info("\n❌ Aucune méthode ne fonctionne correctement")
            
    except Exception as e:
        logger.error(f"❌ Erreur: {e}")


if __name__ == "__main__":
    main()