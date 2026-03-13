from __future__ import annotations

from typing import Any

from distribuidora.database import Database


class EventRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    def create(
        self,
        title: str,
        description: str | None,
        event_datetime: str | None,
        source: str,
        source_id: int | None,
        created_at: str,
    ) -> int:
        return self.database.execute(
            """
            INSERT INTO events (title, description, event_datetime, source, source_id, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (title, description, event_datetime, source, source_id, created_at),
        )

    def list_between(self, start_iso: str, end_iso: str) -> list[dict[str, Any]]:
        rows = self.database.fetch_all(
            """
            SELECT id, title, description, event_datetime, source, source_id, created_at
            FROM events
            WHERE event_datetime IS NOT NULL
              AND event_datetime >= ?
              AND event_datetime <= ?
            ORDER BY event_datetime ASC
            """,
            (start_iso, end_iso),
        )
        return [dict(row) for row in rows]

    def list_for_day(self, start_iso: str, end_iso: str) -> list[dict[str, Any]]:
        rows = self.database.fetch_all(
            """
            SELECT id, title, description, event_datetime, source, source_id, created_at
            FROM events
            WHERE event_datetime IS NOT NULL
              AND event_datetime >= ?
              AND event_datetime <= ?
            ORDER BY event_datetime ASC
            """,
            (start_iso, end_iso),
        )
        return [dict(row) for row in rows]

    def list_next(self, end_iso: str) -> list[dict[str, Any]]:
        rows = self.database.fetch_all(
            """
            SELECT id, title, description, event_datetime, source, source_id, created_at
            FROM events
            WHERE event_datetime IS NOT NULL
              AND event_datetime <= ?
            ORDER BY event_datetime ASC
            """,
            (end_iso,),
        )
        return [dict(row) for row in rows]

    def update_manual_event(
        self,
        event_id: int,
        title: str,
        description: str | None,
        event_datetime: str | None,
    ) -> None:
        self.database.execute(
            """
            UPDATE events
            SET title = ?, description = ?, event_datetime = ?
            WHERE id = ? AND source = 'manual'
            """,
            (title, description, event_datetime, event_id),
        )

    def delete_manual_event(self, event_id: int) -> None:
        self.database.execute(
            "DELETE FROM events WHERE id = ? AND source = 'manual'",
            (event_id,),
        )

    def delete_by_source(self, source: str, source_id: int) -> None:
        self.database.execute(
            "DELETE FROM events WHERE source = ? AND source_id = ?",
            (source, source_id),
        )

    def delete_all(self) -> None:
        self.database.execute("DELETE FROM events")

    def list_recent(self, limit: int = 20) -> list[dict[str, Any]]:
        rows = self.database.fetch_all(
            """
            SELECT id, title, description, event_datetime, source, source_id, created_at
            FROM events
            ORDER BY CASE WHEN event_datetime IS NULL THEN 1 ELSE 0 END, event_datetime ASC
            LIMIT ?
            """,
            (limit,),
        )
        return [dict(row) for row in rows]
