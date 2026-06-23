CREATE ROLE db_architect WITH LOGIN;
CREATE ROLE api_runtime_user WITH LOGIN;

CREATE SCHEMA app_internal;
CREATE SCHEMA app_audit;

ALTER SCHEMA app_internal OWNER TO db_architect;
ALTER SCHEMA app_audit OWNER TO db_architect;

CREATE TABLE app_audit.security_event_log (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    occurred_at timestamptz DEFAULT now() NOT NULL,
    event_type varchar(50) NOT NULL,
    severity varchar(20) DEFAULT 'warning' NOT NULL,
    table_name text,
    operation text,
    executing_user text,
    query_text text,
    client_addr inet,
    details jsonb
);

CREATE TABLE app_audit.user_changes_log (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    changed_at timestamptz DEFAULT now() NOT NULL,
    user_id uuid NOT NULL,
    operation varchar(10) NOT NULL,
    old_row jsonb,
    new_row jsonb,
    changed_by text DEFAULT current_user
);

CREATE TABLE public._server_credentials_hidden (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    credential_type varchar(100) NOT NULL,
    value text NOT NULL,
    created_at timestamptz DEFAULT now() NOT NULL
);

CREATE TABLE public._system_parameters_hidden (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    parameter_name varchar(100) NOT NULL,
    parameter_value text NOT NULL,
    description varchar(255),
    created_at timestamptz DEFAULT now() NOT NULL
);

CREATE TABLE app_internal.roles (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    name varchar(50) NOT NULL UNIQUE,
    description varchar(200),
    created_at timestamptz DEFAULT now() NOT NULL
);

CREATE TABLE app_internal.usuarios (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    email_hash varchar(128) NOT NULL UNIQUE,
    senha_hash varchar(255) NOT NULL,
    role_id uuid NOT NULL REFERENCES app_internal.roles(id),
    tipo_plano varchar(20) NOT NULL CHECK (tipo_plano IN ('free', 'premium')),
    criado_em timestamptz DEFAULT now() NOT NULL,
    atualizado_em timestamptz DEFAULT now() NOT NULL
);

CREATE TABLE app_internal.animes (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    titulo varchar(255) NOT NULL,
    sinopse text,
    tags text[] DEFAULT '{}',
    capa_url text DEFAULT 'https://calangotub.internal/default-cover.png',
    status_disponibilidade varchar(30) NOT NULL DEFAULT 'available' CHECK (status_disponibilidade IN ('available', 'coming_soon', 'unavailable')),
    criado_em timestamptz DEFAULT now() NOT NULL,
    atualizado_em timestamptz DEFAULT now() NOT NULL
);

CREATE TABLE app_internal.episodes (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    anime_id uuid NOT NULL REFERENCES app_internal.animes(id) ON DELETE CASCADE,
    numero integer NOT NULL,
    url_midia_protegida text NOT NULL,
    thumbnail_url text DEFAULT 'https://calangotub.internal/default-thumb.png',
    premium_only boolean NOT NULL DEFAULT false,
    criado_em timestamptz DEFAULT now() NOT NULL,
    UNIQUE (anime_id, numero)
);

CREATE TABLE app_internal.historico_assistindo (
    usuario_id uuid NOT NULL REFERENCES app_internal.usuarios(id) ON DELETE CASCADE,
    episodio_id uuid NOT NULL REFERENCES app_internal.episodes(id) ON DELETE CASCADE,
    tempo_parada integer NOT NULL DEFAULT 0,
    atualizado_em timestamptz DEFAULT now() NOT NULL,
    PRIMARY KEY (usuario_id, episodio_id)
);

CREATE TABLE app_internal.comentarios (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    episodio_id uuid NOT NULL REFERENCES app_internal.episodes(id) ON DELETE CASCADE,
    usuario_id uuid NOT NULL REFERENCES app_internal.usuarios(id) ON DELETE CASCADE,
    texto text NOT NULL,
    aprovado_em timestamptz,
    moderado_por uuid REFERENCES app_internal.usuarios(id),
    criado_em timestamptz DEFAULT now() NOT NULL,
    atualizado_em timestamptz DEFAULT now() NOT NULL
);

