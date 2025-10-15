"""
Fichier: processing/llm_client.py
Client pour OpenRouter API (GPT-4o et autres modèles)
"""

import requests
from typing import Optional, Dict, List
from loguru import logger
import os
from dataclasses import dataclass


@dataclass
class LLMResponse:
    """Réponse du LLM"""
    content: str
    model: str
    tokens_prompt: int
    tokens_completion: int
    cost: Optional[float] = None


class OpenRouterClient:
    """Client pour l'API OpenRouter"""
    
    MODELS = {
        'gpt-4o': 'openai/gpt-4o',
        'gpt-4o-mini': 'openai/gpt-4o-mini',
        'gpt-4-turbo': 'openai/gpt-4-turbo',
        'claude-3-opus': 'anthropic/claude-3-opus',
        'claude-3-sonnet': 'anthropic/claude-3.5-sonnet',
        'mistral-large': 'mistralai/mistral-large',
        'llama-3-70b': 'meta-llama/llama-3-70b-instruct'
    }
    
    def __init__(
        self, 
        api_key: Optional[str] = None,
        default_model: str = 'gpt-4o',
        app_name: str = "Herboristerie RAG",
        site_url: str = "https://github.com/yourusername/herboristerie-rag"
    ):
        """
        Initialise le client OpenRouter
        
        Args:
            api_key: Clé API OpenRouter (ou depuis OPENROUTER_API_KEY)
            default_model: Modèle par défaut
            app_name: Nom de l'application
            site_url: URL du site/projet
        """
        self.api_key = api_key or os.getenv('OPENROUTER_API_KEY')
        
        if not self.api_key:
            raise ValueError(
                "Clé API OpenRouter manquante. "
                "Définissez OPENROUTER_API_KEY dans .env ou passez api_key au constructeur"
            )
        
        self.base_url = "https://openrouter.ai/api/v1"
        self.default_model = self.MODELS.get(default_model, default_model)
        
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "HTTP-Referer": site_url,
            "X-Title": app_name,
            "Content-Type": "application/json"
        }
        
        logger.info(f"✅ Client OpenRouter initialisé (modèle: {default_model})")
    
    def chat_completion(
        self,
        prompt: str,
        model: Optional[str] = None,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        top_p: float = 1.0,
        stream: bool = False
    ) -> LLMResponse:
        """
        Génère une réponse via OpenRouter
        
        Args:
            prompt: Prompt utilisateur
            model: Modèle à utiliser (ou default_model)
            system_prompt: Instructions système
            temperature: Température (0-2)
            max_tokens: Nombre max de tokens
            top_p: Top-p sampling
            stream: Streaming (non supporté actuellement)
            
        Returns:
            LLMResponse avec la réponse générée
        """
        model_id = self.MODELS.get(model, model) if model else self.default_model
        
        # Construire les messages
        messages = []
        
        if system_prompt:
            messages.append({
                "role": "system",
                "content": system_prompt
            })
        
        messages.append({
            "role": "user",
            "content": prompt
        })
        
        # Payload
        payload = {
            "model": model_id,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "top_p": top_p
        }
        
        try:
            logger.info(f"🤖 Appel API OpenRouter ({model_id})...")
            
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=self.headers,
                json=payload,
                timeout=60
            )
            
            response.raise_for_status()
            data = response.json()
            
            # Extraire la réponse
            content = data['choices'][0]['message']['content']
            
            # Extraire les stats d'utilisation
            usage = data.get('usage', {})
            tokens_prompt = usage.get('prompt_tokens', 0)
            tokens_completion = usage.get('completion_tokens', 0)
            
            logger.info(
                f"✅ Réponse reçue "
                f"(prompt: {tokens_prompt} tokens, "
                f"completion: {tokens_completion} tokens)"
            )
            
            return LLMResponse(
                content=content,
                model=model_id,
                tokens_prompt=tokens_prompt,
                tokens_completion=tokens_completion
            )
            
        except requests.exceptions.HTTPError as e:
            logger.error(f"❌ Erreur HTTP OpenRouter: {e}")
            logger.error(f"Réponse: {e.response.text if e.response else 'N/A'}")
            raise
        except Exception as e:
            logger.error(f"❌ Erreur lors de l'appel OpenRouter: {e}")
            raise
    
    def list_available_models(self) -> List[Dict]:
        """Liste les modèles disponibles sur OpenRouter"""
        try:
            response = requests.get(
                f"{self.base_url}/models",
                headers=self.headers,
                timeout=10
            )
            response.raise_for_status()
            return response.json()['data']
        except Exception as e:
            logger.error(f"❌ Erreur récupération modèles: {e}")
            return []
    
    def get_model_info(self, model: str) -> Optional[Dict]:
        """Récupère les infos d'un modèle spécifique"""
        models = self.list_available_models()
        model_id = self.MODELS.get(model, model)
        
        for m in models:
            if m['id'] == model_id:
                return m
        return None


