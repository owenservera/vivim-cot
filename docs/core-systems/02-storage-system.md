# Storage System (Vault)

**Version:** 2.0.0  
**Last Updated:** March 2026  
**Status:** Production

---

## Overview

The Vault is AITK's local storage engine, built on SQLite. It provides persistent, searchable storage for all captured AI conversations with full-text search, deduplication, and comprehensive metadata tracking.

### Purpose

- **Store** all captured AI conversations locally
- **Index** conversations for fast search and retrieval
- **Deduplicate** conversations to prevent redundant storage
- **Track** domain discovery and provider statistics
- **Export** data in standard formats

### Key Characteristics

| Characteristic | Description |
|----------------|-------------|
| **Local-First** | All data stored on-device first |
| **Zero-Config** | SQLite requires no setup |
| **Full-Text Search** | FTS5-powered search engine |
| **Deduplication** | SHA256-based duplicate detection |
| **Extensible** | JSON fields for flexible metadata |

---

## Database Architecture

### Schema Overview

```sql
-- ─────────────────────────────────────────────────────────────────
-- MAIN CONVERSATION TABLE
-- ─────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS conversations (
    -- Primary key
    rowid           INTEGER PRIMARY KEY AUTOINCREMENT,
    id              TEXT UNIQUE NOT NULL,      -- SHA256 hash (24 chars)
    
    -- Timestamps
    timestamp       TEXT NOT NULL,              -- ISO 8601 UTC
    
    -- Provider/Model identification
    provider        TEXT DEFAULT 'unknown',
    model           TEXT DEFAULT 'unknown',
    
    -- Request metadata
    request_host    TEXT,
    request_url     TEXT,
    request_method  TEXT,
    
    -- The actual text (what you care about)
    prompt_text     TEXT,
    response_text   TEXT,
    
    -- Classification metadata
    confidence      REAL,                       -- 0.0 - 1.0
    signals         TEXT,                       -- JSON array
    is_streaming    INTEGER DEFAULT 0,          -- boolean
    
    -- Full raw data (for forensics)
    request_headers     TEXT,                   -- JSON
    request_body        BLOB,
    response_headers    TEXT,                   -- JSON
    response_body       BLOB,
    response_status     INTEGER,
    
    -- Computed fields
    prompt_hash     TEXT,                       -- SHA256 (16 chars)
    prompt_chars    INTEGER,
    response_chars  INTEGER,
    
    -- User annotations
    tags            TEXT DEFAULT '[]',          -- JSON array
    notes           TEXT DEFAULT '',
    flagged         INTEGER DEFAULT 0
);

-- ─────────────────────────────────────────────────────────────────
-- DOMAIN DISCOVERY TABLE
-- ─────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS domains (
    domain          TEXT PRIMARY KEY,
    first_seen      TEXT,
    last_seen       TEXT,
    hit_count       INTEGER DEFAULT 0,
    is_ai           INTEGER DEFAULT 0,          -- -1=no, 0=unknown, 1=yes
    avg_confidence  REAL DEFAULT 0,
    provider_label  TEXT DEFAULT ''
);

-- ─────────────────────────────────────────────────────────────────
-- FULL-TEXT SEARCH INDEX
-- ─────────────────────────────────────────────────────────────────
CREATE VIRTUAL TABLE IF NOT EXISTS conversations_fts USING fts5(
    prompt_text, 
    response_text, 
    provider, 
    model,
    content='conversations',
    content_rowid='rowid'
);

-- ─────────────────────────────────────────────────────────────────
-- FTS SYNC TRIGGERS
-- ─────────────────────────────────────────────────────────────────
CREATE TRIGGER IF NOT EXISTS conversations_ai 
AFTER INSERT ON conversations BEGIN
    INSERT INTO conversations_fts(rowid, prompt_text, response_text, provider, model)
    VALUES (new.rowid, new.prompt_text, new.response_text, new.provider, new.model);
END;

CREATE TRIGGER IF NOT EXISTS conversations_ai_delete 
AFTER DELETE ON conversations BEGIN
    INSERT INTO conversations_fts(conversations_fts, rowid, prompt_text, response_text, provider, model)
    VALUES ('delete', old.rowid, old.prompt_text, old.response_text, old.provider, old.model);
END;

CREATE TRIGGER IF NOT EXISTS conversations_ai_update 
AFTER UPDATE ON conversations BEGIN
    INSERT INTO conversations_fts(conversations_fts, rowid, prompt_text, response_text, provider, model)
    VALUES ('delete', old.rowid, old.prompt_text, old.response_text, old.provider, old.model);
    INSERT INTO conversations_fts(rowid, prompt_text, response_text, provider, model)
    VALUES (new.rowid, new.prompt_text, new.response_text, new.provider, new.model);
END;
```

