from __future__ import annotations

from typing import Any

from distribuidora.database import Database


class ChecklistRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    def list_templates(self, period: str) -> list[dict[str, Any]]:
        rows = self.database.fetch_all(
            """
            SELECT id, period, title, active, created_at
            FROM checklist_templates
            WHERE period = ? AND active = 1
            ORDER BY id ASC
            """,
            (period,),
        )
        return [dict(row) for row in rows]

    def add_template(self, period: str, title: str, created_at: str) -> int:
        return self.database.execute(
            """
            INSERT INTO checklist_templates (period, title, created_at)
            VALUES (?, ?, ?)
            """,
            (period, title, created_at),
        )

    def delete_template(self, template_id: int) -> None:
        self.database.execute(
            """
            UPDATE checklist_cycle_items
            SET template_id = NULL
            WHERE template_id = ?
            """,
            (template_id,),
        )
        self.database.execute(
            "DELETE FROM checklist_templates WHERE id = ?",
            (template_id,),
        )

    def update_template(self, template_id: int, title: str) -> None:
        self.database.execute(
            """
            UPDATE checklist_templates
            SET title = ?
            WHERE id = ?
            """,
            (title, template_id),
        )
        self.database.execute(
            """
            UPDATE checklist_cycle_items
            SET title = ?
            WHERE template_id = ?
            """,
            (title, template_id),
        )

    def get_cycle(self, period: str, cycle_key: str) -> dict[str, Any] | None:
        row = self.database.fetch_one(
            """
            SELECT id, period, cycle_key, status, started_at, finalized_at, pending_summary, created_at
            FROM checklist_cycles
            WHERE period = ? AND cycle_key = ?
            """,
            (period, cycle_key),
        )
        return dict(row) if row else None

    def create_cycle(self, period: str, cycle_key: str, started_at: str, created_at: str) -> int:
        return self.database.execute(
            """
            INSERT INTO checklist_cycles (period, cycle_key, started_at, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (period, cycle_key, started_at, created_at),
        )

    def add_cycle_item(self, cycle_id: int, template_id: int | None, title: str) -> int:
        return self.database.execute(
            """
            INSERT INTO checklist_cycle_items (cycle_id, template_id, title)
            VALUES (?, ?, ?)
            """,
            (cycle_id, template_id, title),
        )

    def list_cycle_items(self, cycle_id: int) -> list[dict[str, Any]]:
        rows = self.database.fetch_all(
            """
            SELECT id, cycle_id, template_id, title, completed, completed_at
            FROM checklist_cycle_items
            WHERE cycle_id = ?
            ORDER BY id ASC
            """,
            (cycle_id,),
        )
        return [dict(row) for row in rows]

    def toggle_item(self, item_id: int, completed: bool, completed_at: str | None) -> None:
        self.database.execute(
            """
            UPDATE checklist_cycle_items
            SET completed = ?, completed_at = ?
            WHERE id = ?
            """,
            (1 if completed else 0, completed_at, item_id),
        )

    def delete_cycle_item(self, item_id: int) -> None:
        self.database.execute(
            "DELETE FROM checklist_cycle_items WHERE id = ?",
            (item_id,),
        )

    def finalize_cycle(self, cycle_id: int, finalized_at: str, pending_summary: str) -> None:
        self.database.execute(
            """
            UPDATE checklist_cycles
            SET status = 'finalized', finalized_at = ?, pending_summary = ?
            WHERE id = ?
            """,
            (finalized_at, pending_summary, cycle_id),
        )

    def list_history(self, period: str, limit: int = 10) -> list[dict[str, Any]]:
        rows = self.database.fetch_all(
            """
            SELECT id, period, cycle_key, status, started_at, finalized_at, pending_summary
            FROM checklist_cycles
            WHERE period = ? AND status = 'finalized'
            ORDER BY finalized_at DESC
            LIMIT ?
            """,
            (period, limit),
        )
        return [dict(row) for row in rows]

    def get_cycle_by_id(self, cycle_id: int) -> dict[str, Any] | None:
        row = self.database.fetch_one(
            """
            SELECT id, period, cycle_key, status, started_at, finalized_at, pending_summary, created_at
            FROM checklist_cycles
            WHERE id = ?
            """,
            (cycle_id,),
        )
        return dict(row) if row else None

    def append_template_to_open_cycle(self, period: str, cycle_key: str, template_id: int, title: str) -> None:
        cycle = self.get_cycle(period, cycle_key)
        if not cycle or cycle["status"] != "open":
            return

        exists = self.database.fetch_one(
            """
            SELECT id FROM checklist_cycle_items
            WHERE cycle_id = ? AND template_id = ?
            """,
            (cycle["id"], template_id),
        )
        if exists:
            return

        self.add_cycle_item(int(cycle["id"]), template_id, title)
