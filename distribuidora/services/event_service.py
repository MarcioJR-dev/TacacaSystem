from __future__ import annotations

from datetime import datetime, timedelta

from distribuidora.repositories.event_repository import EventRepository
from distribuidora.utils.dates import now_local, to_iso_datetime


class EventService:
    def __init__(self, event_repository: EventRepository) -> None:
        self.event_repository = event_repository

    def create_auto_event(
        self,
        title: str,
        description: str | None,
        event_datetime: datetime | None,
        source: str,
        source_id: int,
    ) -> None:
        if event_datetime is None:
            return

        now_iso = to_iso_datetime(now_local())
        self.event_repository.create(
            title=title,
            description=description,
            event_datetime=to_iso_datetime(event_datetime),
            source=source,
            source_id=source_id,
            created_at=now_iso,
        )

    def replace_auto_event(
        self,
        source: str,
        source_id: int,
        title: str,
        description: str | None,
        event_datetime: datetime | None,
    ) -> None:
        self.event_repository.delete_by_source(source, source_id)
        self.create_auto_event(
            title=title,
            description=description,
            event_datetime=event_datetime,
            source=source,
            source_id=source_id,
        )

    def delete_events_by_source(self, source: str, source_id: int) -> None:
        self.event_repository.delete_by_source(source, source_id)

    def create_manual_event(self, title: str, description: str | None, event_datetime: datetime | None) -> int:
        if not title.strip() and event_datetime is None:
            raise ValueError("Informe pelo menos titulo ou data/hora para o evento manual.")

        now_iso = to_iso_datetime(now_local())
        return self.event_repository.create(
            title=title.strip() or "Evento manual",
            description=(description or "").strip() or None,
            event_datetime=to_iso_datetime(event_datetime),
            source="manual",
            source_id=None,
            created_at=now_iso,
        )

    def update_manual_event(self, event_id: int, title: str, description: str | None, event_datetime: datetime | None) -> None:
        if not title.strip() and event_datetime is None:
            raise ValueError("Informe pelo menos titulo ou data/hora para o evento manual.")

        self.event_repository.update_manual_event(
            event_id,
            title.strip() or "Evento manual",
            (description or "").strip() or None,
            to_iso_datetime(event_datetime),
        )

    def delete_manual_event(self, event_id: int) -> None:
        self.event_repository.delete_manual_event(event_id)

    def delete_all_events(self) -> None:
        self.event_repository.delete_all()

    def list_day_events(self, target: datetime) -> list[dict]:
        start = target.replace(hour=0, minute=0, second=0, microsecond=0)
        end = target.replace(hour=23, minute=59, second=59, microsecond=0)
        return self.event_repository.list_for_day(
            to_iso_datetime(start),
            to_iso_datetime(end),
        )

    def list_upcoming(self, days: int = 7) -> list[dict]:
        now = now_local()
        end = now + timedelta(days=days)
        return self.event_repository.list_between(to_iso_datetime(now), to_iso_datetime(end))

    def list_recent(self, limit: int = 20) -> list[dict]:
        return self.event_repository.list_recent(limit=limit)
