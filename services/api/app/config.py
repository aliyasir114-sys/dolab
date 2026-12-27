"""Runtime settings, read from environment variables. No secrets live in the code."""
import ipaddress
import os
import re
import tempfile
from dataclasses import dataclass
from email.utils import parseaddr
from urllib.parse import urlparse

from . import ledger

_DEV_SECRET = "dev-only-secret-not-for-production-use-0000"
# DOLAB_ENV: anything else stops the server, so a misspelt "prod" cannot skip the production checks.
ENVIRONMENTS = ("development", "test", "staging", "production")


@dataclass(frozen=True)
class Settings:
    environment: str
    process_role: str
    database_url: str
    jwt_secret: str
    token_minutes: int
    refresh_days: int
    reset_minutes: int
    media_dir: str
    # Where ZIP exports are built before they are sent (plan 4.3). Never uploaded anywhere.
    export_tmp_dir: str
    # ZIP export limits (plan 4.3), checked against the export's own snapshot.
    export_max_bytes: int  # all photos together
    export_max_files: int  # photos
    export_max_data_bytes: int  # data.json
    export_per_hour: int  # per user, shared by every server instance
    export_concurrency: int  # at once, per server instance
    export_build_seconds: float
    # Photo storage: "local" (DOLAB_MEDIA_DIR; development) or "s3" (plan 4.6).
    storage: str
    s3_bucket: str
    s3_endpoint_url: str | None
    s3_region: str
    # Server-side encryption asked of the provider: "AES256", "aws:kms", or None (CI's MinIO only).
    s3_encryption: str | None
    max_upload_bytes: int
    media_url_seconds: int
    cors_origins: tuple[str, ...]
    # Proxies whose X-Forwarded-For is believed (the load balancer, the web server). Empty: none.
    trusted_proxies: tuple[ipaddress.IPv4Network | ipaddress.IPv6Network, ...]
    # Deletion ledger (plan 4.10.1): the Ed25519 seed that signs entries (a secret, from the
    # secrets manager), its key_id, and where entries are written ("s3": a bucket of its own;
    # "local": a folder, development and tests only).
    ledger_signing_key: str
    ledger_key_id: str
    ledger_storage: str
    ledger_bucket: str
    ledger_dir: str
    # The restore generation (docs/proposals/profile-deletion-ledger-v2.md, 5.3): part of every
    # profile version the API shows, so a version handed out before a restore never matches
    # after it. Injected by the deploy gate from ops/restore-generations.json; required in
    # staging and production, 0 in development and tests.
    restore_generation: int = 0
    # The site's public address (e.g. https://dolab.app), for links in emails. Optional: without
    # it, the reset email gives the code only. Never carries a code or token (notice #123).
    web_url: str = ""
    # Outgoing email over SMTP (notice #127): Mailpit for the local staging, Amazon SES SMTP later.
    # No host: messages stay in memory (tests) and development prints the reset code to its log.
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_tls: str = "starttls"  # "starttls", "tls" (implicit, port 465) or "none" (not in production)
    smtp_user: str = ""
    smtp_password: str = ""
    mail_from: str = ""
    # The market (phase 4, docs/proposals/phase-4-market.md): closed, every path 404, unless
    # DOLAB_MARKET_OPEN=1. Its reviewers are the accounts with these email addresses (lower case),
    # from DOLAB_MARKET_REVIEWERS; with none, nothing can be reviewed, so nothing is published.
    market_open: bool = False
    market_reviewers: tuple[str, ...] = ()
    # The admin panel (phase 4f, X1; notice #176): the accounts with these email addresses (lower
    # case), from DOLAB_ADMINS, see the counts and the list of accounts. An admin reviews the
    # market too. With none, nobody does.
    admins: tuple[str, ...] = ()
    # Type recognition from photos (W2; docs/proposals/type-recognition.md): off unless a provider
    # is named in DOLAB_VISION_PROVIDER. Only "fake" exists until Ali chooses one (T-Q2), and
    # production refuses it. Guesses per account and in all, per hour, across every instance.
    vision_provider: str = ""
    vision_per_hour: int = 20
    vision_global_per_hour: int = 200


