"""
AITK Vault - Local conversation storage
All data stays on YOUR machine.
"""

import hashlib
import json
import logging
import platform as stdlib_platform
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

from .config import settings

logger = logging.getLogger("aitk.vault")

if stdlib_platform.system() == "Windows":
    import os

    local_app_data = os.environ.get("LOCALAPPDATA")
    if not local_app_data:
        local_app_data = os.path.join(os.environ.get("USERPROFILE", ""), "AppData", "Local")
    VAULT_DIR = Path(local_app_data) / "aitk"
else:
    VAULT_DIR = Path.home() / ".aitk"
VAULT_DB = VAULT_DIR / "vault.db"

_vault_log_path = VAULT_DIR / "logs" / "vault.log"
_vault_log_path.parent.mkdir(parents=True, exist_ok=True)
if not logger.handlers:
    _vh = logging.FileHandler(str(_vault_log_path), mode="a", encoding="utf-8")
    _vh.setLevel(logging.DEBUG)
    _vh.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    logger.addHandler(_vh)

# Connection pooling - single shared connection
_vault_lock = threading.Lock()
_vault_connection = None

SCHEMA = """
PRAGMA journal_mode=WAL;
PRAGMA busy_timeout=5000;

CREATE TABLE IF NOT EXISTS conversations (
    rowid           INTEGER PRIMARY KEY AUTOINCREMENT,
    id              TEXT UNIQUE NOT NULL,
    timestamp       TEXT NOT NULL,
    provider        TEXT DEFAULT 'unknown',
    model           TEXT DEFAULT 'unknown',

    -- Request data
    request_host    TEXT,
    request_url     TEXT,
    request_method  TEXT,

    -- The actual text (what you care about)
    prompt_text     TEXT,
    response_text   TEXT,

    -- Classification metadata
    confidence      REAL,
    signals         TEXT,   -- JSON array of signals that fired
    is_streaming    INTEGER DEFAULT 0,

    -- Full raw data (for forensics)
    request_headers  TEXT,  -- JSON
    request_body     BLOB,
    response_headers TEXT,  -- JSON
    response_body    BLOB,
    response_status  INTEGER,

    -- Computed
    prompt_hash     TEXT,   -- SHA256 of prompt for dedup
    prompt_chars    INTEGER,
    response_chars  INTEGER,

    -- User annotations
    tags            TEXT DEFAULT '[]',
    notes           TEXT DEFAULT '',
    flagged         INTEGER DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_id ON conversations(id);
CREATE INDEX IF NOT EXISTS idx_timestamp ON conversations(timestamp);
CREATE INDEX IF NOT EXISTS idx_provider ON conversations(provider);
CREATE INDEX IF NOT EXISTS idx_model ON conversations(model);
CREATE INDEX IF NOT EXISTS idx_prompt_hash ON conversations(prompt_hash);
CREATE INDEX IF NOT EXISTS idx_flagged ON conversations(flagged);

-- Domain discovery: track ALL domains, auto-learn which are AI
CREATE TABLE IF NOT EXISTS domains (
    domain          TEXT PRIMARY KEY,
    first_seen      TEXT,
    last_seen       TEXT,
    hit_count       INTEGER DEFAULT 0,
    is_ai           INTEGER DEFAULT 0,    -- 0=unknown, 1=confirmed AI, -1=confirmed not
    avg_confidence  REAL DEFAULT 0,
    provider_label  TEXT DEFAULT '',
    is_webui        INTEGER DEFAULT 0
);

-- Full-text search on your conversations
CREATE VIRTUAL TABLE IF NOT EXISTS conversations_fts USING fts5(
    prompt_text, response_text, provider, model,
    content='conversations',
    content_rowid='rowid'
);

-- Triggers to keep FTS in sync
CREATE TRIGGER IF NOT EXISTS conversations_ai AFTER INSERT ON conversations BEGIN
    INSERT INTO conversations_fts(rowid, prompt_text, response_text, provider, model)
    VALUES (new.rowid, new.prompt_text, new.response_text, new.provider, new.model);
END;

CREATE TRIGGER IF NOT EXISTS conversations_ai_delete AFTER DELETE ON conversations BEGIN
    INSERT INTO conversations_fts(conversations_fts, rowid, prompt_text, response_text, provider, model)
    VALUES ('delete', old.rowid, old.prompt_text, old.response_text, old.provider, old.model);
END;

CREATE TRIGGER IF NOT EXISTS conversations_ai_update AFTER UPDATE ON conversations BEGIN
    INSERT INTO conversations_fts(conversations_fts, rowid, prompt_text, response_text, provider, model)
    VALUES ('delete', old.rowid, old.prompt_text, old.response_text, old.provider, old.model);
    INSERT INTO conversations_fts(rowid, prompt_text, response_text, provider, model)
    VALUES (new.rowid, new.prompt_text, new.response_text, new.provider, new.model);
END;
"""


