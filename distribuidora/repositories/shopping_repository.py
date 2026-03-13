from __future__ import annotations

from typing import Any

from distribuidora.database import Database


class ShoppingRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    def list_templates(self) -> list[dict[str, Any]]:
        rows = self.database.fetch_all(
            """
            SELECT id, name, created_at
            FROM shopping_templates
            ORDER BY name COLLATE NOCASE ASC
            """
        )
        return [dict(row) for row in rows]

    def create_template(self, name: str, created_at: str) -> int:
        return self.database.execute(
            """
            INSERT INTO shopping_templates (name, created_at)
            VALUES (?, ?)
            """,
            (name, created_at),
        )

    def update_template_name(self, template_id: int, name: str) -> None:
        self.database.execute(
            """
            UPDATE shopping_templates
            SET name = ?
            WHERE id = ?
            """,
            (name, template_id),
        )

    def delete_template(self, template_id: int) -> None:
        run_rows = self.database.fetch_all(
            "SELECT id FROM shopping_runs WHERE template_id = ?",
            (template_id,),
        )
        run_ids = [int(row["id"]) for row in run_rows]
        for run_id in run_ids:
            self.database.execute(
                "DELETE FROM shopping_run_items WHERE run_id = ?",
                (run_id,),
            )
        self.database.execute(
            "DELETE FROM shopping_runs WHERE template_id = ?",
            (template_id,),
        )
        self.database.execute(
            "DELETE FROM shopping_template_items WHERE template_id = ?",
            (template_id,),
        )
        self.database.execute(
            "DELETE FROM shopping_templates WHERE id = ?",
            (template_id,),
        )

    def get_template(self, template_id: int) -> dict[str, Any] | None:
        row = self.database.fetch_one(
            "SELECT id, name, created_at FROM shopping_templates WHERE id = ?",
            (template_id,),
        )
        return dict(row) if row else None

    def list_template_items(self, template_id: int) -> list[dict[str, Any]]:
        rows = self.database.fetch_all(
            """
            SELECT id, template_id, name, position, created_at
            FROM shopping_template_items
            WHERE template_id = ?
            ORDER BY position ASC, id ASC
            """,
            (template_id,),
        )
        return [dict(row) for row in rows]

    def add_template_item(self, template_id: int, name: str, position: int, created_at: str) -> int:
        return self.database.execute(
            """
            INSERT INTO shopping_template_items (template_id, name, position, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (template_id, name, position, created_at),
        )

    def delete_template_item(self, item_id: int) -> None:
        self.database.execute(
            "DELETE FROM shopping_template_items WHERE id = ?",
            (item_id,),
        )

    def update_template_item_name(self, item_id: int, name: str) -> None:
        self.database.execute(
            """
            UPDATE shopping_template_items
            SET name = ?
            WHERE id = ?
            """,
            (name, item_id),
        )

    def get_open_run(self, template_id: int) -> dict[str, Any] | None:
        row = self.database.fetch_one(
            """
            SELECT id, template_id, status, created_at, finalized_at, export_path
            FROM shopping_runs
            WHERE template_id = ? AND status = 'open'
            ORDER BY created_at DESC
            LIMIT 1
            """,
            (template_id,),
        )
        return dict(row) if row else None

    def create_run(self, template_id: int, created_at: str) -> int:
        return self.database.execute(
            """
            INSERT INTO shopping_runs (template_id, created_at)
            VALUES (?, ?)
            """,
            (template_id, created_at),
        )

    def add_run_item(self, run_id: int, name: str) -> int:
        return self.database.execute(
            """
            INSERT INTO shopping_run_items (run_id, name)
            VALUES (?, ?)
            """,
            (run_id, name),
        )

    def list_run_items(self, run_id: int) -> list[dict[str, Any]]:
        rows = self.database.fetch_all(
            """
            SELECT id, run_id, name, checked
            FROM shopping_run_items
            WHERE run_id = ?
            ORDER BY id ASC
            """,
            (run_id,),
        )
        return [dict(row) for row in rows]

    def toggle_run_item(self, item_id: int, checked: bool) -> None:
        self.database.execute(
            "UPDATE shopping_run_items SET checked = ? WHERE id = ?",
            (1 if checked else 0, item_id),
        )

    def finalize_run(self, run_id: int, finalized_at: str, export_path: str) -> None:
        self.database.execute(
            """
            UPDATE shopping_runs
            SET status = 'finalized', finalized_at = ?, export_path = ?
            WHERE id = ?
            """,
            (finalized_at, export_path, run_id),
        )

    def get_run(self, run_id: int) -> dict[str, Any] | None:
        row = self.database.fetch_one(
            """
            SELECT id, template_id, status, created_at, finalized_at, export_path
            FROM shopping_runs
            WHERE id = ?
            """,
            (run_id,),
        )
        return dict(row) if row else None
