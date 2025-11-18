"""
Fichier: pipeline/pdf_pipeline.py
Pipeline d'import et indexation des PDFs
"""

from pathlib import Path
from typing import List, Optional, Dict
from loguru import logger
from tqdm import tqdm
import uuid

from processing.pdf_processor import PDFProcessor
from processing.embeddings_generator import EmbeddingGenerator
from database.supabase_client import DatabaseManager
from database.models import DocumentPDF, ChunkPDF
from config.settings import settings


class PDFPipeline:
    """Pipeline d'import des PDFs dans la base"""
    
    def __init__(self):
        """Initialise le pipeline PDF"""
        self.pdf_processor = PDFProcessor()
        self.embedding_generator = EmbeddingGenerator()
        self.db = DatabaseManager()
        
        # S'assurer que la source PDF existe
        self.source = self._ensure_pdf_source()
        
        logger.info("✅ Pipeline PDF initialisé")
    
    def _ensure_pdf_source(self):
        """S'assure que la source PDF existe"""
        source = self.db.get_source_by_nom("PDF")
        
        if not source:
            from database.models import Source
            source_data = Source(
                nom="PDF",
                type="pdf",
                description="Documents PDF importés"
            )
            source = self.db.create_source(source_data)
            logger.info("📝 Source PDF créée")
        
        return source
    
    def import_pdf(
        self,
        pdf_path: Path,
        plante_nom: Optional[str] = None,
        chunk_size: int = 1000,
        overlap: int = 200,
        by_page: bool = False,
        generate_embeddings: bool = True
    ) -> Dict:
        """
        Importe un PDF dans la base
        
        Args:
            pdf_path: Chemin du PDF
            plante_nom: Nom de la plante (pour association)
            chunk_size: Taille des chunks
            overlap: Chevauchement
            by_page: Découper par page
            generate_embeddings: Générer les embeddings
            
        Returns:
            Statistiques d'import
        """
        logger.info(f"📄 Import de: {pdf_path.name}")
        
        stats = {
            'success': False,
            'document_id': None,
            'chunks_created': 0,
            'embeddings_generated': 0
        }
        
        try:
            # 1. Extraire le texte
            document = self.pdf_processor.extract_text(pdf_path)
            
            # 2. Analyser la structure
            analysis = self.pdf_processor.analyze_document_structure(document)
            logger.info(f"📊 Analyse: {analysis['nombre_mots']} mots, "
                       f"{analysis['plantes_mentionnees']} plantes mentionnées")
            
            # 3. Enregistrer le document dans la base
            doc_metadata = {
                'analysis': analysis,
                'chunk_size': chunk_size,
                'overlap': overlap,
                'by_page': by_page
            }
            
            result = self.db.client.table('documents_pdf').insert({
                'nom_fichier': pdf_path.name,
                'chemin_stockage': str(pdf_path),
                'source_id': str(self.source.id),
                'nombre_pages': document.nombre_pages,
                'statut_extraction': 'extrait',
                'metadata': doc_metadata
            }).execute()
            
            if not result.data:
                raise Exception("Échec de l'enregistrement du document")
            
            document_id = result.data[0]['id']
            stats['document_id'] = document_id
            logger.info(f"✅ Document enregistré: {document_id}")
            
            # 4. Découper en chunks
            chunks = self.pdf_processor.chunk_document(
                document,
                chunk_size=chunk_size,
                overlap=overlap,
                by_page=by_page
            )
            
            # 5. Associer à une plante si spécifié
            plante_id = None
            if plante_nom:
                plante = self.db.get_plante_by_nom_scientifique(plante_nom)
                if not plante:
                    # Chercher par nom commun
                    result = self.db.client.table('plantes')\
                        .select("*")\
                        .ilike('nom_commun', f'%{plante_nom}%')\
                        .execute()
                    
                    if result.data:
                        plante_id = result.data[0]['id']
                        logger.info(f"🌿 Associé à: {result.data[0]['nom_commun']}")
                else:
                    plante_id = str(plante.id)
                    logger.info(f"🌿 Associé à: {plante.nom_commun}")
            
            # 6. Générer les embeddings et sauvegarder les chunks
            logger.info(f"💾 Sauvegarde de {len(chunks)} chunks...")
            
            for chunk in tqdm(chunks, desc="Chunks"):
                # Générer l'embedding si demandé
                embedding = None
                if generate_embeddings:
                    try:
                        embedding = self.embedding_generator.generate_embedding(
                            chunk['texte']
                        )
                        stats['embeddings_generated'] += 1
                    except Exception as e:
                        logger.warning(f"⚠️ Échec embedding: {e}")
                
                # Insérer le chunk
                chunk_data = {
                    'document_id': document_id,
                    'plante_id': plante_id,
                    'contenu': chunk['texte'],
                    'numero_page': chunk['numero_page'],
                    'position_debut': chunk['position_debut'],
                    'position_fin': chunk['position_fin'],
                    'embedding': embedding,
                    'metadata': chunk['metadata']
                }
                
                self.db.client.table('chunks_pdf').insert(chunk_data).execute()
                stats['chunks_created'] += 1
            
            stats['success'] = True
            logger.info(f"✅ Import terminé: {stats['chunks_created']} chunks, "
                       f"{stats['embeddings_generated']} embeddings")
            
            return stats
            
        except Exception as e:
            logger.error(f"❌ Erreur import PDF: {e}")
            stats['error'] = str(e)
            
            # Marquer comme erreur dans la base si doc créé
            if stats['document_id']:
                self.db.client.table('documents_pdf')\
                    .update({'statut_extraction': 'erreur'})\
                    .eq('id', stats['document_id'])\
                    .execute()
            
            return stats
    
    def import_directory(
        self,
        directory: Path,
        recursive: bool = True,
        **kwargs
    ) -> Dict:
        """
        Importe tous les PDFs d'un répertoire
        
        Args:
            directory: Répertoire contenant les PDFs
            recursive: Recherche récursive
            **kwargs: Arguments pour import_pdf
            
        Returns:
            Statistiques globales
        """
        logger.info(f"📁 Import du répertoire: {directory}")
        
        # Trouver tous les PDFs
        if recursive:
            pdf_files = list(directory.rglob("*.pdf"))
        else:
            pdf_files = list(directory.glob("*.pdf"))
        
        logger.info(f"📄 {len(pdf_files)} PDFs trouvés")
        
        global_stats = {
            'total': len(pdf_files),
            'success': 0,
            'failed': 0,
            'chunks_total': 0,
            'embeddings_total': 0
        }
        
        for pdf_file in pdf_files:
            logger.info(f"\n{'='*60}")
            logger.info(f"📄 [{global_stats['success'] + global_stats['failed'] + 1}/{len(pdf_files)}] {pdf_file.name}")
            
            stats = self.import_pdf(pdf_file, **kwargs)
            
            if stats['success']:
                global_stats['success'] += 1
                global_stats['chunks_total'] += stats['chunks_created']
                global_stats['embeddings_total'] += stats['embeddings_generated']
            else:
                global_stats['failed'] += 1
        
        # Résumé
        logger.info("\n" + "=" * 60)
        logger.info("📊 RÉSUMÉ DE L'IMPORT")
        logger.info("=" * 60)
        logger.info(f"✅ Succès: {global_stats['success']}/{global_stats['total']}")
        logger.info(f"❌ Échecs: {global_stats['failed']}/{global_stats['total']}")
        logger.info(f"📦 Chunks créés: {global_stats['chunks_total']}")
        logger.info(f"🎯 Embeddings: {global_stats['embeddings_total']}")
        
        return global_stats
    
    def list_imported_pdfs(self) -> List[Dict]:
        """Liste tous les PDFs importés"""
        try:
            result = self.db.client.table('documents_pdf')\
                .select("*")\
                .execute()
            
            return result.data
        except Exception as e:
            logger.error(f"❌ Erreur liste PDFs: {e}")
            return []
    
    def get_pdf_chunks(self, document_id: str) -> List[Dict]:
        """Récupère tous les chunks d'un PDF"""
        try:
            result = self.db.client.table('chunks_pdf')\
                .select("*")\
                .eq('document_id', document_id)\
                .execute()
            
            return result.data
        except Exception as e:
            logger.error(f"❌ Erreur récupération chunks: {e}")
            return []
    
    def regenerate_embeddings_for_pdf(
        self,
        document_id: str
    ) -> Dict:
        """Régénère les embeddings pour un PDF"""
        logger.info(f"🔄 Régénération embeddings pour document: {document_id}")
        
        # Récupérer les chunks
        chunks = self.get_pdf_chunks(document_id)
        
        if not chunks:
            logger.warning("⚠️ Aucun chunk trouvé")
            return {'success': 0, 'failed': 0}
        
        stats = {'success': 0, 'failed': 0}
        
        for chunk in tqdm(chunks, desc="Embeddings"):
            try:
                # Générer l'embedding
                embedding = self.embedding_generator.generate_embedding(
                    chunk['contenu']
                )
                
                # Mettre à jour
                self.db.client.table('chunks_pdf')\
                    .update({'embedding': embedding})\
                    .eq('id', chunk['id'])\
                    .execute()
                
                stats['success'] += 1
            except Exception as e:
                logger.warning(f"⚠️ Échec chunk {chunk['id']}: {e}")
                stats['failed'] += 1
        
        logger.info(f"✅ {stats['success']}/{len(chunks)} embeddings régénérés")
        return stats


# Test du pipeline
if __name__ == "__main__":
    from utils.logger import setup_logger
    
    setup_logger()
    
    logger.info("🧪 Test du pipeline PDF")
    
    pipeline = PDFPipeline()
    
    # Test avec un PDF
    test_pdf = Path(settings.PDF_DIR) / "test.pdf"
    
    if test_pdf.exists():
        stats = pipeline.import_pdf(
            test_pdf,
            chunk_size=800,
            overlap=100,
            generate_embeddings=True
        )
        
        logger.info(f"\n✅ Résultat: {stats}")
    else:
        logger.warning(f"⚠️ PDF de test non trouvé: {test_pdf}")
        logger.info(f"💡 Placez un PDF dans {settings.PDF_DIR}/test.pdf")