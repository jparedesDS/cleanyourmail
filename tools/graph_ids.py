"""Local map from Microsoft Graph immutable IDs to stable integer UIDs.

The IMAP-shaped plan and journal code needs integer UIDs and UIDVALIDITY values. Graph has
neither, so this keeps a private SQLite file that assigns them. It is a separate file from
cache.sqlite3 so the shared metadata cache is never changed.
"""
from __future__ import annotations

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
"""


class IdMap:
    def __init__(self, path: Path):
        self.path = Path(path)
        ensure_dir(self.path.parent)
        self.connection = sqlite3.connect(str(self.path), timeout=30)
        self.connection.execute("PRAGMA busy_timeout = 30000")
        self.connection.executescript(SCHEMA)
        self.connection.commit()
        ensure_private_file(self.path)

    def uid(self, immutable_id: str) -> int:
        row = self.connection.execute(
            "SELECT uid FROM ids WHERE immutable_id = ?", (immutable_id,)).fetchone()
        if row:
            return int(row[0])
        cursor = self.connection.execute(
            "INSERT INTO ids (immutable_id) VALUES (?)", (immutable_id,))
        self.connection.commit()
        return int(cursor.lastrowid)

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
        row = self.connection.execute(
            "SELECT uidvalidity FROM folders WHERE folder_id = ?", (folder_id,)).fetchone()
        if row:
            return int(row[0])
        cursor = self.connection.execute(
            "INSERT INTO folders (folder_id) VALUES (?)", (folder_id,))
        self.connection.commit()
        return int(cursor.lastrowid)

    def close(self) -> None:
        try:
            self.connection.close()
        except sqlite3.Error:
            pass
