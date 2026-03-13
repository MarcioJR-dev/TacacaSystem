from __future__ import annotations

import shutil
from pathlib import Path
from uuid import uuid4

from distribuidora.config import APP_PATHS
from distribuidora.repositories.bill_repository import BillRepository
from distribuidora.services.event_service import EventService
from distribuidora.utils.dates import now_local, parse_br_datetime, to_iso_datetime
from distribuidora.utils.formatters import parse_money


class BillService:
    def __init__(self, bill_repository: BillRepository, event_service: EventService) -> None:
        self.bill_repository = bill_repository
        self.event_service = event_service

    def list_bills(self) -> list[dict]:
        return self.bill_repository.list_all(to_iso_datetime(now_local()))

    def get_bill(self, bill_id: int) -> dict | None:
        return self.bill_repository.get_by_id(bill_id)

    def mark_paid(self, bill_id: int) -> None:
        self.bill_repository.mark_paid(bill_id, to_iso_datetime(now_local()))

    def create_bill(
        self,
        title: str,
        amount_text: str,
        date_text: str,
        time_text: str,
        pdf_source_path: str | None,
    ) -> int:
        payload = self._prepare_payload(title, amount_text, date_text, time_text, pdf_source_path)

        bill_id = self.bill_repository.create(
            title=payload["title"],
            amount=payload["amount"],
            due_datetime=to_iso_datetime(payload["due_datetime"]),
            pdf_filename=payload["pdf_filename"],
            pdf_original_name=payload["pdf_original_name"],
            created_at=to_iso_datetime(now_local()),
        )

        self.event_service.create_auto_event(
            title=self._event_title(payload["title"]),
            description=payload["pdf_original_name"],
            event_datetime=payload["due_datetime"],
            source="bill",
            source_id=bill_id,
        )

        return bill_id

    def update_bill(
        self,
        bill_id: int,
        title: str,
        amount_text: str,
        date_text: str,
        time_text: str,
        pdf_source_path: str | None,
    ) -> None:
        existing = self.bill_repository.get_by_id(bill_id)
        if not existing:
            raise ValueError("Boleto nao encontrado.")

        payload = self._prepare_payload(title, amount_text, date_text, time_text, pdf_source_path)

        pdf_filename = existing.get("pdf_filename")
        pdf_original_name = existing.get("pdf_original_name")

        if payload["pdf_filename"]:
            if pdf_filename:
                old_path = APP_PATHS.attachments_dir / pdf_filename
                if old_path.exists():
                    old_path.unlink(missing_ok=True)
            pdf_filename = payload["pdf_filename"]
            pdf_original_name = payload["pdf_original_name"]

        self.bill_repository.update(
            bill_id=bill_id,
            title=payload["title"],
            amount=payload["amount"],
            due_datetime=to_iso_datetime(payload["due_datetime"]),
            pdf_filename=pdf_filename,
            pdf_original_name=pdf_original_name,
        )

        self.event_service.replace_auto_event(
            source="bill",
            source_id=bill_id,
            title=self._event_title(payload["title"]),
            description=pdf_original_name,
            event_datetime=payload["due_datetime"],
        )

    def delete_bill(self, bill_id: int) -> None:
        existing = self.bill_repository.get_by_id(bill_id)
        if not existing:
            return

        pdf_filename = existing.get("pdf_filename")
        if pdf_filename:
            path = APP_PATHS.attachments_dir / pdf_filename
            if path.exists():
                path.unlink(missing_ok=True)

        self.bill_repository.delete(bill_id)
        self.event_service.delete_events_by_source("bill", bill_id)

    def get_pdf_path(self, bill_id: int) -> str | None:
        bill = self.bill_repository.get_by_id(bill_id)
        if not bill:
            return None

        filename = bill.get("pdf_filename")
        if not filename:
            return None

        path = APP_PATHS.attachments_dir / filename
        return str(path) if path.exists() else None

    def _prepare_payload(
        self,
        title: str,
        amount_text: str,
        date_text: str,
        time_text: str,
        pdf_source_path: str | None,
    ) -> dict:
        title = (title or "").strip()
        amount = parse_money(amount_text)
        due_datetime = parse_br_datetime(date_text, time_text)

        has_minimum = any([title, amount is not None, due_datetime is not None, (pdf_source_path or "").strip()])
        if not has_minimum:
            raise ValueError("Preencha ao menos identificacao, valor, data/hora ou anexo.")

        pdf_filename = None
        pdf_original_name = None
        if pdf_source_path:
            pdf_filename, pdf_original_name = self._copy_pdf(pdf_source_path)

        return {
            "title": title or None,
            "amount": amount,
            "due_datetime": due_datetime,
            "pdf_filename": pdf_filename,
            "pdf_original_name": pdf_original_name,
        }

    def _copy_pdf(self, pdf_source_path: str) -> tuple[str, str]:
        src_path = Path(pdf_source_path)
        if not src_path.exists():
            raise ValueError("Arquivo PDF selecionado nao existe.")

        extension = src_path.suffix.lower() if src_path.suffix else ".pdf"
        stored_filename = f"{uuid4().hex}{extension}"
        shutil.copy2(src_path, APP_PATHS.attachments_dir / stored_filename)
        return stored_filename, src_path.name

    def _event_title(self, title: str | None) -> str:
        return f"Boleto: {title or 'Sem nome'}"
