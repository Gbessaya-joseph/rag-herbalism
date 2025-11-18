"""
Fichier: processing/pdf_processor.py
Extraction et traitement des documents PDF
"""

import PyPDF2
import pdfplumber
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from loguru import logger
from dataclasses import dataclass
import re

try:
    import fitz  # pymupdf
    HAS_FITZ = True
except ImportError:
    HAS_FITZ = False
    logger.warning("⚠️ PyMuPDF non installé - certaines fonctionnalités PDF limitées")

from processing.text_processor import TextProcessor


@dataclass
class PDFPage:
    """Représente une page de PDF"""
    numero: int
    texte: str
    metadata: Dict


@dataclass
class PDFDocument:
    """Représente un document PDF complet"""
    nom_fichier: str
    chemin: Path
    nombre_pages: int
    pages: List[PDFPage]
    metadata: Dict


class PDFProcessor:
    """Processeur de documents PDF"""
    
    def __init__(self):
        """Initialise le processeur PDF"""
        self.text_processor = TextProcessor()
        logger.info("✅ Processeur PDF initialisé")
    
    def extract_with_pypdf2(self, pdf_path: Path, strict: bool = False) -> List[PDFPage]:
        """
        Extrait le texte avec PyPDF2 (méthode basique)
        
        Args:
            pdf_path: Chemin du PDF
            strict: Mode strict (arrête sur erreur) ou tolérant
            
        Returns:
            Liste de pages extraites
        """
        pages = []
        
        try:
            with open(pdf_path, 'rb') as file:
                # Mode non-strict par défaut pour gérer les PDFs problématiques
                reader = PyPDF2.PdfReader(file, strict=strict)
                
                for i, page in enumerate(reader.pages):
                    try:
                        texte = page.extract_text()
                        
                        if texte and texte.strip():
                            pages.append(PDFPage(
                                numero=i + 1,
                                texte=texte,
                                metadata={'method': 'pypdf2'}
                            ))
                    except Exception as e:
                        logger.warning(f"⚠️ Erreur page {i+1}: {e}")
                        continue
            
            logger.info(f"✅ PyPDF2: {len(pages)} pages extraites")
            return pages
            
        except Exception as e:
            logger.error(f"❌ Erreur PyPDF2: {e}")
            return []
    
    def extract_with_pymupdf(self, pdf_path: Path) -> List[PDFPage]:
        """
        Extrait le texte avec PyMuPDF/fitz (très robuste)
        
        Args:
            pdf_path: Chemin du PDF
            
        Returns:
            Liste de pages extraites
        """
        if not HAS_FITZ:
            logger.warning("⚠️ PyMuPDF non disponible")
            return []
        
        pages = []
        
        try:
            doc = fitz.open(str(pdf_path))
            
            for i in range(len(doc)):
                try:
                    page = doc.load_page(i)
                    texte = page.get_text()
                    
                    if texte and texte.strip():
                        pages.append(PDFPage(
                            numero=i + 1,
                            texte=texte,
                            metadata={
                                'method': 'pymupdf',
                                'width': page.rect.width,
                                'height': page.rect.height
                            }
                        ))
                except Exception as e:
                    logger.warning(f"⚠️ Erreur page {i+1}: {e}")
                    continue
            
            doc.close()
            
            logger.info(f"✅ PyMuPDF: {len(pages)} pages extraites")
            return pages
            
        except Exception as e:
            logger.error(f"❌ Erreur PyMuPDF: {e}")
            return []
    
    def extract_with_pdfplumber(self, pdf_path: Path, ignore_warnings: bool = True) -> List[PDFPage]:
        """
        Extrait le texte avec pdfplumber (meilleure qualité)
        
        Args:
            pdf_path: Chemin du PDF
            ignore_warnings: Ignorer les avertissements de couleur
            
        Returns:
            Liste de pages extraites
        """
        pages = []
        
        try:
            # Supprimer temporairement les avertissements de pdfplumber si demandé
            import warnings
            if ignore_warnings:
                warnings.filterwarnings("ignore", message=".*gray non-stroke color.*")
                warnings.filterwarnings("ignore", message=".*invalid float value.*")
            
            with pdfplumber.open(pdf_path) as pdf:
                for i, page in enumerate(pdf.pages):
                    try:
                        # Essayer plusieurs méthodes d'extraction
                        texte = None
                        
                        # Méthode 1: extraction standard
                        try:
                            texte = page.extract_text()
                        except Exception:
                            pass
                        
                        # Méthode 2: extraction avec options de tolérance
                        if not texte or not texte.strip():
                            try:
                                texte = page.extract_text(
                                    x_tolerance=3,
                                    y_tolerance=3,
                                    layout=True,
                                    x_density=7.25,
                                    y_density=13
                                )
                            except Exception:
                                pass
                        
                        # Méthode 3: extraction simple sans layout
                        if not texte or not texte.strip():
                            try:
                                texte = page.extract_text(layout=False)
                            except Exception:
                                pass
                        
                        if texte and texte.strip():
                            pages.append(PDFPage(
                                numero=i + 1,
                                texte=texte,
                                metadata={
                                    'method': 'pdfplumber',
                                    'width': getattr(page, 'width', 0),
                                    'height': getattr(page, 'height', 0)
                                }
                            ))
                    except Exception as e:
                        logger.warning(f"⚠️ Erreur page {i+1}: {e}")
                        continue
            
            if ignore_warnings:
                warnings.resetwarnings()
            
            logger.info(f"✅ pdfplumber: {len(pages)} pages extraites")
            return pages
            
        except Exception as e:
            logger.error(f"❌ Erreur pdfplumber: {e}")
            return []
    
    def extract_text(
        self, 
        pdf_path: Path,
        method: str = 'auto',
        ignore_color_warnings: bool = True
    ) -> PDFDocument:
        """
        Extrait le texte d'un PDF avec gestion robuste des erreurs
        
        Args:
            pdf_path: Chemin du PDF
            method: Méthode d'extraction ('auto', 'pypdf2', 'pdfplumber', 'pymupdf')
            ignore_color_warnings: Ignorer les avertissements de couleur pdfplumber
            
        Returns:
            Document PDF extrait
        """
        logger.info(f"📄 Extraction de: {pdf_path.name}")
        
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF non trouvé: {pdf_path}")
        
        pages = []
        method_used = method
        
        # Choisir la méthode
        if method == 'auto':
            # Ordre de priorité optimisé: PyMuPDF > PyPDF2 > pdfplumber
            extraction_methods = []
            
            if HAS_FITZ:
                extraction_methods.append(('pymupdf', self.extract_with_pymupdf))
                
            # PyPDF2 avant pdfplumber pour éviter les blocages
            extraction_methods.extend([
                ('pypdf2', lambda path: self.extract_with_pypdf2(path, strict=False)),
                ('pdfplumber', lambda path: self.extract_with_pdfplumber(path, ignore_color_warnings))
            ])
            
            for method_name, method_func in extraction_methods:
                logger.info(f"🔄 Tentative avec {method_name}...")
                try:
                    pages = method_func(pdf_path)
                    if pages:
                        method_used = method_name
                        logger.info(f"✅ Méthode {method_name} sélectionnée ({len(pages)} pages)")
                        break
                except Exception as e:
                    logger.warning(f"⚠️ Échec {method_name}: {e}")
                    continue
                    
        elif method == 'pdfplumber':
            pages = self.extract_with_pdfplumber(pdf_path, ignore_color_warnings)
        elif method == 'pypdf2':
            pages = self.extract_with_pypdf2(pdf_path, strict=False)
        elif method == 'pymupdf':
            if HAS_FITZ:
                pages = self.extract_with_pymupdf(pdf_path)
            else:
                logger.error("❌ PyMuPDF non installé")
                raise ValueError("PyMuPDF non disponible")
        else:
            raise ValueError(f"Méthode inconnue: {method}")
        
        if not pages:
            logger.error("❌ Aucune page extraite avec toutes les méthodes")
            raise ValueError("Impossible d'extraire le texte du PDF")
        
        # Créer le document
        document = PDFDocument(
            nom_fichier=pdf_path.name,
            chemin=pdf_path,
            nombre_pages=len(pages),
            pages=pages,
            metadata={
                'taille_fichier': pdf_path.stat().st_size,
                'method_requested': method,
                'method_used': method_used
            }
        )
        
        logger.info(f"✅ {len(pages)} pages extraites de {pdf_path.name} (méthode: {method_used})")
        
        return document
    
    def clean_text(self, text: str) -> str:
        """
        Nettoie le texte extrait du PDF
        
        Args:
            text: Texte brut
            
        Returns:
            Texte nettoyé
        """
        # Supprimer les caractères de contrôle
        text = re.sub(r'[\x00-\x08\x0b-\x0c\x0e-\x1f\x7f-\x9f]', '', text)
        
        # Normaliser les espaces
        text = re.sub(r'\s+', ' ', text)
        
        # Supprimer les tirets de césure
        text = re.sub(r'(\w+)-\s*\n\s*(\w+)', r'\1\2', text)
        
        # Nettoyer les sauts de ligne multiples
        text = re.sub(r'\n\s*\n+', '\n\n', text)
        
        return text.strip()
    
    def chunk_document(
        self,
        document: PDFDocument,
        chunk_size: int = 1000,
        overlap: int = 200,
        by_page: bool = False
    ) -> List[Dict]:
        """
        Découpe le document en chunks
        
        Args:
            document: Document PDF
            chunk_size: Taille des chunks en caractères
            overlap: Chevauchement entre chunks
            by_page: Découper par page ou par chunk
            
        Returns:
            Liste de chunks avec métadonnées
        """
        chunks = []
        
        if by_page:
            # Un chunk par page
            for page in document.pages:
                texte_clean = self.clean_text(page.texte)
                
                if len(texte_clean) > 100:  # Ignorer les pages quasi-vides
                    chunks.append({
                        'texte': texte_clean,
                        'numero_page': page.numero,
                        'position_debut': 0,
                        'position_fin': len(texte_clean),
                        'metadata': {
                            'source': document.nom_fichier,
                            'page': page.numero,
                            'method': 'by_page'
                        }
                    })
        else:
            # Découpage par taille avec overlap
            texte_complet = "\n\n".join(
                self.clean_text(page.texte) for page in document.pages
            )
            
            # Utiliser le text_processor pour découper
            text_chunks = self.text_processor.chunk_text(
                texte_complet,
                chunk_size=chunk_size,
                overlap=overlap
            )
            
            position = 0
            for i, chunk_text in enumerate(text_chunks):
                # Trouver la page correspondante
                page_num = self._find_page_for_position(
                    position,
                    document.pages
                )
                
                chunks.append({
                    'texte': chunk_text,
                    'numero_page': page_num,
                    'position_debut': position,
                    'position_fin': position + len(chunk_text),
                    'metadata': {
                        'source': document.nom_fichier,
                        'chunk_index': i,
                        'method': 'chunked'
                    }
                })
                
                position += len(chunk_text) - overlap
        
        logger.info(f"✅ {len(chunks)} chunks créés")
        return chunks
    
    def _find_page_for_position(
        self,
        position: int,
        pages: List[PDFPage]
    ) -> int:
        """Trouve le numéro de page pour une position donnée"""
        cumul = 0
        for page in pages:
            cumul += len(page.texte)
            if position < cumul:
                return page.numero
        return pages[-1].numero if pages else 1
    
    def extract_plante_references(self, text: str) -> List[str]:
        """
        Extrait les références de plantes du texte
        
        Args:
            text: Texte à analyser
            
        Returns:
            Liste de noms de plantes trouvés
        """
        # Patterns pour détecter les noms de plantes
        patterns = [
            r'\b([A-Z][a-z]+\s+[a-z]+)\b',  # Nom scientifique (Genus species)
            r'\b([A-Z][a-zéèêàâùûç]+(?:\s+[a-zéèêàâùûç]+)?)\s*\([A-Z][a-z]+\s+[a-z]+\)',  # Nom commun (Scientifique)
        ]
        
        plantes = []
        for pattern in patterns:
            matches = re.findall(pattern, text)
            plantes.extend(matches)
        
        # Dédupliquer
        plantes = list(set(plantes))
        
        return plantes
    
    def diagnose_pdf(self, pdf_path: Path) -> Dict:
        """
        Diagnostique les problèmes potentiels d'un PDF
        
        Args:
            pdf_path: Chemin du PDF
            
        Returns:
            Rapport de diagnostic
        """
        logger.info(f"🔍 Diagnostic de: {pdf_path.name}")
        
        if not pdf_path.exists():
            return {'error': 'Fichier non trouvé'}
        
        results = {
            'fichier': pdf_path.name,
            'taille': pdf_path.stat().st_size,
            'methodes': {},
            'recommandation': None
        }
        
        # Tester chaque méthode
        methods = [
            ('PyPDF2', lambda: self.extract_with_pypdf2(pdf_path, strict=False)),
            ('pdfplumber', lambda: self.extract_with_pdfplumber(pdf_path, ignore_warnings=True))
        ]
        
        if HAS_FITZ:
            methods.append(('PyMuPDF', lambda: self.extract_with_pymupdf(pdf_path)))
        
        for method_name, method_func in methods:
            try:
                pages = method_func()
                results['methodes'][method_name] = {
                    'success': len(pages) > 0,
                    'pages_extraites': len(pages),
                    'erreur': None
                }
            except Exception as e:
                results['methodes'][method_name] = {
                    'success': False,
                    'pages_extraites': 0,
                    'erreur': str(e)
                }
        
        # Recommandation
        successful_methods = [
            name for name, info in results['methodes'].items() 
            if info['success']
        ]
        
        if successful_methods:
            best_method = max(
                successful_methods,
                key=lambda name: results['methodes'][name]['pages_extraites']
            )
            results['recommandation'] = best_method
        else:
            results['recommandation'] = "Aucune méthode ne fonctionne - PDF potentiellement corrompu"
        
        return results
    
    def analyze_document_structure(
        self,
        document: PDFDocument
    ) -> Dict:
        """
        Analyse la structure du document
        
        Args:
            document: Document PDF
            
        Returns:
            Analyse structurelle
        """
        # Extraire le texte complet
        texte_complet = "\n".join(page.texte for page in document.pages)
        
        # Détecter les sections (titres en majuscules)
        sections = re.findall(
            r'^([A-ZÉÈÊÀÂÙÛ\s]{5,})\s*$',
            texte_complet,
            re.MULTILINE
        )
        
        # Détecter les plantes mentionnées
        plantes = self.extract_plante_references(texte_complet)
        
        # Statistiques
        words = texte_complet.split()
        
        return {
            'nombre_pages': document.nombre_pages,
            'nombre_mots': len(words),
            'nombre_caracteres': len(texte_complet),
            'sections_detectees': len(sections),
            'sections': sections[:10],  # Top 10
            'plantes_mentionnees': len(plantes),
            'plantes': plantes[:20],  # Top 20
            'mots_par_page': len(words) // document.nombre_pages if document.nombre_pages > 0 else 0
        }


# Test du processeur
if __name__ == "__main__":
    from utils.logger import setup_logger
    
    setup_logger()
    
    logger.info("🧪 Test du processeur PDF")
    
    # Créer un PDF de test (nécessite un vrai PDF)
    test_pdf = Path("data/pdfs/test.pdf")
    
    if test_pdf.exists():
        processor = PDFProcessor()
        
        # Extraire
        document = processor.extract_text(test_pdf)
        logger.info(f"📄 Document: {document.nom_fichier}")
        logger.info(f"📊 Pages: {document.nombre_pages}")
        
        # Analyser
        analysis = processor.analyze_document_structure(document)
        logger.info(f"\n📈 Analyse:")
        logger.info(f"  Mots: {analysis['nombre_mots']}")
        logger.info(f"  Sections: {analysis['sections_detectees']}")
        logger.info(f"  Plantes: {analysis['plantes_mentionnees']}")
        
        # Chunker
        chunks = processor.chunk_document(document, chunk_size=500)
        logger.info(f"\n✂️  {len(chunks)} chunks créés")
        
    else:
        logger.warning("⚠️ Aucun PDF de test trouvé")
        logger.info("💡 Placez un PDF dans data/pdfs/test.pdf")