### Entity Relationship Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                      VAULT DATABASE SCHEMA                          │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  conversations                                               │   │
│  │  ────────────────                                            │   │
│  │  + rowid (PK)              [INTEGER]                         │   │
│  │  + id (UNIQUE)             [TEXT]                            │   │
│  │  + timestamp               [TEXT]                            │   │
│  │  + provider                [TEXT]                            │   │
│  │  + model                   [TEXT]                            │   │
│  │  + request_host            [TEXT]                            │   │
│  │  + request_url             [TEXT]                            │   │
│  │  + request_method          [TEXT]                            │   │
│  │  + prompt_text             [TEXT]                            │   │
│  │  + response_text           [TEXT]                            │   │
│  │  + confidence              [REAL]                            │   │
│  │  + signals                 [TEXT/JSON]                       │   │
│  │  + is_streaming            [INTEGER]                         │   │
│  │  + request_headers         [TEXT/JSON]                       │   │
│  │  + request_body            [BLOB]                            │   │
│  │  + response_headers        [TEXT/JSON]                       │   │
│  │  + response_body           [BLOB]                            │   │
│  │  + response_status         [INTEGER]                         │   │
│  │  + prompt_hash             [TEXT]                            │   │
│  │  + prompt_chars            [INTEGER]                            │   │
│  │  + response_chars          [INTEGER]                            │   │
│  │  + tags                    [TEXT/JSON]                       │   │
│  │  + notes                   [TEXT]                            │   │
│  │  + flagged                 [INTEGER]                         │   │
│  └─────────────────────────────────────────────────────────────┘   │
│           │                                                         │
│           │ 1:1                                                     │
│           │ (via triggers)                                          │
│           ▼                                                         │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  conversations_fts (FTS5 Virtual Table)                     │   │
│  │  ────────────────────────────────                           │   │
│  │  + rowid (PK)              [INTEGER]                         │   │
│  │  + prompt_text             [TEXT] - indexed                  │   │
│  │  + response_text           [TEXT] - indexed                  │   │
│  │  + provider                [TEXT] - indexed                  │   │
│  │  + model                   [TEXT] - indexed                  │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                     │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  domains                                                     │   │
│  │  ───────────                                                 │   │
│  │  + domain (PK)             [TEXT]                            │   │
│  │  + first_seen              [TEXT]                            │   │
│  │  + last_seen               [TEXT]                            │   │
│  │  + hit_count               [INTEGER]                         │   │
│  │  + is_ai                   [INTEGER]                         │   │
│  │  + avg_confidence          [REAL]                            │   │
│  │  + provider_label          [TEXT]                            │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                     │
│  INDEXES:                                                          │
│  ─────────                                                         │
│  • idx_id (conversations.id)                                       │
│  • idx_timestamp (conversations.timestamp)                         │
│  • idx_provider (conversations.provider)                           │
│  • idx_model (conversations.model)                                 │
│  • idx_prompt_hash (conversations.prompt_hash)                     │
│  • idx_flagged (conversations.flagged)                             │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Storage Operations

### Initialize Vault

