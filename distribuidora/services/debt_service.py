from __future__ import annotations

from distribuidora.repositories.customer_repository import CustomerRepository
from distribuidora.repositories.debt_repository import DebtRepository
from distribuidora.services.event_service import EventService
from distribuidora.utils.dates import now_local, parse_br_datetime, to_iso_datetime
from distribuidora.utils.formatters import parse_money


class DebtService:
    def __init__(
        self,
        customer_repository: CustomerRepository,
        debt_repository: DebtRepository,
        event_service: EventService,
    ) -> None:
        self.customer_repository = customer_repository
        self.debt_repository = debt_repository
        self.event_service = event_service

    def list_customers(self) -> list[dict]:
        return self.customer_repository.list_all()

    def list_debts(self) -> list[dict]:
        return self.debt_repository.list_all(to_iso_datetime(now_local()))

    def get_debt(self, debt_id: int) -> dict | None:
        return self.debt_repository.get_by_id(debt_id)

    def mark_paid(self, debt_id: int) -> None:
        self.debt_repository.mark_paid(debt_id, to_iso_datetime(now_local()))

    def create_debt(
        self,
        selected_customer_id: int | None,
        new_customer_name: str,
        new_customer_address: str,
        new_customer_phone: str,
        description: str,
        amount_text: str,
        due_date_text: str,
        due_time_text: str,
    ) -> int:
        payload = self._prepare_payload(
            selected_customer_id=selected_customer_id,
            new_customer_name=new_customer_name,
            new_customer_address=new_customer_address,
            new_customer_phone=new_customer_phone,
            description=description,
            amount_text=amount_text,
            due_date_text=due_date_text,
            due_time_text=due_time_text,
        )

        debt_id = self.debt_repository.create(
            customer_id=payload["customer_id"],
            customer_name_snapshot=payload["customer_name_snapshot"],
            description=payload["description"],
            amount=payload["amount"],
            due_datetime=to_iso_datetime(payload["due_datetime"]),
            created_at=to_iso_datetime(now_local()),
        )

        self.event_service.create_auto_event(
            title=self._event_title(payload["customer_name_snapshot"], payload["description"]),
            description=payload["description"],
            event_datetime=payload["due_datetime"],
            source="debt",
            source_id=debt_id,
        )

        return debt_id

    def update_debt(
        self,
        debt_id: int,
        selected_customer_id: int | None,
        new_customer_name: str,
        new_customer_address: str,
        new_customer_phone: str,
        description: str,
        amount_text: str,
        due_date_text: str,
        due_time_text: str,
    ) -> None:
        existing = self.debt_repository.get_by_id(debt_id)
        if not existing:
            raise ValueError("Divida nao encontrada.")

        payload = self._prepare_payload(
            selected_customer_id=selected_customer_id,
            new_customer_name=new_customer_name,
            new_customer_address=new_customer_address,
            new_customer_phone=new_customer_phone,
            description=description,
            amount_text=amount_text,
            due_date_text=due_date_text,
            due_time_text=due_time_text,
        )

        self.debt_repository.update(
            debt_id=debt_id,
            customer_id=payload["customer_id"],
            customer_name_snapshot=payload["customer_name_snapshot"],
            description=payload["description"],
            amount=payload["amount"],
            due_datetime=to_iso_datetime(payload["due_datetime"]),
        )

        self.event_service.replace_auto_event(
            source="debt",
            source_id=debt_id,
            title=self._event_title(payload["customer_name_snapshot"], payload["description"]),
            description=payload["description"],
            event_datetime=payload["due_datetime"],
        )

    def delete_debt(self, debt_id: int) -> None:
        self.debt_repository.delete(debt_id)
        self.event_service.delete_events_by_source("debt", debt_id)

    def _prepare_payload(
        self,
        selected_customer_id: int | None,
        new_customer_name: str,
        new_customer_address: str,
        new_customer_phone: str,
        description: str,
        amount_text: str,
        due_date_text: str,
        due_time_text: str,
    ) -> dict:
        new_customer_name = (new_customer_name or "").strip()
        new_customer_address = (new_customer_address or "").strip()
        new_customer_phone = (new_customer_phone or "").strip()
        description = (description or "").strip()

        amount = parse_money(amount_text)
        due_datetime = parse_br_datetime(due_date_text, due_time_text)

        has_minimum = any(
            [
                selected_customer_id,
                new_customer_name,
                description,
                amount is not None,
                due_datetime is not None,
            ]
        )
        if not has_minimum:
            raise ValueError("Preencha ao menos um campo de identificacao (cliente, pedido, valor ou data).")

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
            "amount": amount,
            "due_datetime": due_datetime,
        }

    def _event_title(self, customer_name_snapshot: str | None, description: str | None) -> str:
        if description:
            return f"Cobranca: {description[:40]}"
        return f"Cobranca: {customer_name_snapshot or 'Cliente'}"
