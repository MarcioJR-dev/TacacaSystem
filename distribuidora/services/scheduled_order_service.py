from __future__ import annotations

from distribuidora.repositories.customer_repository import CustomerRepository
from distribuidora.repositories.scheduled_order_repository import ScheduledOrderRepository
from distribuidora.services.event_service import EventService
from distribuidora.utils.dates import now_local, parse_br_datetime, to_iso_datetime


class ScheduledOrderService:
    def __init__(
        self,
        customer_repository: CustomerRepository,
        scheduled_order_repository: ScheduledOrderRepository,
        event_service: EventService,
    ) -> None:
        self.customer_repository = customer_repository
        self.scheduled_order_repository = scheduled_order_repository
        self.event_service = event_service

    def list_customers(self) -> list[dict]:
        return self.customer_repository.list_all()

    def list_orders(self) -> list[dict]:
        return self.scheduled_order_repository.list_all(to_iso_datetime(now_local()))

    def get_order(self, scheduled_order_id: int) -> dict | None:
        return self.scheduled_order_repository.get_by_id(scheduled_order_id)

    def mark_completed(self, scheduled_order_id: int) -> None:
        self.scheduled_order_repository.mark_completed(scheduled_order_id, to_iso_datetime(now_local()))

    def create_order(
        self,
        selected_customer_id: int | None,
        new_customer_name: str,
        new_customer_address: str,
        new_customer_phone: str,
        description: str,
        date_text: str,
        time_text: str,
    ) -> int:
        payload = self._prepare_payload(
            selected_customer_id,
            new_customer_name,
            new_customer_address,
            new_customer_phone,
            description,
            date_text,
            time_text,
        )

        order_id = self.scheduled_order_repository.create(
            customer_id=payload["customer_id"],
            customer_name_snapshot=payload["customer_name_snapshot"],
            description=payload["description"],
            scheduled_datetime=to_iso_datetime(payload["scheduled_datetime"]),
            created_at=to_iso_datetime(now_local()),
        )

        self.event_service.create_auto_event(
            title=self._event_title(payload["customer_name_snapshot"], payload["description"]),
            description=payload["description"],
            event_datetime=payload["scheduled_datetime"],
            source="scheduled_order",
            source_id=order_id,
        )
        return order_id

    def update_order(
        self,
        scheduled_order_id: int,
        selected_customer_id: int | None,
        new_customer_name: str,
        new_customer_address: str,
        new_customer_phone: str,
        description: str,
        date_text: str,
        time_text: str,
    ) -> None:
        existing = self.scheduled_order_repository.get_by_id(scheduled_order_id)
        if not existing:
            raise ValueError("Pedido agendado nao encontrado.")

        payload = self._prepare_payload(
            selected_customer_id,
            new_customer_name,
            new_customer_address,
            new_customer_phone,
            description,
            date_text,
            time_text,
        )

        self.scheduled_order_repository.update(
            scheduled_order_id=scheduled_order_id,
            customer_id=payload["customer_id"],
            customer_name_snapshot=payload["customer_name_snapshot"],
            description=payload["description"],
            scheduled_datetime=to_iso_datetime(payload["scheduled_datetime"]),
        )

        self.event_service.replace_auto_event(
            source="scheduled_order",
            source_id=scheduled_order_id,
            title=self._event_title(payload["customer_name_snapshot"], payload["description"]),
            description=payload["description"],
            event_datetime=payload["scheduled_datetime"],
        )

    def delete_order(self, scheduled_order_id: int) -> None:
        self.scheduled_order_repository.delete(scheduled_order_id)
        self.event_service.delete_events_by_source("scheduled_order", scheduled_order_id)

    def _prepare_payload(
        self,
        selected_customer_id: int | None,
        new_customer_name: str,
        new_customer_address: str,
        new_customer_phone: str,
        description: str,
        date_text: str,
        time_text: str,
    ) -> dict:
        new_customer_name = (new_customer_name or "").strip()
        new_customer_address = (new_customer_address or "").strip()
        new_customer_phone = (new_customer_phone or "").strip()
        description = (description or "").strip()

        scheduled_datetime = parse_br_datetime(date_text, time_text)
        has_minimum = any([
            selected_customer_id,
            new_customer_name,
            description,
            scheduled_datetime is not None,
        ])
        if not has_minimum:
            raise ValueError("Preencha ao menos cliente, pedido ou data/hora.")

        customer_id = selected_customer_id
        customer_name_snapshot = None

        if customer_id:
            customer = self.customer_repository.get_by_id(customer_id)
            if customer:
                customer_name_snapshot = customer.get("name")
        elif new_customer_name or new_customer_address or new_customer_phone:
            customer_id = self.customer_repository.create(
                name=new_customer_name or None,
                address=new_customer_address or None,
                phone=new_customer_phone or None,
                created_at=to_iso_datetime(now_local()),
            )
            customer_name_snapshot = new_customer_name or None

        return {
            "customer_id": customer_id,
            "customer_name_snapshot": customer_name_snapshot,
            "description": description or None,
            "scheduled_datetime": scheduled_datetime,
        }

    def _event_title(self, customer_name_snapshot: str | None, description: str | None) -> str:
        if description:
            first_line = description.splitlines()[0].strip()
            if first_line:
                return f"Pedido agendado: {first_line[:40]}"
        return f"Pedido agendado: {customer_name_snapshot or 'Cliente'}"