```python
"""
Vault initialization creates database schema and configures
optimizations for performance.
"""

import sqlite3
from pathlib import Path
from datetime import datetime, timezone

class Vault:
    def __init__(self, db_path: str = None):
        """
        Initialize Vault database.
        
        Args:
            db_path: Path to SQLite database file
                    Default: ~/.aitk/vault.db (Linux/macOS)
                           %LOCALAPPDATA%\aitk\vault.db (Windows)
        """
        if db_path is None:
            # Platform-specific default path
            import sys
            if sys.platform == "win32":
                local_app_data = os.environ.get("LOCALAPPDATA")
                db_path = Path(local_app_data) / "aitk" / "vault.db"
            else:
                db_path = Path.home() / ".aitk" / "vault.db"
        
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Connect to database
        self.conn = sqlite3.connect(str(self.db_path), timeout=30)
        self.conn.row_factory = sqlite3.Row
        
        # Enable WAL mode for better concurrent access
        self.conn.execute("PRAGMA journal_mode=WAL")
        
        # Set busy timeout
        self.conn.execute("PRAGMA busy_timeout=5000")
        
        # Create schema
        self._create_schema()
    
    def _create_schema(self):
        """Create database schema if not exists."""
        self.conn.executescript(SCHEMA)  # See schema above
        self.conn.commit()
```

### Store Conversation

```python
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
    """
    Store a conversation and return its ID.
    
    Args:
        request_host: Target hostname (e.g., "api.openai.com")
        request_url: Request path (e.g., "/v1/chat/completions")
        request_method: HTTP method (usually "POST")
        request_headers: Request headers (dict)
        request_body: Raw request body (bytes)
        response_status: HTTP status code
        response_headers: Response headers (dict)
        response_body: Raw response body (bytes)
        prompt_text: Extracted user prompt
        response_text: Extracted AI response
        provider: Detected provider name
        model: Detected model name
        confidence: Classification confidence (0.0-1.0)
        signals: List of classification signals
        is_streaming: Whether this was a streaming response
    
    Returns:
        Conversation ID (24-character hex string)
    
    Side Effects:
        - Updates domain discovery table
        - Triggers FTS index update
        - Commits transaction
    """
    import hashlib
    import json
    
    # Generate timestamp and IDs
    now = datetime.now(timezone.utc).isoformat()
    prompt_hash = (
        hashlib.sha256(prompt_text.encode()).hexdigest()[:16]
        if prompt_text else "empty_prompt"
    )
    conv_id = hashlib.sha256(
        f"{now}:{request_host}:{prompt_hash}".encode()
    ).hexdigest()[:24]
    
    # Insert conversation
    self.conn.execute("""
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
    """, (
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
        "[]",  # Initial tags
        "",    # Initial notes
        0,     # Not flagged
    ))
    
    # Update domain tracking
    self.conn.execute("""
        INSERT INTO domains (domain, first_seen, last_seen, hit_count, is_ai, avg_confidence, provider_label)
        VALUES (?, ?, ?, 1, 1, ?, ?)
        ON CONFLICT(domain) DO UPDATE SET
            last_seen = ?,
            hit_count = hit_count + 1,
            avg_confidence = (avg_confidence * hit_count + ?) / (hit_count + 1),
            is_ai = 1,
            provider_label = COALESCE(NULLIF(?, ''), provider_label)
    """, (
        request_host, now, now, confidence, provider,
        now, confidence, provider,
    ))
    
    self.conn.commit()
    
    logger.info(f"Stored conversation {conv_id}: {provider}/{model} @ {request_host}")
    return conv_id
```

### Search Conversations