def load_settings() -> Settings:
    environment = os.getenv("DOLAB_ENV", "development")
    if environment not in ENVIRONMENTS:
        raise RuntimeError(f"DOLAB_ENV must be one of {', '.join(ENVIRONMENTS)}; got {environment!r}")
    process_role = os.getenv("DOLAB_PROCESS_ROLE", "api")
    if process_role not in ("api", "orphans"):
        raise RuntimeError("DOLAB_PROCESS_ROLE must be 'api' or 'orphans'")
    if process_role == "orphans" and environment not in ("staging", "production"):
        raise RuntimeError(f"DOLAB_PROCESS_ROLE=orphans requires a strict environment, not {environment}")
    strict = environment in ("staging", "production")
    if process_role == "orphans":
        if os.getenv("DOLAB_JWT_SECRET") or os.getenv("DOLAB_LEDGER_SIGNING_KEY"):
            raise RuntimeError("API signing secrets must not be set for DOLAB_PROCESS_ROLE=orphans")
        secret = ""
    else:
        secret = os.getenv("DOLAB_JWT_SECRET", "")
        if not secret:
            if strict:
                raise RuntimeError(f"DOLAB_JWT_SECRET must be set in {environment}")
            secret = _DEV_SECRET
    database_url = os.getenv("DOLAB_DATABASE_URL", "sqlite:///./dolab.db")
    if strict and not database_url.startswith("postgresql"):
        raise RuntimeError(f"DOLAB_DATABASE_URL must be PostgreSQL in {environment}")
    return Settings(
        environment=environment,
        process_role=process_role,
        database_url=database_url,
        jwt_secret=secret,
        token_minutes=int(os.getenv("DOLAB_TOKEN_MINUTES", "15")),
        refresh_days=int(os.getenv("DOLAB_REFRESH_DAYS", "30")),
        reset_minutes=int(os.getenv("DOLAB_RESET_MINUTES", "30")),
        media_dir=os.getenv("DOLAB_MEDIA_DIR", "./media"),
        export_tmp_dir=os.getenv("DOLAB_EXPORT_TMP_DIR", os.path.join(tempfile.gettempdir(), "dolab-exports")),
        export_max_bytes=_positive_int("DOLAB_EXPORT_MAX_BYTES", 500 * 1024 * 1024),
        export_max_files=_positive_int("DOLAB_EXPORT_MAX_FILES", 3000),
        export_max_data_bytes=_positive_int("DOLAB_EXPORT_MAX_DATA_BYTES", 8 * 1024 * 1024),
        export_per_hour=_positive_int("DOLAB_EXPORT_PER_HOUR", 3),
        export_concurrency=_positive_int("DOLAB_EXPORT_CONCURRENCY", 2),
        export_build_seconds=float(_positive_int("DOLAB_EXPORT_BUILD_SECONDS", 120)),
        **_storage_settings(environment),
        **(_orphan_ledger_settings() if process_role == "orphans" else _ledger_settings(environment)),
        max_upload_bytes=int(os.getenv("DOLAB_MAX_UPLOAD_BYTES", str(8 * 1024 * 1024))),
        media_url_seconds=int(os.getenv("DOLAB_MEDIA_URL_SECONDS", "600")),
        cors_origins=_cors_origins(os.getenv("DOLAB_CORS_ORIGINS", "")),
        trusted_proxies=_trusted_proxies(os.getenv("DOLAB_TRUSTED_PROXIES", "")),
        restore_generation=_restore_generation(environment),
        web_url=_web_url(os.getenv("DOLAB_WEB_URL", ""), environment),
        **_smtp_settings(environment),
        market_open=_flag("DOLAB_MARKET_OPEN"),
        market_reviewers=_emails("DOLAB_MARKET_REVIEWERS"),
        admins=_emails("DOLAB_ADMINS"),
        vision_provider=_vision_provider(environment),
        vision_per_hour=_positive_int("DOLAB_VISION_PER_HOUR", 20),
        vision_global_per_hour=_positive_int("DOLAB_VISION_GLOBAL_PER_HOUR", 200),
    )


def _vision_provider(environment: str) -> str:
    name = os.getenv("DOLAB_VISION_PROVIDER", "").strip().lower()
    if name not in ("", "fake"):
        raise RuntimeError(f"DOLAB_VISION_PROVIDER must be empty or 'fake' until a provider is chosen; got {name!r}")
    if name == "fake" and environment == "production":
        raise RuntimeError("DOLAB_VISION_PROVIDER=fake is for tests and development, never production")
    return name


def _emails(name: str) -> tuple[str, ...]:
    """A comma-separated list of email addresses, trimmed, in lower case, sorted, without repeats."""
    return tuple(sorted({email.strip().lower() for email in os.getenv(name, "").split(",") if email.strip()}))


def _flag(name: str) -> bool:
    raw = os.getenv(name, "").strip()
    if raw not in ("", "0", "1"):
        raise RuntimeError(f"{name} must be 0 or 1; got {raw!r}")
    return raw == "1"


def _orphan_ledger_settings() -> dict:
    """Orphan cleanup does not use ledger settings or hold the signing key."""
    return {
        "ledger_signing_key": "",
        "ledger_key_id": "",
        "ledger_storage": "local",
        "ledger_bucket": "",
        "ledger_dir": os.getenv("DOLAB_LEDGER_DIR", "./ledger"),
    }


