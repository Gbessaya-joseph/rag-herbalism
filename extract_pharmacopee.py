#!/usr/bin/env python3
"""
Script pour extraire et traiter le PDF de pharmacopée d'Afrique de l'Ouest
"""

import sys
from pathlib import Path
from loguru import logger

# Ajouter le répertoire parent au path pour les imports
sys.path.insert(0, str(Path(__file__).parent))

from utils.logger import setup_logger
from processing.pdf_processor import PDFProcessor


def main():
    """Extraction complète du PDF de pharmacopée"""
    
    setup_logger()
    
    pdf_path = Path("data/pdfs/herbiers/la-pharmacopee-des-plantes-medicinales-de-lafrique-de-louestok.pdf")
    
    if not pdf_path.exists():
        logger.error(f"❌ Fichier non trouvé: {pdf_path}")
        sys.exit(1)
    
    logger.info("🌿 Extraction PDF Pharmacopée d'Afrique de l'Ouest")
    logger.info(f"📄 Fichier: {pdf_path}")
    
    processor = PDFProcessor()
    
    try:
        # Extraction avec PyMuPDF (recommandé)
        logger.info("🚀 Extraction avec PyMuPDF (méthode optimale)...")
        document = processor.extract_text(pdf_path, method='pymupdf')
        
        logger.info(f"✅ Extraction réussie:")
        logger.info(f"   📄 Pages: {document.nombre_pages}")
        logger.info(f"   📊 Taille: {document.metadata['taille_fichier']:,} octets")
        logger.info(f"   🔧 Méthode: {document.metadata.get('method_used', 'pymupdf')}")
        
        # Analyse du contenu
        logger.info("\n🔍 Analyse du contenu...")
        analysis = processor.analyze_document_structure(document)
        
        logger.info(f"📊 Statistiques:")
        logger.info(f"   📝 Mots: {analysis['nombre_mots']:,}")
        logger.info(f"   📝 Caractères: {analysis['nombre_caracteres']:,}")
        logger.info(f"   📑 Sections détectées: {analysis['sections_detectees']}")
        logger.info(f"   🌿 Plantes mentionnées: {analysis['plantes_mentionnees']}")
        logger.info(f"   📄 Mots/page: {analysis['mots_par_page']:,}")
        
        # Afficher les sections détectées
        if analysis['sections']:
            logger.info(f"\n📑 Sections principales (top 10):")
            for i, section in enumerate(analysis['sections'][:10], 1):
                logger.info(f"   {i}. {section}")
        
        # Afficher les plantes mentionnées
        if analysis['plantes']:
            logger.info(f"\n🌿 Plantes mentionnées (top 20):")
            for i, plante in enumerate(analysis['plantes'][:20], 1):
                logger.info(f"   {i}. {plante}")
        
        # Découpage en chunks
        logger.info(f"\n✂️  Découpage en chunks...")
        chunks = processor.chunk_document(
            document,
            chunk_size=1000,
            overlap=200,
            by_page=False
        )
        
        logger.info(f"✅ {len(chunks)} chunks créés")
        
        # Sauvegarder un échantillon
        output_dir = Path("data/extracted")
        output_dir.mkdir(exist_ok=True)
        
        sample_file = output_dir / "pharmacopee_sample.txt"
        with open(sample_file, 'w', encoding='utf-8') as f:
            f.write("# PHARMACOPÉE D'AFRIQUE DE L'OUEST - ÉCHANTILLON\n\n")
            f.write(f"Pages extraites: {document.nombre_pages}\n")
            f.write(f"Méthode: {document.metadata.get('method_used', 'pymupdf')}\n")
            f.write(f"Mots: {analysis['nombre_mots']:,}\n")
            f.write(f"Sections: {analysis['sections_detectees']}\n")
            f.write(f"Plantes: {analysis['plantes_mentionnees']}\n\n")
            f.write("=" * 60 + "\n")
            f.write("CONTENU DES PREMIÈRES PAGES\n")
            f.write("=" * 60 + "\n\n")
            
            for i, page in enumerate(document.pages[:5]):
                f.write(f"--- PAGE {page.numero} ---\n")
                f.write(page.texte)
                f.write("\n\n")
        
        logger.info(f"💾 Échantillon sauvegardé: {sample_file}")
        
        logger.info("\n" + "=" * 60)
        logger.info("🎉 EXTRACTION TERMINÉE AVEC SUCCÈS")
        logger.info("=" * 60)
        logger.info("✅ Le PDF a été extrait sans erreur avec PyMuPDF")
        logger.info("✅ Plus de problèmes de couleur pdfplumber")
        logger.info("✅ Contenu prêt pour intégration dans le système RAG")
        
    except Exception as e:
        logger.error(f"❌ Erreur lors de l'extraction: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()