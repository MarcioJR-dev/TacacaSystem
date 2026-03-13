from __future__ import annotations

from distribuidora.repositories.order_repository import SupplierOrderRepository
from distribuidora.services.event_service import EventService
from distribuidora.utils.dates import now_local, parse_br_datetime, to_iso_datetime


class OrderService:
    def __init__(self, order_repository: SupplierOrderRepository, event_service: EventService) -> None:
        self.order_repository = order_repository
        self.event_service = event_service

    def list_orders(self) -> list[dict]:
        return self.order_repository.list_all(to_iso_datetime(now_local()))

    def get_order(self, order_id: int) -> dict | None:
        return self.order_repository.get_by_id(order_id)

    def create_order(
        self,
        supplier_name: str,
        description: str,
        date_text: str,
        time_text: str,
    ) -> int:
        payload = self._prepare_payload(supplier_name, description, date_text, time_text)

        order_id = self.order_repository.create(
            supplier_name=payload["supplier_name"],
            description=payload["description"],
            scheduled_datetime=to_iso_datetime(payload["scheduled_datetime"]),
            created_at=to_iso_datetime(now_local()),
        )

        self.event_service.create_auto_event(
            title=self._event_title(payload["supplier_name"]),
            description=payload["description"],
            event_datetime=payload["scheduled_datetime"],
            source="order",
            source_id=order_id,
        )

        return order_id

    def update_order(
        self,
        order_id: int,
        supplier_name: str,
        description: str,
        date_text: str,
        time_text: str,
    ) -> None:
        existing = self.order_repository.get_by_id(order_id)
        if not existing:
            raise ValueError("Encomenda nao encontrada.")

        payload = self._prepare_payload(supplier_name, description, date_text, time_text)

        self.order_repository.update(
            order_id=order_id,
            supplier_name=payload["supplier_name"],
            description=payload["description"],
            scheduled_datetime=to_iso_datetime(payload["scheduled_datetime"]),
        )

        self.event_service.replace_auto_event(
            source="order",
            source_id=order_id,
            title=self._event_title(payload["supplier_name"]),
            description=payload["description"],
            event_datetime=payload["scheduled_datetime"],
        )

    def delete_order(self, order_id: int) -> None:
        self.order_repository.delete(order_id)
        self.event_service.delete_events_by_source("order", order_id)

    def mark_received(self, order_id: int) -> None:
        self.order_repository.mark_received(order_id, to_iso_datetime(now_local()))

    def _prepare_payload(self, supplier_name: str, description: str, date_text: str, time_text: str) -> dict:
        supplier_name = (supplier_name or "").strip()
        description = (description or "").strip()
        scheduled_datetime = parse_br_datetime(date_text, time_text)

        has_minimum = any([supplier_name, description, scheduled_datetime is not None])
        if not has_minimum:
            raise ValueError("Preencha ao menos fornecedor, descricao ou data/hora.")

        return {
            "supplier_name": supplier_name or None,
            "description": description or None,
            "scheduled_datetime": scheduled_datetime,
        }

    def _event_title(self, supplier_name: str | None) -> str:
        return f"Receber encomenda: {supplier_name or 'Fornecedor'}"