def require_api_process(settings: Settings) -> None:
    if settings.process_role != "api":
        raise RuntimeError(f"DOLAB_PROCESS_ROLE={settings.process_role} cannot start the API")


def _restore_generation(environment: str) -> int:
    raw = os.getenv("DOLAB_RESTORE_GENERATION")
    if raw is None or raw == "":
        if environment in ("staging", "production"):
            raise RuntimeError(f"DOLAB_RESTORE_GENERATION must be set in {environment}")
        return 0
    if not re.fullmatch(r"0|[1-9][0-9]{0,8}", raw):
        raise RuntimeError("DOLAB_RESTORE_GENERATION must be a whole number from 0 to 999999999")
    return int(raw)


def _ledger_settings(environment: str) -> dict:
    strict = environment in ("staging", "production")
    seed = os.getenv("DOLAB_LEDGER_SIGNING_KEY", "")
    key_id = os.getenv("DOLAB_LEDGER_KEY_ID", "")
    if not seed:
        if strict:
            raise RuntimeError(f"DOLAB_LEDGER_SIGNING_KEY must be set in {environment}")
        # Development and tests: the published test key, so deleting works without secrets.
        seed, key_id = ledger.TEST_SEEDS["test-1"], key_id or "test-1"
    if not ledger._KEY_ID.fullmatch(key_id):
        raise RuntimeError("DOLAB_LEDGER_KEY_ID must be 1 to 32 of a-z, 0-9 and -")
    try:
        # SIG10: the published test keys cannot sign in staging or production.
        ledger.check_signing_key_allowed(environment, ledger.private_key_from_seed(seed))
    except ledger.LedgerError as error:
        # The message names the rule, never the key.
        raise RuntimeError(f"DOLAB_LEDGER_SIGNING_KEY refused: {error.code}") from None
    backend = os.getenv("DOLAB_LEDGER_STORAGE", "s3" if strict else "local")
    if backend not in ("local", "s3"):
        raise RuntimeError("DOLAB_LEDGER_STORAGE must be 'local' or 's3'")
    if strict and backend != "s3":
        raise RuntimeError(f"DOLAB_LEDGER_STORAGE must be 's3' in {environment}")
    bucket = os.getenv("DOLAB_LEDGER_BUCKET", "")
    if backend == "s3":
        if not bucket:
            raise RuntimeError("DOLAB_LEDGER_BUCKET must be set when DOLAB_LEDGER_STORAGE is 's3'")
        if bucket == os.getenv("DOLAB_S3_BUCKET", ""):
            raise RuntimeError("DOLAB_LEDGER_BUCKET must be a bucket of its own, not the photo bucket")
    return {
        "ledger_signing_key": seed,
        "ledger_key_id": key_id,
        "ledger_storage": backend,
        "ledger_bucket": bucket,
        "ledger_dir": os.getenv("DOLAB_LEDGER_DIR", "./ledger"),
    }


def _positive_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw == "":
        return default
    try:
        value = int(raw)
    except ValueError as error:
        raise RuntimeError(f"{name} must be a whole number") from error
    if value < 1:
        raise RuntimeError(f"{name} must be at least 1")
    return value


def _storage_settings(environment: str) -> dict:
    strict = environment in ("staging", "production")
    backend = os.getenv("DOLAB_STORAGE", "local")
    if backend not in ("local", "s3"):
        raise RuntimeError("DOLAB_STORAGE must be 'local' or 's3'")
    if strict and backend != "s3":
        # Several server instances do not share a disk, and a container's disk does not last.
        raise RuntimeError(f"DOLAB_STORAGE must be 's3' in {environment}")
    bucket = os.getenv("DOLAB_S3_BUCKET", "")
    if backend == "s3" and not bucket:
        raise RuntimeError("DOLAB_S3_BUCKET must be set when DOLAB_STORAGE is 's3'")
    encryption = os.getenv("DOLAB_S3_ENCRYPTION", "AES256")
    if encryption not in ("AES256", "aws:kms", "none"):
        raise RuntimeError("DOLAB_S3_ENCRYPTION must be 'AES256', 'aws:kms' or 'none'")
    if strict and encryption == "none":
        raise RuntimeError(f"DOLAB_S3_ENCRYPTION cannot be 'none' in {environment}")
    endpoint_url = os.getenv("DOLAB_S3_ENDPOINT_URL") or None
    if strict and endpoint_url:
        parsed = urlparse(endpoint_url)
        if parsed.scheme != "https" or not parsed.hostname:
            raise RuntimeError(f"DOLAB_S3_ENDPOINT_URL must use https:// in {environment}")
    return {
        "storage": backend,
        "s3_bucket": bucket,
        "s3_endpoint_url": endpoint_url,
        "s3_region": os.getenv("DOLAB_S3_REGION", "us-east-1"),
        "s3_encryption": None if encryption == "none" else encryption,
    }


