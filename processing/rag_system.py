"""
Fichier: processing/rag_system.py
Système RAG (Retrieval-Augmented Generation) complet
"""

from typing import List, Dict, Optional, Literal
from loguru import logger
from dataclasses import dataclass
import json

from processing.search_engine import SearchEngine, SearchResult
from processing.llm_client import LLMManager


@dataclass
class RAGResponse:
    """Réponse du système RAG"""
    question: str
    answer: str
    sources: List[SearchResult]
    context_used: str
    metadata: Dict


@dataclass
class RAGResponse:
    """Réponse du système RAG"""
    question: str
    answer: str
    sources: List[SearchResult]
    context_used: str
    metadata: Dict


class RAGSystem:
    """Système RAG pour répondre aux questions sur les plantes"""
    
    def __init__(
        self, 
        use_llm: bool = False,
        llm_model: str = 'gpt-4o-mini',
        llm_temperature: float = 0.7
    ):
        """
        Initialise le système RAG
        
        Args:
            use_llm: Utiliser un LLM pour générer les réponses
            llm_model: Modèle LLM à utiliser
            llm_temperature: Température pour la génération
        """
        self.search_engine = SearchEngine()
        self.use_llm = use_llm
        self.llm_model = llm_model
        self.llm_temperature = llm_temperature
        
        # Initialiser le LLM si demandé
        if use_llm:
            try:
                self.llm_manager = LLMManager(model=llm_model)
                logger.info(f"✅ LLM initialisé: {llm_model}")
            except Exception as e:
                logger.warning(f"⚠️ Impossible d'initialiser le LLM: {e}")
                self.use_llm = False
                self.llm_manager = None
        else:
            self.llm_manager = None
        
        logger.info("✅ Système RAG initialisé")
    
    def create_prompt(
        self,
        question: str,
        context: str,
        system_prompt: Optional[str] = None
    ) -> str:
        """
        Crée le prompt pour le LLM
        
        Args:
            question: Question de l'utilisateur
            context: Contexte récupéré
            system_prompt: Instructions système personnalisées
            
        Returns:
            Prompt formaté
        """
        if not system_prompt:
            system_prompt = """Tu es un expert en herboristerie et phytothérapie. 
Tu dois répondre aux questions sur les plantes médicinales en te basant UNIQUEMENT sur le contexte fourni.

Règles importantes:
- Cite toujours tes sources en mentionnant le nom de la plante
- Si l'information n'est pas dans le contexte, dis-le clairement
- Sois précis et factuel
- Mentionne les précautions d'usage si disponibles
- Structure ta réponse de manière claire"""
        
        prompt = f"""{system_prompt}

CONTEXTE:
{context}

QUESTION: {question}

RÉPONSE:"""
        
        return prompt
    
    def retrieve_context(
        self,
        question: str,
        max_tokens: int = 4000,
        search_method: Literal['vectorial', 'hybrid', 'fulltext'] = 'hybrid'
    ) -> tuple[str, List[SearchResult]]:
        """
        Récupère le contexte pertinent pour la question
        
        Args:
            question: Question de l'utilisateur
            max_tokens: Tokens maximum de contexte
            search_method: Méthode de recherche
            
        Returns:
            Tuple (contexte, sources)
        """
        logger.info(f"🔍 Récupération du contexte pour: '{question}'")
        
        # Rechercher les sources pertinentes
        if search_method == 'hybrid':
            sources = self.search_engine.search_hybrid(question, limit=10)
        elif search_method == 'vectorial':
            sources = self.search_engine.search_vectorial(question, limit=10)
        else:
            sources = self.search_engine.search_fulltext(question, limit=10)
        
        # Générer le contexte
        context = self.search_engine.get_context_for_rag(
            question,
            max_tokens=max_tokens,
            search_method=search_method
        )
        
        return context, sources
    
    def answer_question(
        self,
        question: str,
        max_context_tokens: int = 4000,
        search_method: Literal['vectorial', 'hybrid', 'fulltext'] = 'hybrid',
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: int = 500
    ) -> RAGResponse:
        """
        Répond à une question en utilisant le RAG
        
        Args:
            question: Question de l'utilisateur
            max_context_tokens: Tokens maximum de contexte
            search_method: Méthode de recherche
            system_prompt: Instructions système personnalisées
            temperature: Température pour la génération LLM
            max_tokens: Tokens maximum pour la réponse
            
        Returns:
            Réponse RAG complète
        """
        logger.info(f"❓ Question: {question}")
        
        # Étape 1: Récupérer le contexte
        context, sources = self.retrieve_context(
            question,
            max_tokens=max_context_tokens,
            search_method=search_method
        )
        
        if not sources:
            return RAGResponse(
                question=question,
                answer="Je n'ai pas trouvé d'information pertinente dans ma base de données pour répondre à cette question.",
                sources=[],
                context_used="",
                metadata={
                    'search_method': search_method, 
                    'sources_count': 0,
                    'used_llm': False
                }
            )
        
        # Étape 2: Générer la réponse
        used_llm = False
        llm_model_used = None
        
        if self.use_llm and self.llm_manager:
            try:
                # Créer le prompt pour le LLM
                prompt = self.create_prompt(question, context, system_prompt)
                
                # Générer avec le LLM
                temp = temperature if temperature is not None else self.llm_temperature
                answer = self.llm_manager.generate_simple(
                    prompt=prompt,
                    temperature=temp,
                    max_tokens=max_tokens
                )
                
                used_llm = True
                llm_model_used = self.llm_model
                logger.info(f"✅ Réponse générée par le LLM ({self.llm_model})")
                
            except Exception as e:
                logger.error(f"❌ Erreur LLM: {e}")
                logger.info("🔄 Fallback vers réponse sans LLM")
                answer = self._generate_fallback_answer(question, sources)
        else:
            # Mode sans LLM: retourner juste le contexte formaté
            answer = self._generate_fallback_answer(question, sources)
            logger.info("ℹ️  Réponse générée sans LLM (fallback)")
        
        # Créer la réponse complète
        response = RAGResponse(
            question=question,
            answer=answer,
            sources=sources[:5],  # Top 5 sources
            context_used=context,
            metadata={
                'search_method': search_method,
                'sources_count': len(sources),
                'context_length': len(context),
                'used_llm': used_llm,
                'llm_model': llm_model_used,
                'temperature': temperature if temperature is not None else self.llm_temperature
            }
        )
        
        return response
    
    def _generate_fallback_answer(
        self,
        question: str,
        sources: List[SearchResult]
    ) -> str:
        """
        Génère une réponse de base sans LLM
        
        Args:
            question: Question
            sources: Sources trouvées
            
        Returns:
            Réponse formatée
        """
        answer_parts = [
            f"Voici les informations pertinentes que j'ai trouvées concernant votre question :\n"
        ]
        
        for i, source in enumerate(sources[:3], 1):
            answer_parts.append(
                f"\n**{i}. {source.plante_nom} ({source.plante_nom_scientifique})**"
            )
            answer_parts.append(f"*{source.titre}*")
            answer_parts.append(f"Pertinence: {source.score:.0%}\n")
            
            # Extraire un résumé (premiers 300 caractères)
            summary = source.contenu[:300].strip()
            if len(source.contenu) > 300:
                summary += "..."
            
            answer_parts.append(summary)
            answer_parts.append("\n---")
        
        answer_parts.append(
            f"\n💡 *Note: Cette réponse est basée sur {len(sources)} sources trouvées dans la base de données.*"
        )
        
        return "\n".join(answer_parts)
    
    def interactive_session(self):
        """Lance une session interactive de questions/réponses"""
        logger.info("🤖 Session interactive RAG démarrée")
        logger.info("Tapez 'exit' pour quitter\n")
        
        while True:
            try:
                question = input("\n❓ Votre question: ").strip()
                
                if not question:
                    continue
                
                if question.lower() in ['exit', 'quit', 'q']:
                    logger.info("👋 Au revoir!")
                    break
                
                # Générer la réponse
                response = self.answer_question(question)
                
                # Afficher la réponse
                print("\n" + "=" * 60)
                print("💬 RÉPONSE:")
                print("=" * 60)
                print(response.answer)
                
                print("\n📚 SOURCES:")
                for i, source in enumerate(response.sources[:3], 1):
                    print(f"{i}. {source.plante_nom} - {source.titre} (score: {source.score:.2f})")
                
                print("=" * 60)
                
            except KeyboardInterrupt:
                logger.info("\n👋 Session interrompue")
                break
            except Exception as e:
                logger.error(f"❌ Erreur: {e}")
    
    def batch_questions(
        self,
        questions: List[str],
        output_file: Optional[str] = None
    ) -> List[RAGResponse]:
        """
        Traite plusieurs questions en batch
        
        Args:
            questions: Liste de questions
            output_file: Fichier de sortie (JSON)
            
        Returns:
            Liste de réponses
        """
        logger.info(f"📋 Traitement de {len(questions)} questions")
        
        responses = []
        
        for i, question in enumerate(questions, 1):
            logger.info(f"\n[{i}/{len(questions)}] {question}")
            
            response = self.answer_question(question)
            responses.append(response)
        
        # Sauvegarder si fichier spécifié
        if output_file:
            self._save_responses(responses, output_file)
        
        return responses
    
    def _save_responses(self, responses: List[RAGResponse], filepath: str):
        """Sauvegarde les réponses en JSON"""
        data = []
        for r in responses:
            data.append({
                'question': r.question,
                'answer': r.answer,
                'sources': [
                    {
                        'plante': s.plante_nom,
                        'section': s.titre,
                        'score': s.score
                    }
                    for s in r.sources
                ],
                'metadata': r.metadata
            })
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"💾 Réponses sauvegardées dans: {filepath}")


# Test du système RAG
if __name__ == "__main__":
    from utils.logger import setup_logger
    
    setup_logger()
    
    logger.info("🧪 Test du système RAG")
    
    rag = RAGSystem()
    
    # Questions de test
    test_questions = [
        "Quelle plante utiliser pour améliorer la circulation sanguine ?",
        "Comment l'ail agit-il sur le système cardiovasculaire ?",
        "Quelles sont les propriétés de la camomille ?",
        "Y a-t-il des contre-indications pour le thym ?"
    ]
    
    logger.info("\n" + "=" * 60)
    logger.info("TEST: Réponses aux questions")
    logger.info("=" * 60)
    
    for question in test_questions:
        logger.info(f"\n❓ {question}")
        
        response = rag.answer_question(question)
        
        logger.info(f"\n💬 Réponse:")
        logger.info(response.answer[:300] + "...")
        
        logger.info(f"\n📚 Top 3 sources:")
        for i, source in enumerate(response.sources[:3], 1):
            logger.info(f"  {i}. {source.plante_nom} - {source.titre} ({source.score:.2f})")
        
        logger.info("\n" + "-" * 60)