class Vault:
    def __init__(self, db_path: str | None = None):
        global _vault_connection
        self.db_path = db_path or settings.storage.database_path or VAULT_DB
        logger.info(f"Vault initializing with db_path: {self.db_path}")
        self.db_path = Path(self.db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        with _vault_lock:
            if _vault_connection is None:
                # Use check_same_thread=False for multi-threaded access
                _vault_connection = sqlite3.connect(
                    str(self.db_path),
                    timeout=30,
                    check_same_thread=False
                )
                _vault_connection.row_factory = sqlite3.Row
                _vault_connection.executescript(SCHEMA)
                logger.info(f"Vault database initialized: {self.db_path}")

        self.conn = _vault_connection

    def close(self):
        pass

    def store_conversation(
        self,
        *,
        request_host: str,
        request_url: str,
        request_method: str,
        request_headers: dict,
        request_body: bytes,
        response_status: int,
        response_headers: dict,
        response_body: bytes,
        prompt_text: str,
        response_text: str,
        provider: str,
        model: str,
        confidence: float,
        signals: list,
        is_streaming: bool,
    ) -> str:
        now = datetime.now(timezone.utc).isoformat()
        prompt_hash = (
            hashlib.sha256(prompt_text.encode()).hexdigest()[:16] if prompt_text else "empty_prompt"
        )
        conv_id = hashlib.sha256(f"{now}:{request_host}:{prompt_hash}".encode()).hexdigest()[:24]

        logger.debug(f"Storing conversation {conv_id} from {provider}/{model}")

        with _vault_lock:
            self.conn.execute(
                """
            INSERT INTO conversations (
                id, timestamp, provider, model,
                request_host, request_url, request_method,
                prompt_text, response_text,
                confidence, signals, is_streaming,
                request_headers, request_body,
                response_headers, response_body, response_status,
                prompt_hash, prompt_chars, response_chars,
                tags, notes, flagged
            ) VALUES (
                ?, ?, ?, ?,
                ?, ?, ?,
                ?, ?,
                ?, ?, ?,
                ?, ?,
                ?, ?, ?,
                ?, ?, ?,
                ?, ?, ?
            )
        """,
                (
                    conv_id,
                    now,
                    provider or "unknown",
                    model or "unknown",
                    request_host,
                    request_url,
                    request_method,
                    prompt_text,
                    response_text,
                    confidence,
                    json.dumps(signals),
                    int(is_streaming),
                    json.dumps(dict(request_headers)),
                    request_body,
                    json.dumps(dict(response_headers)),
                    response_body,
                    response_status,
                    prompt_hash,
                    len(prompt_text),
                    len(response_text),
                    "[]",
                    "",
                    0,
                ),
            )

        # Update domain tracking
        self.conn.execute(
            """
            INSERT INTO domains (domain, first_seen, last_seen, hit_count, is_ai, avg_confidence, provider_label)
            VALUES (?, ?, ?, 1, 1, ?, ?)
            ON CONFLICT(domain) DO UPDATE SET
                last_seen = ?,
                hit_count = hit_count + 1,
                avg_confidence = (avg_confidence * hit_count + ?) / (hit_count + 1),
                is_ai = 1,
                provider_label = COALESCE(NULLIF(?, ''), provider_label)
        """,
            (request_host, now, now, confidence, provider, now, confidence, provider),
        )

        self.conn.commit()
        logger.info(f"Stored conversation {conv_id}: {provider}/{model} @ {request_host}")
        return conv_id

    def search(self, query: str, limit: int = 50) -> list:
        """Full-text search across all your AI conversations."""
        with _vault_lock:
            rows = self.conn.execute(
                """
                SELECT c.* FROM conversations c
                JOIN conversations_fts fts ON c.rowid = fts.rowid
                WHERE conversations_fts MATCH ?
                ORDER BY c.timestamp DESC
                LIMIT ?
            """,
                (query, limit),
            ).fetchall()
        return [dict(r) for r in rows]

    def recent(self, limit: int = 20) -> list:
        with _vault_lock:
            rows = self.conn.execute(
                """
                SELECT id, timestamp, provider, model,
                       substr(prompt_text, 1, 100) as prompt_preview,
                       prompt_chars, response_chars, confidence
                FROM conversations
                ORDER BY timestamp DESC LIMIT ?
            """,
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def get_conversation(self, conv_id: str) -> dict | None:
        with _vault_lock:
            row = self.conn.execute(
                "SELECT * FROM conversations WHERE id = ?", (conv_id,)
            ).fetchone()
        return dict(row) if row else None

    def get_providers_summary(self) -> list:
        with _vault_lock:
            rows = self.conn.execute("""
                SELECT provider, model,
                       COUNT(*) as conversation_count,
                       SUM(prompt_chars) as total_prompt_chars,
                       SUM(response_chars) as total_response_chars,
                       MIN(timestamp) as first_seen,
                       MAX(timestamp) as last_seen
                FROM conversations
                GROUP BY provider, model
                ORDER BY conversation_count DESC
        """).fetchall()
        return [dict(r) for r in rows]

    def get_discovered_domains(self) -> list:
        with _vault_lock:
            rows = self.conn.execute("""
                SELECT * FROM domains ORDER BY hit_count DESC
            """).fetchall()
        return [dict(r) for r in rows]

    def export_conversations(self, format: str = "jsonl") -> str:
        """Export all conversations. YOUR data, YOUR format."""
        with _vault_lock:
            rows = self.conn.execute("""
                SELECT id, timestamp, provider, model,
                       prompt_text, response_text, confidence
                FROM conversations ORDER BY timestamp
            """).fetchall()

        if format == "jsonl":
            lines = []
            for r in rows:
                lines.append(json.dumps(dict(r), ensure_ascii=False))
            return "\n".join(lines)

        return json.dumps([dict(r) for r in rows], indent=2, ensure_ascii=False)

    def stats(self) -> dict:
        with _vault_lock:
            row = self.conn.execute("""
                SELECT
                    COUNT(*) as total_conversations,
                    COUNT(DISTINCT provider) as unique_providers,
                    COUNT(DISTINCT model) as unique_models,
                    COUNT(DISTINCT request_host) as unique_domains,
                    SUM(prompt_chars) as total_prompt_chars,
                    SUM(response_chars) as total_response_chars,
                    MIN(timestamp) as earliest,
                    MAX(timestamp) as latest
                FROM conversations
            """).fetchone()
        return dict(row)
