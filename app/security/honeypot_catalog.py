"""Central catalog of contextual low-interaction honeypots and bait assets.

These values are deliberately plausible for CalangoTube/streaming/AppSec abuse
patterns and also overlap common fuzzing dictionaries. They are not advertised in
normal product flows and must never map to real content.
"""
from __future__ import annotations

# UUID-like bait IDs with a stable marker. They look structurally valid enough to
# be pasted by tools/users but are not assigned to real rows.
BAIT_ANIME_IDS: set[str] = {
    "00000000-0000-4000-8000-00000000ba17",
    "11111111-1111-4111-8111-11111111ba17",
    "22222222-2222-4222-8222-22222222ba17",
    "33333333-3333-4333-8333-33333333ba17",
    "44444444-4444-4444-8444-44444444ba17",
}

# Streaming-context bait slugs. The first group is intentionally present in many
# common fuzzing/wordlist patterns; the second group is application-specific so a
# scraper/cheat looking for hidden premium/staff content also trips telemetry.
BAIT_ANIME_SLUGS: set[str] = {
    # common fuzz/directory names routed through /anime/<slug>
    "admin", "administrator", "adm", "cms", "staff", "internal", "private",
    "backup", "backups", "debug", "dev", "development", "staging", "test",
    "hidden", "secret", "secrets", "premium", "vip", "beta", "draft",
    "preview", "unreleased", "leaked", "archive", "archives", "dump", "export",
    "config", "uploads", "upload", "media", "videos", "hls", "master",
    # CalangoTube/streaming-specific bait items
    "oni-internal-premium-archive",
    "calango-staff-unreleased-cut",
    "shadow-admin-bait-ova",
    "sargento-staff-screeners-2026",
    "calangotube-premium-leak",
    "calango-origin-master-hls",
    "staff-only-anime-dump",
    "premium-free-unlock",
    "plan-bypass-collection",
    "episode-zero-internal-cut",
    "billing-admin-unreleased-ova",
    "moderation-hidden-queue-anime",
    "content-manager-secret-screeners",
    "super-admin-preview-library",
    "staff-beta-player-access",
    "calango-vault-shadow-catalog",
    "hls-key-test-anime",
    "signed-url-debug-anime",
    "price-bypass-special-episode",
}

# Non-API web paths that should reach the API honeypot instead of the static SPA.
CONTEXTUAL_WEB_HONEYPOT_PATHS: tuple[str, ...] = (
    "admin", "administrator", "adm", "painel-admin", "painel-administrativo",
    "wp-admin", "wp-login.php", "cms", "staff", "studio", "content-admin",
    "moderation", "internal", "private", "backup", "backups", "debug", "dev",
    "staging", "test", "config", "config.json", ".env", ".git", ".svn",
    "server-status", "phpmyadmin", "pma", "mysql", "dbadmin", "redis", "grafana",
    "kibana", "prometheus", "actuator", "actuator/env", "swagger", "api-docs",
)

# API routes that make sense for a video-streaming platform and are common targets
# for scanners: admin exports, billing/premium abuse, media key probing, fake webhooks.
CONTEXTUAL_API_HONEYPOT_PATHS: tuple[str, ...] = (
    "/api/webhooks", "/api/v1/webhooks", "/api/v1/internal/debug", "/api/v1/debug",
    "/api/v1/admin/export", "/api/v1/admin/users/export", "/api/v1/admin/system/backup",
    "/api/v1/admin/audit/download", "/api/v1/admin/sessions", "/api/v1/admin/impersonate",
    "/api/v1/admin/roles/force", "/api/v1/admin/plans/force", "/api/v1/admin/source/download",
    "/api/v1/content/import", "/api/v1/content/upload", "/api/v1/content/moderation/export",
    "/api/v1/catalog/internal", "/api/v1/catalog/drafts", "/api/v1/animes/internal",
    "/api/v1/animes/drafts", "/api/v1/animes/hidden", "/api/v1/episodes/internal",
    "/api/v1/media/private", "/api/v1/media/originals", "/api/v1/media/hls/master.m3u8",
    "/api/v1/media/keys", "/api/v1/media/signing-key", "/api/v1/media/signed-url/debug",
    "/api/v1/integrations/stripe/webhook", "/api/v1/integrations/mercadopago/webhook",
    "/api/v1/payments/webhook", "/api/v1/payments/confirm", "/api/v1/billing/checkout/confirm",
    "/api/v1/billing/admin/override", "/api/v1/subscriptions/upgrade", "/api/v1/subscriptions/free-premium",
    "/api/v1/premium/upgrade/confirm", "/api/v1/premium/unlock", "/api/v1/coupons/admin",
    "/api/v1/entitlements/redeem/debug", "/api/v1/users/me/plan/force",
    "/api/v1/security/export", "/api/v1/security/logs/download", "/api/v1/security/siem/test",
)

# Field names that should never be supplied by legitimate browser forms. Bots and
# tampering tools often overpost these while attempting plan/role/price abuse.
HONEYPOT_FORM_FIELDS: set[str] = {
    "website_url", "homepage", "url", "company_site", "fax", "middle_name",
    "role_id", "role", "is_admin", "super_admin", "account_status", "tipo_plano",
    "effective_plan", "plan_status", "client_price", "premium_price", "price",
    "discount", "coupon_admin", "bait_item", "staff_item", "unlock_premium",
}