def _trusted_proxies(raw: str) -> tuple[ipaddress.IPv4Network | ipaddress.IPv6Network, ...]:
    """Addresses or CIDR ranges, comma-separated: "10.0.0.0/8, 192.0.2.7"."""
    if os.getenv("DOLAB_TRUSTED_PROXY_HOPS"):
        # Replaced: a hop count trusted the header whoever sent it. Refuse rather than ignore it.
        raise RuntimeError("DOLAB_TRUSTED_PROXY_HOPS is no longer used; list the proxies in DOLAB_TRUSTED_PROXIES")
    networks = []
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        try:
            networks.append(ipaddress.ip_network(part, strict=True))
        except ValueError as error:
            raise RuntimeError(f"DOLAB_TRUSTED_PROXIES: not an address or range: {part!r}") from error
    return tuple(networks)


def _smtp_settings(environment: str) -> dict:
    """DOLAB_SMTP_*: optional; when DOLAB_SMTP_HOST is set, DOLAB_MAIL_FROM is required."""
    host = os.getenv("DOLAB_SMTP_HOST", "").strip()
    if not host:
        for name in ("DOLAB_SMTP_PORT", "DOLAB_SMTP_TLS", "DOLAB_SMTP_USER", "DOLAB_SMTP_PASSWORD"):
            if os.getenv(name):
                raise RuntimeError(f"{name} is set but DOLAB_SMTP_HOST is not")
        return {}
    if not re.fullmatch(r"[A-Za-z0-9.-]{1,253}", host):
        raise RuntimeError("DOLAB_SMTP_HOST must be a host name or address")
    tls = os.getenv("DOLAB_SMTP_TLS", "starttls")
    if tls not in ("starttls", "tls", "none"):
        raise RuntimeError("DOLAB_SMTP_TLS must be 'starttls', 'tls' or 'none'")
    if tls == "none" and environment == "production":
        # Reset codes would cross the network in clear text.
        raise RuntimeError("DOLAB_SMTP_TLS cannot be 'none' in production")
    port = _positive_int("DOLAB_SMTP_PORT", {"starttls": 587, "tls": 465, "none": 25}[tls])
    if port > 65535:
        raise RuntimeError("DOLAB_SMTP_PORT must be at most 65535")
    user, password = os.getenv("DOLAB_SMTP_USER", ""), os.getenv("DOLAB_SMTP_PASSWORD", "")
    if bool(user) != bool(password):
        raise RuntimeError("DOLAB_SMTP_USER and DOLAB_SMTP_PASSWORD go together")
    if user and tls == "none":
        raise RuntimeError("DOLAB_SMTP_USER needs TLS: the password would cross the network in clear text")
    mail_from = os.getenv("DOLAB_MAIL_FROM", "").strip()
    _name, address = parseaddr(mail_from)
    if not re.fullmatch(r"[^@\s<>]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", address) or "\n" in mail_from or "\r" in mail_from:
        raise RuntimeError("DOLAB_MAIL_FROM must be an address, e.g. 'DOLAB <no-reply@dolab.app>'")
    return {
        "smtp_host": host,
        "smtp_port": port,
        "smtp_tls": tls,
        "smtp_user": user,
        "smtp_password": password,
        "mail_from": mail_from,
    }


def _web_url(raw: str, environment: str) -> str:
    """The site's origin for email links: https (http only for localhost outside production),
    no path, query or fragment, no trailing slash."""
    url = raw.strip().rstrip("/")
    if not url:
        return ""
    # A local staging (notice #129) runs the site on http://localhost; production never does.
    local = environment != "production" and re.fullmatch(r"http://(localhost|127\.0\.0\.1)(:\d{1,5})?", url)
    if not (local or re.fullmatch(r"https://[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+(:\d{1,5})?", url)):
        raise RuntimeError(f"DOLAB_WEB_URL must be the site's https origin, e.g. https://dolab.app; got {raw!r}")
    return url


def _cors_origins(raw: str) -> tuple[str, ...]:
    """Exact origins allowed to call the API from a browser. A wildcard is refused."""
    origins = tuple(origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip())
    for origin in origins:
        if "*" in origin or not origin.startswith(("https://", "http://localhost", "http://127.0.0.1")):
            raise RuntimeError(f"DOLAB_CORS_ORIGINS: not an allowed origin: {origin!r}")
    return origins


settings = load_settings()
