"""
Fichier: processing/search_engine.py
Moteur de recherche hybride pour le RAG
"""

from typing import List, Dict, Optional, Literal
from loguru import logger
from dataclasses import dataclass

from database.supabase_client import DatabaseManager
from processing.embeddings_generator import EmbeddingGenerator
from processing.text_processor import TextProcessor


@dataclass
class SearchResult:
    """Résultat de recherche enrichi"""
    id: str
    plante_nom: str
    plante_nom_scientifique: str
    section_type: str
    titre: str
    contenu: str
    score: float
    similarite_vectorielle: Optional[float] = None
    score_fulltext: Optional[float] = None
    metadata: Optional[Dict] = None


class SearchEngine:
    """Moteur de recherche hybride (vectoriel + full-text)"""
    
    def __init__(self):
        """Initialise le moteur de recherche"""
        self.db = DatabaseManager()
        self.generator = EmbeddingGenerator()
        self.processor = TextProcessor()
        
        logger.info("✅ Moteur de recherche initialisé")
    
    def search_vectorial(
        self,
        query: str,
        limit: int = 10,
        threshold: float = 0.5,
        section_type: Optional[str] = None
    ) -> List[SearchResult]:
        """
        Recherche vectorielle (sémantique)
        
        Args:
            query: Requête de recherche
            limit: Nombre de résultats
            threshold: Seuil de similarité minimum
            section_type: Filtrer par type de section
            
        Returns:
            Liste de résultats
        """
        logger.info(f"🔍 Recherche vectorielle: '{query}'")
        
        # Générer l'embedding de la requête
        query_embedding = self.generator.generate_embedding(query)
        
        # Construire la requête SQL
        sql_query = """
        SELECT 
            s.id,
            p.nom_commun as plante_nom,
            p.nom_scientifique as plante_nom_scientifique,
            s.type_section,
            s.titre,
            s.contenu,
            1 - (s.embedding <=> %s::vector) as similarite
        FROM sections_plantes s
        JOIN plantes p ON s.plante_id = p.id
        WHERE s.embedding IS NOT NULL
        """
        
        params = [query_embedding]
        
        # Filtre par type de section
        if section_type:
            sql_query += " AND s.type_section = %s"
            params.append(section_type)
        
        # Filtre par seuil de similarité
        sql_query += " AND (1 - (s.embedding <=> %s::vector)) > %s"
        params.extend([query_embedding, threshold])
        
        sql_query += f" ORDER BY similarite DESC LIMIT {limit}"
        
        try:
            # Essayer d'utiliser la fonction RPC personnalisée pour la recherche vectorielle
            result = self.db.client.rpc('exec_sql', {
                'query': sql_query,
                'params': params
            }).execute()
            
            # Vérifier si la fonction a retourné des données
            if hasattr(result, 'data') and result.data:
                results = []
                for row in result.data:
                    results.append(SearchResult(
                        id=row['id'],
                        plante_nom=row['plante_nom'],
                        plante_nom_scientifique=row['plante_nom_scientifique'],
                        section_type=row['type_section'],
                        titre=row['titre'],
                        contenu=row['contenu'],
                        score=row['similarite'],
                        similarite_vectorielle=row['similarite']
                    ))
                
                logger.info(f"✅ {len(results)} résultats trouvés via RPC")
                return results
            else:
                # Pas de données, utiliser le fallback
                return self._search_vectorial_fallback(
                    query_embedding, limit, threshold, section_type
                )
            
        except Exception as e:
            logger.warning(f"⚠️ Erreur recherche vectorielle, utilisation du fallback: {e}")
            return self._search_vectorial_fallback(
                query_embedding, limit, threshold, section_type
            )
    
    def _search_vectorial_fallback(
        self,
        query_embedding: List[float],
        limit: int,
        threshold: float,
        section_type: Optional[str]
    ) -> List[SearchResult]:
        """Méthode de fallback pour la recherche vectorielle"""
        logger.info("🔄 Utilisation de la recherche vectorielle locale")
        
        # Récupérer toutes les sections avec embeddings
        query = self.db.client.table('sections_plantes')\
            .select("*, plantes!inner(nom_commun, nom_scientifique)")\
            .not_.is_('embedding', 'null')
        
        if section_type:
            query = query.eq('type_section', section_type)
        
        result = query.execute()
        
        if not result.data:
            return []
        
        # Calculer les similarités localement
        results_with_scores = []
        for row in result.data:
            try:
                # Convertir l'embedding en liste si nécessaire
                embedding = row['embedding']
                if isinstance(embedding, str):
                    import json
                    embedding = json.loads(embedding)
                elif not isinstance(embedding, list):
                    logger.warning(f"⚠️ Type d'embedding non supporté: {type(embedding)}")
                    continue
                
                # S'assurer que c'est une liste de floats
                if not all(isinstance(x, (int, float)) for x in embedding[:5]):
                    logger.warning(f"⚠️ Embedding contient des valeurs non numériques")
                    continue
                
                similarity = self.generator.similarity(
                    query_embedding,
                    embedding
                )
                
                if similarity >= threshold:
                    results_with_scores.append((row, similarity))
            except Exception as e:
                logger.debug(f"⚠️ Impossible de calculer la similarité pour une section: {e}")
                continue
        
        # Trier par similarité
        results_with_scores.sort(key=lambda x: x[1], reverse=True)
        
        # Convertir en SearchResult
        results = []
        for row, sim in results_with_scores[:limit]:
            results.append(SearchResult(
                id=row['id'],
                plante_nom=row['plantes']['nom_commun'],
                plante_nom_scientifique=row['plantes']['nom_scientifique'],
                section_type=row['type_section'],
                titre=row['titre'],
                contenu=row['contenu'],
                score=sim,
                similarite_vectorielle=sim,
                metadata=row.get('metadata')
            ))
        
        return results
    
    def search_fulltext(
        self,
        query: str,
        limit: int = 10,
        section_type: Optional[str] = None
    ) -> List[SearchResult]:
        """
        Recherche full-text (mot-clés)
        
        Args:
            query: Requête de recherche
            limit: Nombre de résultats
            section_type: Filtrer par type de section
            
        Returns:
            Liste de résultats
        """
        logger.info(f"📝 Recherche full-text: '{query}'")
        
        try:
            # Pour Supabase v2, utilisez une recherche simple avec ILIKE pour les mots-clés
            # Diviser la requête en mots pour une recherche plus flexible
            keywords = query.lower().split()
            
            # Construire la requête de base
            query_builder = self.db.client.table('sections_plantes')\
                .select("*, plantes!inner(nom_commun, nom_scientifique)")
            
            # Appliquer la recherche par mots-clés avec ILIKE
            for keyword in keywords[:3]:  # Limiter à 3 mots-clés pour éviter les requêtes trop complexes
                if len(keyword) >= 3:  # Ignorer les mots trop courts
                    query_builder = query_builder.ilike('contenu', f'%{keyword}%')
            
            # Appliquer le filtre de type si fourni
            if section_type:
                query_builder = query_builder.eq('type_section', section_type)
            
            # Exécuter la requête
            result = query_builder.execute()
            
            # Traiter les résultats et appliquer la limite manuellement
            results = []
            if result.data:
                limited_data = result.data[:limit] if len(result.data) > limit else result.data
                
                for row in limited_data:
                    # Calculer un score basé sur le nombre de mots-clés trouvés
                    content_lower = row['contenu'].lower()
                    score = sum(1 for keyword in keywords if keyword in content_lower) / len(keywords)
                    
                    results.append(SearchResult(
                        id=row['id'],
                        plante_nom=row['plantes']['nom_commun'],
                        plante_nom_scientifique=row['plantes']['nom_scientifique'],
                        section_type=row['type_section'],
                        titre=row['titre'],
                        contenu=row['contenu'],
                        score=score,
                        score_fulltext=score,
                        metadata=row.get('metadata')
                    ))
                
                # Trier par score
                results.sort(key=lambda x: x.score, reverse=True)
            
            logger.info(f"✅ {len(results)} résultats trouvés")
            return results
            
        except Exception as e:
            logger.error(f"❌ Erreur recherche full-text: {e}")
            # En cas d'erreur, essayer une recherche de base avec un seul ILIKE
            try:
                logger.info("🔄 Tentative de fallback avec recherche ILIKE simple")
                fallback_query = self.db.client.table('sections_plantes')\
                    .select("*, plantes!inner(nom_commun, nom_scientifique)")\
                    .ilike('contenu', f'%{query}%')
                
                if section_type:
                    fallback_query = fallback_query.eq('type_section', section_type)
                
                fallback_result = fallback_query.execute()
                
                results = []
                if fallback_result.data:
                    limited_data = fallback_result.data[:limit] if len(fallback_result.data) > limit else fallback_result.data
                    
                    for row in limited_data:
                        results.append(SearchResult(
                            id=row['id'],
                            plante_nom=row['plantes']['nom_commun'],
                            plante_nom_scientifique=row['plantes']['nom_scientifique'],
                            section_type=row['type_section'],
                            titre=row['titre'],
                            contenu=row['contenu'],
                            score=1.0,
                            score_fulltext=1.0,
                            metadata=row.get('metadata')
                        ))
                
                logger.info(f"✅ {len(results)} résultats trouvés via fallback")
                return results
                
            except Exception as fallback_error:
                logger.error(f"❌ Erreur fallback full-text: {fallback_error}")
                return []
    
    def search_hybrid(
        self,
        query: str,
        limit: int = 10,
        vector_weight: float = 0.7,
        threshold: float = 0.3,
        section_type: Optional[str] = None
    ) -> List[SearchResult]:
        """
        Recherche hybride (vectorielle + full-text)
        
        Args:
            query: Requête de recherche
            limit: Nombre de résultats
            vector_weight: Poids de la recherche vectorielle (0-1)
            threshold: Seuil de similarité minimum
            section_type: Filtrer par type de section
            
        Returns:
            Liste de résultats combinés
        """
        logger.info(f"🔀 Recherche hybride: '{query}'")
        
        # Recherche vectorielle
        vector_results = self.search_vectorial(
            query, 
            limit=limit * 2,  # Récupérer plus pour fusion
            threshold=threshold,
            section_type=section_type
        )
        
        # Recherche full-text
        fulltext_results = self.search_fulltext(
            query,
            limit=limit * 2,
            section_type=section_type
        )
        
        # Fusionner et scorer
        combined_results = {}
        
        # Ajouter les résultats vectoriels
        for result in vector_results:
            combined_results[result.id] = result
            result.score = result.similarite_vectorielle * vector_weight
        
        # Ajouter/combiner les résultats full-text
        for result in fulltext_results:
            if result.id in combined_results:
                # Combiner les scores
                combined_results[result.id].score += (1 - vector_weight)
                combined_results[result.id].score_fulltext = 1.0
            else:
                result.score = (1 - vector_weight)
                combined_results[result.id] = result
        
        # Trier par score combiné
        final_results = sorted(
            combined_results.values(),
            key=lambda x: x.score,
            reverse=True
        )[:limit]
        
        logger.info(f"✅ {len(final_results)} résultats hybrides")
        return final_results
    
    def search_by_plante(
        self,
        plante_nom: str,
        query: Optional[str] = None,
        section_type: Optional[str] = None
    ) -> List[SearchResult]:
        """
        Recherche dans les sections d'une plante spécifique
        
        Args:
            plante_nom: Nom (commun ou scientifique) de la plante
            query: Requête optionnelle pour filtrer
            section_type: Type de section
            
        Returns:
            Liste de sections de la plante
        """
        logger.info(f"🌿 Recherche dans la plante: {plante_nom}")
        
        try:
            # Rechercher la plante
            query_db = self.db.client.table('plantes')\
                .select("id, nom_commun, nom_scientifique")\
                .or_(f"nom_commun.ilike.%{plante_nom}%,nom_scientifique.ilike.%{plante_nom}%")
            
            plantes_result = query_db.execute()
            
            if not plantes_result.data:
                logger.warning(f"⚠️ Plante non trouvée: {plante_nom}")
                return []
            
            plante = plantes_result.data[0]
            
            # Récupérer les sections
            sections_query = self.db.client.table('sections_plantes')\
                .select("*")\
                .eq('plante_id', plante['id'])
            
            if section_type:
                sections_query = sections_query.eq('type_section', section_type)
            
            sections_result = sections_query.execute()
            
            results = []
            for row in sections_result.data:
                # Si query fournie, calculer la similarité
                score = 1.0
                if query and row.get('embedding') and isinstance(row['embedding'], list):
                    try:
                        query_embedding = self.generator.generate_embedding(query)
                        score = self.generator.similarity(query_embedding, row['embedding'])
                    except Exception as e:
                        logger.warning(f"⚠️ Impossible de calculer la similarité: {e}")
                        score = 1.0
                
                results.append(SearchResult(
                    id=row['id'],
                    plante_nom=plante['nom_commun'],
                    plante_nom_scientifique=plante['nom_scientifique'],
                    section_type=row['type_section'],
                    titre=row['titre'],
                    contenu=row['contenu'],
                    score=score,
                    metadata=row.get('metadata')
                ))
            
            # Trier par score si query fournie
            if query:
                results.sort(key=lambda x: x.score, reverse=True)
            
            logger.info(f"✅ {len(results)} sections trouvées")
            return results
            
        except Exception as e:
            logger.error(f"❌ Erreur recherche plante: {e}")
            return []
    
    def get_context_for_rag(
        self,
        query: str,
        max_tokens: int = 4000,
        search_method: Literal['vectorial', 'hybrid', 'fulltext'] = 'hybrid'
    ) -> str:
        """
        Récupère le contexte optimal pour un RAG
        
        Args:
            query: Question de l'utilisateur
            max_tokens: Nombre maximum de tokens de contexte
            search_method: Méthode de recherche
            
        Returns:
            Contexte formaté pour le LLM
        """
        logger.info(f"📚 Récupération du contexte RAG pour: '{query}'")
        
        # Effectuer la recherche
        if search_method == 'vectorial':
            results = self.search_vectorial(query, limit=10)
        elif search_method == 'hybrid':
            results = self.search_hybrid(query, limit=10)
        else:
            results = self.search_fulltext(query, limit=10)
        
        if not results:
            return "Aucune information pertinente trouvée dans la base de données."
        
        # Construire le contexte
        context_parts = []
        total_tokens = 0
        max_tokens_per_section = max_tokens // len(results[:5])  # Répartir entre top 5
        
        for i, result in enumerate(results[:10], 1):
            # Estimer les tokens du contenu
            content_tokens = self.processor.estimate_tokens(result.contenu)
            
            # Tronquer si nécessaire
            if content_tokens > max_tokens_per_section:
                content = self.processor.truncate_text(
                    result.contenu,
                    max_tokens=max_tokens_per_section
                )
            else:
                content = result.contenu
            
            # Ajouter au contexte
            section_context = f"""
[Source {i}] Plante: {result.plante_nom} ({result.plante_nom_scientifique})
Section: {result.titre}
Pertinence: {result.score:.2f}

{content}

---
"""
            
            section_tokens = self.processor.estimate_tokens(section_context)
            
            if total_tokens + section_tokens > max_tokens:
                break
            
            context_parts.append(section_context)
            total_tokens += section_tokens
        
        context = "\n".join(context_parts)
        
        logger.info(f"✅ Contexte généré: ~{total_tokens} tokens, {len(context_parts)} sources")
        
        return context


# Test du moteur
if __name__ == "__main__":
    from utils.logger import setup_logger
    
    setup_logger()
    
    logger.info("🧪 Test du moteur de recherche")
    
    engine = SearchEngine()
    
    # Test recherche vectorielle
    logger.info("\n" + "=" * 60)
    logger.info("TEST 1: Recherche vectorielle")
    logger.info("=" * 60)
    
    results = engine.search_vectorial("plante pour le cœur et la circulation", limit=5)
    
    for i, r in enumerate(results, 1):
        logger.info(f"\n{i}. {r.plante_nom} ({r.plante_nom_scientifique})")
        logger.info(f"   Score: {r.score:.3f}")
        logger.info(f"   {r.titre}")
        logger.info(f"   {r.contenu[:150]}...")
    
    # Test contexte RAG
    logger.info("\n" + "=" * 60)
    logger.info("TEST 2: Contexte RAG")
    logger.info("=" * 60)
    
    context = engine.get_context_for_rag(
        "Quelle plante utiliser pour améliorer la circulation sanguine ?",
        max_tokens=2000
    )
    
    logger.info(f"\nContexte généré ({len(context)} caractères):")
    logger.info(context[:500] + "...")