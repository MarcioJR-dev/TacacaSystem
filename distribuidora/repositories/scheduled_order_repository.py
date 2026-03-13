from __future__ import annotations

from typing import Any

from distribuidora.database import Database


class ScheduledOrderRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    def create(
        self,
        customer_id: int | None,
        customer_name_snapshot: str | None,
        description: str | None,
        scheduled_datetime: str | None,
        created_at: str,
    ) -> int:
        return self.database.execute(
            """
            INSERT INTO scheduled_orders (
                customer_id,
                customer_name_snapshot,
                description,
                scheduled_datetime,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (customer_id, customer_name_snapshot, description, scheduled_datetime, created_at),
        )

    def list_all(self, now_iso: str) -> list[dict[str, Any]]:
        rows = self.database.fetch_all(
            """
            SELECT
                s.id,
                s.customer_id,
                s.customer_name_snapshot,
                s.description,
                s.scheduled_datetime,
                s.status,
                s.created_at,
                s.completed_at,
                c.name AS customer_name
            FROM scheduled_orders s
            LEFT JOIN customers c ON c.id = s.customer_id
            ORDER BY
                CASE
                    WHEN s.status = 'scheduled' AND s.scheduled_datetime IS NOT NULL AND s.scheduled_datetime < ? THEN 0
                    WHEN s.status = 'scheduled' THEN 1
                    ELSE 2
                END,
                CASE WHEN s.scheduled_datetime IS NULL THEN 1 ELSE 0 END,
                s.scheduled_datetime ASC,
                s.id DESC
            """,
            (now_iso,),
        )
        return [dict(row) for row in rows]

    def get_by_id(self, scheduled_order_id: int) -> dict[str, Any] | None:
        row = self.database.fetch_one(
            """
            SELECT
                s.id,
                s.customer_id,
                s.customer_name_snapshot,
                s.description,
                s.scheduled_datetime,
                s.status,
                s.created_at,
                s.completed_at,
                c.name AS customer_name
            FROM scheduled_orders s
            LEFT JOIN customers c ON c.id = s.customer_id
            WHERE s.id = ?
            """,
            (scheduled_order_id,),
        )
        return dict(row) if row else None

    def update(
        self,
        scheduled_order_id: int,
        customer_id: int | None,
        customer_name_snapshot: str | None,
        description: str | None,
        scheduled_datetime: str | None,
    ) -> None:
        self.database.execute(
            """
            UPDATE scheduled_orders
            SET customer_id = ?,
                customer_name_snapshot = ?,
                description = ?,
                scheduled_datetime = ?
            WHERE id = ?
            """,
            (customer_id, customer_name_snapshot, description, scheduled_datetime, scheduled_order_id),
        )

    def mark_completed(self, scheduled_order_id: int, completed_at: str) -> None:
        self.database.execute(
            """
            UPDATE scheduled_orders
            SET status = 'completed', completed_at = ?
            WHERE id = ?
            """,
            (completed_at, scheduled_order_id),
        )

    def delete(self, scheduled_order_id: int) -> None:
        self.database.execute(
            "DELETE FROM scheduled_orders WHERE id = ?",
            (scheduled_order_id,),
        )

    def list_pending_until(self, end_iso: str) -> list[dict[str, Any]]:
        rows = self.database.fetch_all(
            """
            SELECT
                s.id,
                COALESCE(c.name, s.customer_name_snapshot, 'Sem cliente') AS customer_label,
                s.description,
                s.scheduled_datetime
            FROM scheduled_orders s
            LEFT JOIN customers c ON c.id = s.customer_id
            WHERE s.status = 'scheduled'
              AND s.scheduled_datetime IS NOT NULL
              AND s.scheduled_datetime <= ?
            ORDER BY s.scheduled_datetime ASC
            """,
            (end_iso,),
        )
        return [dict(row) for row in rows]

    def count_pending(self) -> int:
        row = self.database.fetch_one(
            "SELECT COUNT(*) AS total FROM scheduled_orders WHERE status = 'scheduled'"
        )
        return int(row["total"]) if row else 0