class LLMManager:
    """Gestionnaire simplifié pour le RAG"""
    
    def __init__(self, model: str = 'gpt-4o'):
        """
        Initialise le gestionnaire LLM
        
        Args:
            model: Modèle à utiliser
        """
        self.client = OpenRouterClient(default_model=model)
        self.model = model
    
    def generate_answer(
        self,
        question: str,
        context: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7
    ) -> str:
        """
        Génère une réponse basée sur le contexte (RAG)
        
        Args:
            question: Question de l'utilisateur
            context: Contexte récupéré
            system_prompt: Instructions système (optionnel)
            temperature: Température de génération
            
        Returns:
            Réponse générée
        """
        if not system_prompt:
            system_prompt = """Tu es un expert en herboristerie et phytothérapie.
Tu dois répondre aux questions sur les plantes médicinales en te basant UNIQUEMENT sur le contexte fourni.

Règles importantes:
- Cite toujours tes sources en mentionnant le nom de la plante
- Si l'information n'est pas dans le contexte, dis-le clairement
- Sois précis et factuel
- Mentionne les précautions d'usage si disponibles
- Structure ta réponse de manière claire avec des paragraphes
- Utilise un ton professionnel mais accessible"""
        
        prompt = f"""CONTEXTE:
{context}

QUESTION: {question}

RÉPONSE:"""
        
        response = self.client.chat_completion(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=2000
        )
        
        return response.content
    
    def generate_simple(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> str:
        """
        Génère une réponse simple sans RAG
        
        Args:
            prompt: Prompt complet
            temperature: Température
            max_tokens: Nombre maximum de tokens
            
        Returns:
            Réponse générée
        """
        response = self.client.chat_completion(
            prompt=prompt,
            temperature=temperature,
            max_tokens=max_tokens
        )
        return response.content


# Test du client
if __name__ == "__main__":
    from utils.logger import setup_logger
    
    setup_logger()
    
    logger.info("🧪 Test du client OpenRouter")
    
    try:
        # Initialiser le client
        client = OpenRouterClient(default_model='gpt-4o-mini')
        
        # Test simple
        logger.info("\n" + "=" * 60)
        logger.info("TEST 1: Génération simple")
        logger.info("=" * 60)
        
        response = client.chat_completion(
            prompt="Explique en une phrase ce qu'est la phytothérapie.",
            temperature=0.7,
            max_tokens=100
        )
        
        logger.info(f"\n💬 Réponse:")
        logger.info(response.content)
        logger.info(f"\n📊 Stats: {response.tokens_prompt} + {response.tokens_completion} tokens")
        
        # Test avec contexte
        logger.info("\n" + "=" * 60)
        logger.info("TEST 2: Génération avec contexte (RAG)")
        logger.info("=" * 60)
        
        manager = LLMManager(model='gpt-4o-mini')
        
        context = """
        L'ail (Allium sativum) contient de l'alliine qui se transforme en allicine.
        L'allicine a des propriétés antibactériennes et aide à réduire le cholestérol.
        Dosage recommandé: 2-4 gousses fraîches par jour.
        Contre-indications: Opérations chirurgicales (anticoagulant).
        """
        
        answer = manager.generate_answer(
            question="Comment utiliser l'ail pour le cholestérol ?",
            context=context,
            temperature=0.5
        )
        
        logger.info(f"\n💬 Réponse RAG:")
        logger.info(answer)
        
        logger.info("\n✅ Tests terminés avec succès!")
        
    except ValueError as e:
        logger.error(f"❌ Configuration manquante: {e}")
        logger.info("💡 Ajoutez OPENROUTER_API_KEY dans votre fichier .env")
    except Exception as e:
        logger.error(f"❌ Erreur: {e}")