```python
def search(self, query: str, limit: int = 50) -> list:
    """
    Full-text search across all conversations.
    
    Uses FTS5 (Full-Text Search) for fast, ranked results.
    
    Args:
        query: Search query (FTS5 syntax)
        limit: Maximum results to return
    
    Returns:
        List of matching conversations (most recent first)
    
    Query Syntax:
        - Simple: "python"
        - Phrase: "\"machine learning\""
        - Boolean: "python AND javascript"
        - Prefix: "generat*"
        - Field-specific: "prompt_text:explain"
    
    Examples:
        vault.search("python")
        vault.search("\"machine learning\"")
        vault.search("prompt_text:explain AND response_text:code")
    """
    rows = self.conn.execute("""
        SELECT c.* FROM conversations c
        JOIN conversations_fts fts ON c.rowid = fts.rowid
        WHERE conversations_fts MATCH ?
        ORDER BY c.timestamp DESC
        LIMIT ?
    """, (query, limit)).fetchall()
    
    return [dict(r) for r in rows]


def search_by_tag(self, tag: str, limit: int = 50) -> list:
    """
    Search conversations by tag.
    
    Args:
        tag: Tag to search for (e.g., "provider:openai")
        limit: Maximum results
    
    Returns:
        List of matching conversations
    """
    rows = self.conn.execute("""
        SELECT * FROM conversations
        WHERE tags LIKE ?
        ORDER BY timestamp DESC
        LIMIT ?
    """, (f"%{tag}%", limit)).fetchall()
    
    return [dict(r) for r in rows]
```

### Get Conversations

```python
def recent(self, limit: int = 20) -> list:
    """
    Get most recent conversations.
    
    Args:
        limit: Number of conversations to return
    
    Returns:
        List of recent conversations (with previews)
    """
    rows = self.conn.execute("""
        SELECT id, timestamp, provider, model,
               substr(prompt_text, 1, 100) as prompt_preview,
               prompt_chars, response_chars, confidence
        FROM conversations
        ORDER BY timestamp DESC
        LIMIT ?
    """, (limit,)).fetchall()
    
    return [dict(r) for r in rows]


def get_conversation(self, conv_id: str) -> dict:
    """
    Get full conversation by ID.
    
    Args:
        conv_id: Conversation ID
    
    Returns:
        Full conversation record or None
    """
    row = self.conn.execute(
        "SELECT * FROM conversations WHERE id = ?",
        (conv_id,)
    ).fetchone()
    
    return dict(row) if row else None
```

### Export Data

```python
def export_conversations(self, format: str = "jsonl") -> str:
    """
    Export all conversations.
    
    Args:
        format: Export format ("jsonl" or "json")
    
    Returns:
        Exported data as string
    
    Formats:
        - jsonl: One JSON object per line (streaming-friendly)
        - json: Pretty-printed JSON array
    
    Example (JSONL):
        {"id": "abc123", "timestamp": "...", "provider": "OpenAI", ...}
        {"id": "def456", "timestamp": "...", "provider": "Anthropic", ...}
    
    Example (JSON):
        [
          {"id": "abc123", ...},
          {"id": "def456", ...}
        ]
    """
    rows = self.conn.execute("""
        SELECT id, timestamp, provider, model,
               prompt_text, response_text, confidence
        FROM conversations
        ORDER BY timestamp
    """).fetchall()
    
    if format == "jsonl":
        lines = []
        for r in rows:
            lines.append(json.dumps(dict(r), ensure_ascii=False))
        return "\n".join(lines)
    else:
        return json.dumps(
            [dict(r) for r in rows],
            indent=2,
            ensure_ascii=False,
        )
```

### Statistics

```python
def stats(self) -> dict:
    """
    Get storage statistics.
    
    Returns:
        Dict with statistics:
        - total_conversations
        - unique_providers
        - unique_models
        - unique_domains
        - total_prompt_chars
        - total_response_chars
        - earliest (timestamp)
        - latest (timestamp)
    """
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


def get_providers_summary(self) -> list:
    """
    Get summary of detected providers and models.
    
    Returns:
        List of provider/model statistics:
        - provider
        - model
        - conversation_count
        - total_prompt_chars
        - total_response_chars
        - first_seen
        - last_seen
    """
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
```

---

## Performance Optimization

### Database Configuration

