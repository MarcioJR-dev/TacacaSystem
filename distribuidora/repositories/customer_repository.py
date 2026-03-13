from __future__ import annotations

from typing import Any

from distribuidora.database import Database


class CustomerRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    def list_all(self) -> list[dict[str, Any]]:
        rows = self.database.fetch_all(
            """
            SELECT id, name, address, phone, created_at
            FROM customers
            ORDER BY COALESCE(name, ''), id
            """
        )
        return [dict(row) for row in rows]

    def create(self, name: str | None, address: str | None, phone: str | None, created_at: str) -> int:
        return self.database.execute(
            """
            INSERT INTO customers (name, address, phone, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (name, address, phone, created_at),
        )

    def get_by_id(self, customer_id: int) -> dict[str, Any] | None:
        row = self.database.fetch_one(
            """
            SELECT id, name, address, phone, created_at
            FROM customers
            WHERE id = ?
            """,
            (customer_id,),
        )
        return dict(row) if row else None