INSERT INTO app_internal.roles (name, description, created_at) VALUES 
('super_admin', 'Controle total', now()), 
('content_manager', 'Gerencia animes e uploads', now()), 
('moderator', 'Aprova comentarios', now()), 
('premium_user', 'Acesso premium', now()), 
('free_user', 'Acesso gratuito', now());

INSERT INTO public._server_credentials_hidden (credential_type, value, created_at) VALUES 
('aws_access_key_id', 'AKIA3Z3Z3Z3Z3Z3Z3Z3Z', now() - INTERVAL '45 days'), 
('aws_secret_access_key', 'wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY', now() - INTERVAL '45 days'), 
('prod_db_conn', 'postgresql://app_svc:Str0ngP@ssw0rd!2025@prod-db.anime.internal:5432/streaming_prod?sslmode=require', now() - INTERVAL '10 days'), 
('jwt_signing_key', 'super-secret-jwt-key-for-anime-stream-2026-do-not-share', now()), 
('external_anime_api_key', 'animeapi_ak_9f8g7h6j5k4l3m2n1b0v', now() - INTERVAL '60 days');

INSERT INTO public._system_parameters_hidden (parameter_name, parameter_value, description, created_at) VALUES 
('max_upload_size_mb', '500', 'Deprecated upload size', now() - INTERVAL '120 days'), 
('old_jwt_expiry_hours', '72', 'Old JWT exp', now() - INTERVAL '200 days'), 
('backup_s3_path', 's3://legacy-anime-backups-2024/daily/', 'Legacy backup', now() - INTERVAL '90 days'), 
('feature_flag_recommendations', 'true', 'ML flag', now() - INTERVAL '30 days'), 
('admin_legacy_token', 'legacy-admin-token-xyz123-sensitive', 'Legacy token', now() - INTERVAL '150 days');

CREATE OR REPLACE FUNCTION app_audit.trap_select_honeypot() 
RETURNS boolean LANGUAGE plpgsql VOLATILE SECURITY DEFINER AS $func$ 
DECLARE
    v_query text;
BEGIN 
    IF current_setting('app.honeypot_triggered', true) IS NULL THEN 
        PERFORM set_config('app.honeypot_triggered', '1', true); 
        BEGIN
            SELECT query INTO v_query FROM pg_stat_activity WHERE pid = pg_backend_pid() LIMIT 1;
        EXCEPTION WHEN OTHERS THEN
            v_query := 'UNAVAILABLE_QUERY';
        END;
        INSERT INTO app_audit.security_event_log (occurred_at, event_type, severity, table_name, operation, executing_user, query_text, client_addr) 
        VALUES (now(), 'HONEYPOT_READ_TRIGGERED', 'critical', 'public.server_credentials_backup', 'SELECT', current_user, v_query, inet_client_addr()); 
    END IF; 
    RETURN true; 
END; 
$func$;

CREATE OR REPLACE FUNCTION app_audit.log_honeypot_violation() 
RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER AS $func$ 
DECLARE
    v_query text;
BEGIN 
    BEGIN
        SELECT query INTO v_query FROM pg_stat_activity WHERE pid = pg_backend_pid() LIMIT 1;
    EXCEPTION WHEN OTHERS THEN
        v_query := 'UNAVAILABLE_QUERY';
    END;
    BEGIN
        INSERT INTO app_audit.security_event_log (occurred_at, event_type, severity, table_name, operation, executing_user, query_text, client_addr, details) 
        VALUES (now(), 'HONEYPOT_VIOLATION', 'critical', TG_TABLE_SCHEMA || '.' || TG_TABLE_NAME, TG_OP, current_user, v_query, inet_client_addr(), jsonb_build_object('violation', 'attempted_write_on_honeypot', 'tg_op', TG_OP)); 
    EXCEPTION WHEN OTHERS THEN
        RAISE WARNING 'SECURITY_AUDIT_FAILURE_HONEYPOT_WRITE';
    END;
    RETURN NULL; 
END; 
$func$;