```python
# Optimize SQLite for AITK workload

# Write-Ahead Logging (WAL)
# - Allows concurrent reads during writes
# - Better performance for write-heavy workloads
PRAGMA journal_mode=WAL;

# Busy Timeout
# - Wait 5 seconds if database is locked
# - Prevents "database is locked" errors
PRAGMA busy_timeout=5000;

# Cache Size
# - Keep 2000 pages in memory (~8MB)
PRAGMA cache_size=-2000;

# Synchronous Mode
# - NORMAL: Good balance of safety and speed
PRAGMA synchronous=NORMAL;

# Temporary Store
# - MEMORY: Faster temp tables
PRAGMA temp_store=MEMORY;
```

### Indexing Strategy

```sql
-- Indexes for common query patterns

-- Primary lookups
CREATE INDEX IF NOT EXISTS idx_id ON conversations(id);
CREATE INDEX IF NOT EXISTS idx_timestamp ON conversations(timestamp);

-- Provider/Model filtering
CREATE INDEX IF NOT EXISTS idx_provider ON conversations(provider);
CREATE INDEX IF NOT EXISTS idx_model ON conversations(model);

-- Deduplication
CREATE INDEX IF NOT EXISTS idx_prompt_hash ON conversations(prompt_hash);

-- User features
CREATE INDEX IF NOT EXISTS idx_flagged ON conversations(flagged);

-- Domain discovery
CREATE INDEX IF NOT EXISTS idx_domains_hit_count ON domains(hit_count);
CREATE INDEX IF NOT EXISTS idx_domains_is_ai ON domains(is_ai);
```

### Query Optimization

```python
# Use parameterized queries (prevents SQL injection)
self.conn.execute(
    "SELECT * FROM conversations WHERE id = ?",
    (conv_id,)
)

# Use covering indexes where possible
# (query only indexed columns)
self.conn.execute("""
    SELECT id, timestamp, provider, model
    FROM conversations
    ORDER BY timestamp DESC
    LIMIT 20
""")

# Use EXPLAIN QUERY PLAN to analyze queries
explain = self.conn.execute("""
    EXPLAIN QUERY PLAN
    SELECT * FROM conversations
    WHERE provider = 'OpenAI'
    ORDER BY timestamp DESC
""").fetchall()
```

---

## Data Retention

### Retention Policies

```yaml
# ~/.aitk/config.yaml

storage:
  retention:
    # Maximum age in days (0 = forever)
    max_age_days: 0
    
    # Maximum database size in MB (0 = unlimited)
    max_size_mb: 0
    
    # Cleanup interval in hours
    cleanup_interval_hours: 24
```

### Cleanup Implementation

```python
def cleanup_old_conversations(self, max_age_days: int):
    """
    Remove conversations older than max_age_days.
    
    Args:
        max_age_days: Maximum age in days
    """
    if max_age_days <= 0:
        return  # No retention policy
    
    cutoff = datetime.now(timezone.utc)
    cutoff = cutoff.replace(
        day=cutoff.day - max_age_days
    ).isoformat()
    
    cursor = self.conn.execute("""
        DELETE FROM conversations
        WHERE timestamp < ?
    """, (cutoff,))
    
    deleted = cursor.rowcount
    self.conn.commit()
    
    logger.info(f"Cleaned up {deleted} old conversations")
    return deleted


def cleanup_by_size(self, max_size_mb: int):
    """
    Remove oldest conversations to stay under size limit.
    
    Args:
        max_size_mb: Maximum database size in MB
    """
    if max_size_mb <= 0:
        return  # No size limit
    
    # Check current size
    current_size = self.db_path.stat().st_size / (1024 * 1024)
    
    if current_size <= max_size_mb:
        return  # Under limit
    
    # Delete oldest 10% at a time
    limit = max(100, int(self.stats()["total_conversations"] * 0.1))
    
    self.conn.execute("""
        DELETE FROM conversations
        WHERE id IN (
            SELECT id FROM conversations
            ORDER BY timestamp ASC
            LIMIT ?
        )
    """, (limit,))
    
    self.conn.commit()
    logger.info(f"Cleaned up {limit} oldest conversations")
```

