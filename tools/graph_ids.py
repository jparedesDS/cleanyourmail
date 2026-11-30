"""Local map from Microsoft Graph immutable IDs to stable integer UIDs.

The IMAP-shaped plan and journal code needs integer UIDs and UIDVALIDITY values. Graph has
neither, so this keeps a private SQLite file that assigns them. It is a separate file from
cache.sqlite3 so the shared metadata cache is never changed.

Each map file draws a random epoch when it is created. UIDVALIDITY is
`epoch * 1000 + folder number`, so a recreated or different map file (deleted, or another
machine) always reports a new UIDVALIDITY: the scan then drops cached rows and apply refuses
plans made against the old numbering. The epoch is 1..2**20, so the value stays below 2**31
and fits both a signed SQLite INTEGER and IMAP's 32-bit unsigned UIDVALIDITY.
"""
from __future__ import annotations

import secrets
import sqlite3
from pathlib import Path

from util import ensure_dir, ensure_private_file

SCHEMA = """
CREATE TABLE IF NOT EXISTS ids (
    uid INTEGER PRIMARY KEY AUTOINCREMENT,
    immutable_id TEXT UNIQUE NOT NULL
);
CREATE TABLE IF NOT EXISTS folders (
    uidvalidity INTEGER PRIMARY KEY AUTOINCREMENT,
    folder_id TEXT UNIQUE NOT NULL
);
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value INTEGER NOT NULL
);
"""
EPOCH_LIMIT = 2 ** 20
FOLDERS_PER_EPOCH = 1000


class IdMap:
    def __init__(self, path: Path):
        self.path = Path(path)
        ensure_dir(self.path.parent)
        self.connection = sqlite3.connect(str(self.path), timeout=30)
        self.connection.execute("PRAGMA busy_timeout = 30000")
        # WAL with synchronous=NORMAL keeps one commit per write but skips the fsync on each.
        self.connection.execute("PRAGMA journal_mode = WAL")
        self.connection.execute("PRAGMA synchronous = NORMAL")
        ensure_private_file(self.path)  # before the -wal/-shm files appear: they copy its mode
        self.connection.executescript(SCHEMA)
        self.connection.execute("INSERT OR IGNORE INTO meta (key, value) VALUES ('epoch', ?)",
                                (secrets.randbelow(EPOCH_LIMIT) + 1,))
        self.connection.commit()
        self.epoch = int(self.connection.execute(
            "SELECT value FROM meta WHERE key = 'epoch'").fetchone()[0])
        for suffix in ("-wal", "-shm"):
            ensure_private_file(self.path.with_name(self.path.name + suffix))

    def uid(self, immutable_id: str) -> int:
        query = "SELECT uid FROM ids WHERE immutable_id = ?"
        row = self.connection.execute(query, (immutable_id,)).fetchone()
        if row:
            return int(row[0])
        # Another process may map the same id between the read and the insert: ignore that
        # collision and read the winner's row. (Reading first keeps AUTOINCREMENT gap-free.)
        self.connection.execute(
            "INSERT OR IGNORE INTO ids (immutable_id) VALUES (?)", (immutable_id,))
        self.connection.commit()
        return int(self.connection.execute(query, (immutable_id,)).fetchone()[0])

    def immutable_id(self, uid: int) -> str | None:
        row = self.connection.execute(
            "SELECT immutable_id FROM ids WHERE uid = ?", (uid,)).fetchone()
        return row[0] if row else None

    def adopt(self, uid: int, immutable_id: str) -> None:
        """Re-seed a mapping from the journal. Raises ValueError on a conflicting mapping."""
        existing_id = self.immutable_id(uid)
        row = self.connection.execute(
            "SELECT uid FROM ids WHERE immutable_id = ?", (immutable_id,)).fetchone()
        if existing_id == immutable_id and row and int(row[0]) == uid:
            return
        if existing_id is not None:
            raise ValueError(f"uid {uid} is already mapped to a different message")
        if row:
            raise ValueError("immutable id is already mapped to a different uid")
        self.connection.execute(
            "INSERT INTO ids (uid, immutable_id) VALUES (?, ?)", (uid, immutable_id))
        self.connection.commit()

    def uidvalidity(self, folder_id: str) -> int:
        """This file's epoch folded with the folder's number (see the module docstring)."""
        query = "SELECT uidvalidity FROM folders WHERE folder_id = ?"
        row = self.connection.execute(query, (folder_id,)).fetchone()
        if not row:
            self.connection.execute(
                "INSERT OR IGNORE INTO folders (folder_id) VALUES (?)", (folder_id,))
            self.connection.commit()
            row = self.connection.execute(query, (folder_id,)).fetchone()
        number = int(row[0])
        # A folder number above 999 runs into the next epoch's range; it only collides when
        # a recreated map also drew that neighbouring epoch.
        return self.epoch * FOLDERS_PER_EPOCH + number

    def close(self) -> None:
        try:
            self.connection.close()
        except sqlite3.Error:
            pass
