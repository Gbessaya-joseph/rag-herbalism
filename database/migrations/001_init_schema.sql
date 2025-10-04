-- Fichier: database/migrations/001_init_schema.sql
-- Schéma initial pour la base de données Supabase
-- À exécuter dans l'éditeur SQL de Supabase

-- Extension pour les vecteurs (embeddings)
CREATE EXTENSION IF NOT EXISTS vector;

-- =====================================================
-- TABLE: sources
-- =====================================================
CREATE TABLE IF NOT EXISTS sources (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nom TEXT UNIQUE NOT NULL,
    type TEXT NOT NULL, -- 'web', 'pdf', 'api'
    url_base TEXT,
    description TEXT,
    actif BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW()
);

-- =====================================================
-- TABLE: plantes
-- =====================================================
CREATE TABLE IF NOT EXISTS plantes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nom_commun TEXT NOT NULL,
    nom_scientifique TEXT NOT NULL UNIQUE,
    synonymes TEXT[],
    famille_botanique TEXT,
    
    -- Références
    source_id UUID REFERENCES sources(id),
    url_source TEXT,
    date_scraping TIMESTAMP DEFAULT NOW(),
    
    -- Index de recherche full-text
    search_vector tsvector GENERATED ALWAYS AS (
        to_tsvector('french', coalesce(nom_commun, '') || ' ' || coalesce(nom_scientifique, ''))
    ) STORED,
    
    created_at TIMESTAMP DEFAULT NOW()
);

-- =====================================================
-- TABLE: sections_plantes
-- =====================================================
CREATE TABLE IF NOT EXISTS sections_plantes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    plante_id UUID REFERENCES plantes(id) ON DELETE CASCADE,
    
    -- Contenu
    type_section TEXT NOT NULL, 
    -- 'origine_usages', 'mecanisme_action', 'efficacite', 'utilisation', 'autre'
    titre TEXT NOT NULL,
    contenu TEXT NOT NULL,
    nombre_caracteres INT,
    
    -- Embedding vectoriel (384 dimensions pour paraphrase-multilingual-MiniLM-L12-v2)
    embedding VECTOR(384),
    
    -- Métadonnées JSONB pour flexibilité
    metadata JSONB DEFAULT '{}'::jsonb,
    
    -- Index de recherche full-text
    search_vector tsvector GENERATED ALWAYS AS (
        to_tsvector('french', coalesce(titre, '') || ' ' || coalesce(contenu, ''))
    ) STORED,
    
    created_at TIMESTAMP DEFAULT NOW()
);

-- =====================================================
-- TABLE: documents_pdf
-- =====================================================
CREATE TABLE IF NOT EXISTS documents_pdf (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nom_fichier TEXT NOT NULL,
    chemin_stockage TEXT,
    source_id UUID REFERENCES sources(id),
    nombre_pages INT,
    statut_extraction TEXT DEFAULT 'en_attente', -- 'en_attente', 'extrait', 'erreur'
    metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP DEFAULT NOW()
);

-- =====================================================
-- TABLE: chunks_pdf
-- =====================================================
CREATE TABLE IF NOT EXISTS chunks_pdf (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID REFERENCES documents_pdf(id) ON DELETE CASCADE,
    plante_id UUID REFERENCES plantes(id),
    
    contenu TEXT NOT NULL,
    numero_page INT,
    position_debut INT,
    position_fin INT,
    
    -- Embedding
    embedding VECTOR(384),
    
    metadata JSONB DEFAULT '{}'::jsonb,
    
    search_vector tsvector GENERATED ALWAYS AS (
        to_tsvector('french', contenu)
    ) STORED,
    
    created_at TIMESTAMP DEFAULT NOW()
);

-- =====================================================
-- INDEX pour recherche vectorielle
-- =====================================================
CREATE INDEX IF NOT EXISTS idx_sections_embedding 
ON sections_plantes USING ivfflat (embedding vector_cosine_ops) 
WITH (lists = 100);

CREATE INDEX IF NOT EXISTS idx_chunks_embedding 
ON chunks_pdf USING ivfflat (embedding vector_cosine_ops) 
WITH (lists = 100);