---

## Backup and Recovery

### Backup

```python
def backup(self, backup_path: str = None):
    """
    Create backup of vault database.
    
    Args:
        backup_path: Path for backup file
                    Default: ~/.aitk/backups/vault-<timestamp>.db
    """
    import shutil
    from datetime import datetime
    
    if backup_path is None:
        backup_dir = self.db_path.parent / "backups"
        backup_dir.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup_path = backup_dir / f"vault-{timestamp}.db"
    
    # Use SQLite backup API for consistent backup
    backup_conn = sqlite3.connect(str(backup_path))
    self.conn.backup(backup_conn)
    backup_conn.close()
    
    logger.info(f"Backup created: {backup_path}")
    return str(backup_path)
```

### Recovery

```python
def restore(self, backup_path: str):
    """
    Restore vault from backup.
    
    Args:
        backup_path: Path to backup file
    
    Warning: This overwrites current database!
    """
    import shutil
    
    # Close current connection
    self.conn.close()
    
    # Restore from backup
    shutil.copy2(backup_path, str(self.db_path))
    
    # Reconnect
    self.__init__(str(self.db_path))
    
    logger.info(f"Restored from backup: {backup_path}")
```

---

## Error Handling

### Common Errors

| Error | Cause | Solution |
|-------|-------|----------|
| **Database Locked** | Concurrent write access | Increase busy_timeout, use WAL |
| **Disk Full** | No storage space | Clean up old data, expand disk |
| **Corrupted Database** | Crash during write | Restore from backup |
| **FTS Index Corrupted** | Index sync failure | Rebuild FTS index |

### Error Recovery

```python
def rebuild_fts_index(self):
    """
    Rebuild full-text search index.
    
    Use if FTS queries fail or return inconsistent results.
    """
    # Delete existing FTS index
    self.conn.execute("DROP TABLE IF EXISTS conversations_fts")
    
    # Recreate
    self.conn.execute("""
        CREATE VIRTUAL TABLE conversations_fts USING fts5(
            prompt_text, response_text, provider, model,
            content='conversations',
            content_rowid='rowid'
        )
    """)
    
    # Rebuild from main table
    self.conn.execute("""
        INSERT INTO conversations_fts(rowid, prompt_text, response_text, provider, model)
        SELECT rowid, prompt_text, response_text, provider, model
        FROM conversations
    """)
    
    self.conn.commit()
    logger.info("FTS index rebuilt")
```

---

## API Reference

### Vault Class

```python
from aitk import Vault

# Initialize
vault = Vault()  # Default path
vault = Vault("/custom/path/vault.db")  # Custom path

# Store conversation
conv_id = vault.store_conversation(
    request_host="api.openai.com",
    request_url="/v1/chat/completions",
    # ... (see store_conversation above)
)

# Search
results = vault.search("python programming")
results = vault.search("prompt_text:explain")

# Get conversations
recent = vault.recent(limit=20)
conv = vault.get_conversation("abc123")

# Statistics
stats = vault.stats()
providers = vault.get_providers_summary()
domains = vault.get_discovered_domains()

# Export
jsonl = vault.export_conversations(format="jsonl")
json_data = vault.export_conversations(format="json")

# Tag management
vault.add_tags("conv_id", ["important", "project:x"])
vault.remove_tags("conv_id", ["important"])
tagged = vault.search_by_tag("provider:openai")

# Cleanup
vault.cleanup_old_conversations(max_age_days=30)
vault.cleanup_by_size(max_size_mb=1000)

# Backup/Restore
backup_path = vault.backup()
vault.restore(backup_path)

# Close connection
vault.close()
```

---

## References

- [Architecture Overview](../architecture/01-architecture-overview.md)
- [Identification & Tagging](./01-identification-tagging.md)
- [Search System](./03-search-system.md)
- [SQLite Documentation](https://www.sqlite.org/docs.html)
- [FTS5 Documentation](https://www.sqlite.org/fts5.html)
