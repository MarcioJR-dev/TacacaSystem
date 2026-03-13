from __future__ import annotations

from typing import Any

from distribuidora.database import Database


class DebtRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    def create(
        self,
        customer_id: int | None,
        customer_name_snapshot: str | None,
        description: str | None,
        amount: float | None,
        due_datetime: str | None,
        created_at: str,
    ) -> int:
        return self.database.execute(
            """
            INSERT INTO debts (
                customer_id,
                customer_name_snapshot,
                description,
                amount,
                due_datetime,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (customer_id, customer_name_snapshot, description, amount, due_datetime, created_at),
        )

    def list_all(self, now_iso: str) -> list[dict[str, Any]]:
        rows = self.database.fetch_all(
            """
            SELECT
                d.id,
                d.customer_id,
                d.customer_name_snapshot,
                d.description,
                d.amount,
                d.due_datetime,
                d.status,
                d.created_at,
                d.paid_at,
                c.name AS customer_name
            FROM debts d
            LEFT JOIN customers c ON c.id = d.customer_id
            ORDER BY
                CASE
                    WHEN d.status = 'pending' AND d.due_datetime IS NOT NULL AND d.due_datetime < ? THEN 0
                    WHEN d.status = 'pending' THEN 1
                    ELSE 2
                END,
                CASE WHEN d.due_datetime IS NULL THEN 1 ELSE 0 END,
                d.due_datetime ASC,
                d.id DESC
            """,
            (now_iso,),
        )
        return [dict(row) for row in rows]

    def mark_paid(self, debt_id: int, paid_at: str) -> None:
        self.database.execute(
            """
            UPDATE debts
            SET status = 'paid', paid_at = ?
            WHERE id = ?
            """,
            (paid_at, debt_id),
        )

    def get_by_id(self, debt_id: int) -> dict[str, Any] | None:
        row = self.database.fetch_one(
            """
            SELECT
                d.id,
                d.customer_id,
                d.customer_name_snapshot,
                d.description,
                d.amount,
                d.due_datetime,
                d.status,
                d.created_at,
                d.paid_at,
                c.name AS customer_name
            FROM debts d
            LEFT JOIN customers c ON c.id = d.customer_id
            WHERE d.id = ?
            """,
            (debt_id,),
        )
        return dict(row) if row else None

    def update(
        self,
        debt_id: int,
        customer_id: int | None,
        customer_name_snapshot: str | None,
        description: str | None,
        amount: float | None,
        due_datetime: str | None,
    ) -> None:
        self.database.execute(
            """
            UPDATE debts
            SET customer_id = ?,
                customer_name_snapshot = ?,
                description = ?,
                amount = ?,
                due_datetime = ?
            WHERE id = ?
            """,
            (customer_id, customer_name_snapshot, description, amount, due_datetime, debt_id),
        )

    def delete(self, debt_id: int) -> None:
        self.database.execute(
            "DELETE FROM debts WHERE id = ?",
            (debt_id,),
        )

    def list_pending_until(self, end_iso: str) -> list[dict[str, Any]]:
        rows = self.database.fetch_all(
            """
            SELECT
                d.id,
                COALESCE(c.name, d.customer_name_snapshot, 'Sem cliente') AS customer_label,
                d.description,
                d.amount,
                d.due_datetime
            FROM debts d
            LEFT JOIN customers c ON c.id = d.customer_id
            WHERE d.status = 'pending'
              AND d.due_datetime IS NOT NULL
              AND d.due_datetime <= ?
            ORDER BY d.due_datetime ASC
            """,
            (end_iso,),
        )
        return [dict(row) for row in rows]

    def count_pending(self) -> int:
        row = self.database.fetch_one(
            "SELECT COUNT(*) AS total FROM debts WHERE status = 'pending'"
        )
        return int(row["total"]) if row else 0