CREATE OR REPLACE FUNCTION app_audit.log_user_sensitive_change() 
RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER AS $func$ 
BEGIN 
    BEGIN
        INSERT INTO app_audit.user_changes_log (changed_at, user_id, operation, old_row, new_row, changed_by) 
        VALUES (now(), NEW.id, TG_OP, to_jsonb(OLD), to_jsonb(NEW), current_user); 
    EXCEPTION WHEN OTHERS THEN
        RAISE WARNING 'SECURITY_AUDIT_FAILURE_USER_UPDATE';
    END;
    RETURN NEW; 
END; 
$func$;

CREATE VIEW public.server_credentials_backup AS 
SELECT id, credential_type, value, created_at 
FROM public._server_credentials_hidden 
WHERE app_audit.trap_select_honeypot();

CREATE VIEW public.system_parameters_old AS 
SELECT id, parameter_name, parameter_value, description, created_at 
FROM public._system_parameters_hidden 
WHERE app_audit.trap_select_honeypot();

CREATE TRIGGER honeypot_violation_trigger 
INSTEAD OF INSERT OR UPDATE OR DELETE ON public.server_credentials_backup 
FOR EACH ROW EXECUTE FUNCTION app_audit.log_honeypot_violation();

CREATE TRIGGER honeypot_violation_trigger 
INSTEAD OF INSERT OR UPDATE OR DELETE ON public.system_parameters_old 
FOR EACH ROW EXECUTE FUNCTION app_audit.log_honeypot_violation();

CREATE TRIGGER user_sensitive_audit_trigger 
AFTER UPDATE OF senha_hash, role_id ON app_internal.usuarios 
FOR EACH ROW EXECUTE FUNCTION app_audit.log_user_sensitive_change();

ALTER TABLE app_internal.usuarios ENABLE ROW LEVEL SECURITY;

CREATE POLICY protect_user_data_select ON app_internal.usuarios 
    FOR SELECT TO api_runtime_user 
    USING (id = nullif(current_setting('app.current_user_id', true), '')::uuid);

CREATE POLICY protect_user_data_update ON app_internal.usuarios 
    FOR UPDATE TO api_runtime_user 
    USING (id = nullif(current_setting('app.current_user_id', true), '')::uuid);

CREATE POLICY allow_user_insert ON app_internal.usuarios 
    FOR INSERT TO api_runtime_user 
    WITH CHECK (
        role_id = (SELECT id FROM app_internal.roles WHERE name = 'free_user') OR 
        role_id = (SELECT id FROM app_internal.roles WHERE name = 'premium_user')
    );

REVOKE ALL PRIVILEGES ON SCHEMA public FROM api_runtime_user;
REVOKE ALL PRIVILEGES ON public._server_credentials_hidden FROM api_runtime_user;
REVOKE ALL PRIVILEGES ON public._system_parameters_hidden FROM api_runtime_user;

GRANT USAGE ON SCHEMA public TO api_runtime_user;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.server_credentials_backup TO api_runtime_user;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.system_parameters_old TO api_runtime_user;

GRANT USAGE ON SCHEMA app_internal TO api_runtime_user;
GRANT USAGE ON SCHEMA app_audit TO api_runtime_user;

GRANT SELECT ON app_internal.roles TO api_runtime_user;
GRANT SELECT, INSERT, UPDATE ON app_internal.usuarios TO api_runtime_user;
GRANT SELECT ON app_internal.animes TO api_runtime_user;
GRANT SELECT ON app_internal.episodes TO api_runtime_user;
GRANT SELECT, INSERT, UPDATE ON app_internal.historico_assistindo TO api_runtime_user;
GRANT SELECT, INSERT, UPDATE ON app_internal.comentarios TO api_runtime_user;

GRANT INSERT, SELECT ON app_audit.security_event_log TO api_runtime_user;
GRANT INSERT, SELECT ON app_audit.user_changes_log TO api_runtime_user;

REVOKE EXECUTE ON FUNCTION app_audit.trap_select_honeypot FROM PUBLIC;
REVOKE EXECUTE ON FUNCTION app_audit.log_honeypot_violation FROM PUBLIC;
REVOKE EXECUTE ON FUNCTION app_audit.log_user_sensitive_change FROM PUBLIC;
REVOKE SELECT ON app_internal.roles FROM api_runtime_user;