-- =====================================================
-- INDEX pour recherche full-text
-- =====================================================
CREATE INDEX IF NOT EXISTS idx_plantes_search 
ON plantes USING gin(search_vector);

CREATE INDEX IF NOT EXISTS idx_sections_search 
ON sections_plantes USING gin(search_vector);

CREATE INDEX IF NOT EXISTS idx_chunks_search 
ON chunks_pdf USING gin(search_vector);

-- =====================================================
-- INDEX classiques
-- =====================================================
CREATE INDEX IF NOT EXISTS idx_plantes_nom_commun 
ON plantes(nom_commun);

CREATE INDEX IF NOT EXISTS idx_plantes_nom_scientifique 
ON plantes(nom_scientifique);

CREATE INDEX IF NOT EXISTS idx_sections_plante_id 
ON sections_plantes(plante_id);

CREATE INDEX IF NOT EXISTS idx_sections_type 
ON sections_plantes(type_section);

CREATE INDEX IF NOT EXISTS idx_chunks_document_id 
ON chunks_pdf(document_id);

CREATE INDEX IF NOT EXISTS idx_chunks_plante_id 
ON chunks_pdf(plante_id);

-- =====================================================
-- FONCTION: Recherche hybride (full-text + vectorielle)
-- =====================================================
CREATE OR REPLACE FUNCTION recherche_hybride(
    query_text TEXT,
    query_embedding VECTOR(384),
    limit_resultat INT DEFAULT 10,
    seuil_similarite FLOAT DEFAULT 0.5
)
RETURNS TABLE (
    id UUID,
    plante_nom TEXT,
    titre TEXT,
    contenu TEXT,
    similarite FLOAT,
    score_fulltext FLOAT,
    score_combine FLOAT
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        s.id,
        p.nom_commun as plante_nom,
        s.titre,
        s.contenu,
        (1 - (s.embedding <=> query_embedding))::FLOAT as similarite,
        ts_rank(s.search_vector, plainto_tsquery('french', query_text))::FLOAT as score_fulltext,
        (
            (1 - (s.embedding <=> query_embedding)) * 0.7 + 
            ts_rank(s.search_vector, plainto_tsquery('french', query_text)) * 0.3
        )::FLOAT as score_combine
    FROM sections_plantes s
    JOIN plantes p ON s.plante_id = p.id
    WHERE 
        s.embedding IS NOT NULL
        AND (
            (1 - (s.embedding <=> query_embedding)) > seuil_similarite
            OR s.search_vector @@ plainto_tsquery('french', query_text)
        )
    ORDER BY score_combine DESC
    LIMIT limit_resultat;
END;
$$ LANGUAGE plpgsql;

-- =====================================================
-- DONNÉES INITIALES: Source VIDAL
-- =====================================================
INSERT INTO sources (nom, type, url_base, description) 
VALUES (
    'VIDAL', 
    'web', 
    'https://www.vidal.fr/parapharmacie/phytotherapie-plantes/', 
    'Base de données pharmaceutique française - Section phytothérapie'
)
ON CONFLICT (nom) DO NOTHING;

-- =====================================================
-- COMMENTAIRES pour documentation
-- =====================================================
COMMENT ON TABLE sources IS 'Sources de données (sites web, PDFs, APIs)';
COMMENT ON TABLE plantes IS 'Catalogue des plantes médicinales';
COMMENT ON TABLE sections_plantes IS 'Sections de contenu des plantes (chunks pour RAG)';
COMMENT ON TABLE documents_pdf IS 'Documents PDF importés';
COMMENT ON TABLE chunks_pdf IS 'Chunks extraits des PDFs';

COMMENT ON COLUMN sections_plantes.embedding IS 'Vecteur d''embedding (384 dim) pour recherche sémantique';
COMMENT ON COLUMN sections_plantes.metadata IS 'Métadonnées flexibles en JSON (mots-clés, dates, etc.)';

-- =====================================================
-- FIN DU SCHÉMA
-- =====================================================