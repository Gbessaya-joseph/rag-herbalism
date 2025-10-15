-- Fonctions pour résoudre l'erreur PGRST202
-- Source: https://github.com/orgs/supabase/discussions/33069

-- Fonction générique exec_sql

    CREATE OR REPLACE FUNCTION public.exec_sql(params text DEFAULT '', query text DEFAULT '')
    RETURNS json
    LANGUAGE plpgsql
    SECURITY DEFINER
    AS $$
    DECLARE
        result json;
    BEGIN
        -- Pour le moment, on va créer une fonction simple pour terminer PostgREST
        IF query LIKE '%pg_terminate_backend%' THEN
            -- Terminer les processus PostgREST
            PERFORM pg_terminate_backend(pid)
            FROM pg_stat_activity
            WHERE application_name = 'postgrest';
            
            -- Retourner un résultat JSON
            SELECT json_build_object('success', true, 'message', 'PostgREST processes terminated')
            INTO result;
        ELSE
            -- Pour d'autres requêtes, retourner un message
            SELECT json_build_object('success', false, 'message', 'Query not supported')
            INTO result;
        END IF;
        
        RETURN result;
    END;
    $$;
    

-- Fonction spécifique pour terminer PostgREST

    CREATE OR REPLACE FUNCTION public.terminate_postgrest_processes()
    RETURNS json
    LANGUAGE plpgsql
    SECURITY DEFINER
    AS $$
    DECLARE
        terminated_count integer;
        result json;
    BEGIN
        -- Compter et terminer les processus PostgREST
        SELECT COUNT(*)
        INTO terminated_count
        FROM pg_stat_activity
        WHERE application_name = 'postgrest';
        
        -- Terminer les processus
        PERFORM pg_terminate_backend(pid)
        FROM pg_stat_activity
        WHERE application_name = 'postgrest';
        
        -- Retourner le résultat
        SELECT json_build_object(
            'success', true, 
            'message', 'PostgREST processes terminated',
            'terminated_count', terminated_count
        ) INTO result;
        
        RETURN result;
    END;
    $$;
    