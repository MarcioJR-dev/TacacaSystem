from __future__ import annotations

from typing import Any

from distribuidora.database import Database


class BillRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    def create(
        self,
        title: str | None,
        amount: float | None,
        due_datetime: str | None,
        pdf_filename: str | None,
        pdf_original_name: str | None,
        created_at: str,
    ) -> int:
        return self.database.execute(
            """
            INSERT INTO bills (
                title,
                amount,
                due_datetime,
                pdf_filename,
                pdf_original_name,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (title, amount, due_datetime, pdf_filename, pdf_original_name, created_at),
        )

    def list_all(self, now_iso: str) -> list[dict[str, Any]]:
        rows = self.database.fetch_all(
            """
            SELECT id, title, amount, due_datetime, status, pdf_filename, pdf_original_name, created_at, paid_at
            FROM bills
            ORDER BY
                CASE
                    WHEN status = 'pending' AND due_datetime IS NOT NULL AND due_datetime < ? THEN 0
                    WHEN status = 'pending' THEN 1
                    ELSE 2
                END,
                CASE WHEN due_datetime IS NULL THEN 1 ELSE 0 END,
                due_datetime ASC,
                id DESC
            """,
            (now_iso,),
        )
        return [dict(row) for row in rows]

    def mark_paid(self, bill_id: int, paid_at: str) -> None:
        self.database.execute(
            """
            UPDATE bills
            SET status = 'paid', paid_at = ?
            WHERE id = ?
            """,
            (paid_at, bill_id),
        )

    def update(
        self,
        bill_id: int,
        title: str | None,
        amount: float | None,
        due_datetime: str | None,
        pdf_filename: str | None,
        pdf_original_name: str | None,
    ) -> None:
        self.database.execute(
            """
            UPDATE bills
            SET title = ?,
                amount = ?,
                due_datetime = ?,
                pdf_filename = ?,
                pdf_original_name = ?
            WHERE id = ?
            """,
            (title, amount, due_datetime, pdf_filename, pdf_original_name, bill_id),
        )

    def delete(self, bill_id: int) -> None:
        self.database.execute(
            "DELETE FROM bills WHERE id = ?",
            (bill_id,),
        )

    def list_pending_until(self, end_iso: str) -> list[dict[str, Any]]:
        rows = self.database.fetch_all(
            """
            SELECT id, title, amount, due_datetime
            FROM bills
            WHERE status = 'pending'
              AND due_datetime IS NOT NULL
              AND due_datetime <= ?
            ORDER BY due_datetime ASC
            """,
            (end_iso,),
        )
        return [dict(row) for row in rows]

    def count_pending(self) -> int:
        row = self.database.fetch_one(
            "SELECT COUNT(*) AS total FROM bills WHERE status = 'pending'"
        )
        return int(row["total"]) if row else 0

    def get_by_id(self, bill_id: int) -> dict[str, Any] | None:
        row = self.database.fetch_one(
            """
            SELECT id, title, amount, due_datetime, status, pdf_filename, pdf_original_name, created_at, paid_at
            FROM bills
            WHERE id = ?
            """,
            (bill_id,),
        )
        return dict(row) if row else None
