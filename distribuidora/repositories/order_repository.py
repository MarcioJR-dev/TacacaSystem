from __future__ import annotations

from typing import Any

from distribuidora.database import Database


class SupplierOrderRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    def create(
        self,
        supplier_name: str | None,
        description: str | None,
        scheduled_datetime: str | None,
        created_at: str,
    ) -> int:
        return self.database.execute(
            """
            INSERT INTO supplier_orders (supplier_name, description, scheduled_datetime, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (supplier_name, description, scheduled_datetime, created_at),
        )

    def list_all(self, now_iso: str) -> list[dict[str, Any]]:
        rows = self.database.fetch_all(
            """
            SELECT id, supplier_name, description, scheduled_datetime, status, created_at, received_at
            FROM supplier_orders
            ORDER BY
                CASE
                    WHEN status = 'pending' AND scheduled_datetime IS NOT NULL AND scheduled_datetime < ? THEN 0
                    WHEN status = 'pending' THEN 1
                    ELSE 2
                END,
                CASE WHEN scheduled_datetime IS NULL THEN 1 ELSE 0 END,
                scheduled_datetime ASC,
                id DESC
            """,
            (now_iso,),
        )
        return [dict(row) for row in rows]

    def mark_received(self, order_id: int, received_at: str) -> None:
        self.database.execute(
            """
            UPDATE supplier_orders
            SET status = 'received', received_at = ?
            WHERE id = ?
            """,
            (received_at, order_id),
        )

    def get_by_id(self, order_id: int) -> dict[str, Any] | None:
        row = self.database.fetch_one(
            """
            SELECT id, supplier_name, description, scheduled_datetime, status, created_at, received_at
            FROM supplier_orders
            WHERE id = ?
            """,
            (order_id,),
        )
        return dict(row) if row else None

    def update(
        self,
        order_id: int,
        supplier_name: str | None,
        description: str | None,
        scheduled_datetime: str | None,
    ) -> None:
        self.database.execute(
            """
            UPDATE supplier_orders
            SET supplier_name = ?, description = ?, scheduled_datetime = ?
            WHERE id = ?
            """,
            (supplier_name, description, scheduled_datetime, order_id),
        )

    def delete(self, order_id: int) -> None:
        self.database.execute(
            "DELETE FROM supplier_orders WHERE id = ?",
            (order_id,),
        )

    def list_pending_until(self, end_iso: str) -> list[dict[str, Any]]:
        rows = self.database.fetch_all(
            """
            SELECT id, supplier_name, description, scheduled_datetime
            FROM supplier_orders
            WHERE status = 'pending'
              AND scheduled_datetime IS NOT NULL
              AND scheduled_datetime <= ?
            ORDER BY scheduled_datetime ASC
            """,
            (end_iso,),
        )
        return [dict(row) for row in rows]

    def count_pending(self) -> int:
        row = self.database.fetch_one(
            "SELECT COUNT(*) AS total FROM supplier_orders WHERE status = 'pending'"
        )
        return int(row["total"]) if row else 0
