from __future__ import annotations

from datetime import date

from distribuidora.repositories.checklist_repository import ChecklistRepository
from distribuidora.utils.dates import (
    day_key,
    next_day,
    next_week_start,
    now_local,
    to_iso_datetime,
    week_key,
)


class ChecklistService:
    def __init__(self, checklist_repository: ChecklistRepository) -> None:
        self.checklist_repository = checklist_repository

    def list_templates(self, period: str) -> list[dict]:
        return self.checklist_repository.list_templates(period)

    def add_template(self, period: str, title: str) -> int:
        title = (title or "").strip()
        if not title:
            raise ValueError("Informe o titulo da tarefa.")

        template_id = self.checklist_repository.add_template(
            period=period,
            title=title,
            created_at=to_iso_datetime(now_local()),
        )

        current_key = self._current_key(period)
        self.checklist_repository.append_template_to_open_cycle(
            period=period,
            cycle_key=current_key,
            template_id=template_id,
            title=title,
        )

        return template_id

    def update_template(self, template_id: int, title: str) -> None:
        title = (title or "").strip()
        if not title:
            raise ValueError("Informe o titulo da tarefa.")
        self.checklist_repository.update_template(template_id, title)

    def delete_template(self, template_id: int) -> None:
        self.checklist_repository.delete_template(template_id)

    def get_current_cycle(self, period: str) -> dict:
        key = self._current_key(period)
        cycle = self.checklist_repository.get_cycle(period, key)
        if not cycle:
            cycle_id = self.checklist_repository.create_cycle(
                period=period,
                cycle_key=key,
                started_at=to_iso_datetime(now_local()),
                created_at=to_iso_datetime(now_local()),
            )
            templates = self.checklist_repository.list_templates(period)
            for template in templates:
                self.checklist_repository.add_cycle_item(cycle_id, template["id"], template["title"])
            cycle = self.checklist_repository.get_cycle_by_id(cycle_id)

        items = self.checklist_repository.list_cycle_items(cycle["id"])
        return {
            "cycle": cycle,
            "items": items,
        }

    def toggle_item(self, item_id: int, completed: bool) -> None:
        self.checklist_repository.toggle_item(
            item_id=item_id,
            completed=completed,
            completed_at=to_iso_datetime(now_local()) if completed else None,
        )

    def remove_cycle_item(self, item_id: int) -> None:
        self.checklist_repository.delete_cycle_item(item_id)

    def add_adhoc_item(self, title: str) -> int:
        title = (title or "").strip()
        if not title:
            raise ValueError("Informe o titulo da tarefa avulsa.")

        state = self.get_current_cycle("adhoc")
        cycle_id = int(state["cycle"]["id"])
        return self.checklist_repository.add_cycle_item(cycle_id, None, title)

    def finalize_current_cycle(self, period: str) -> dict:
        state = self.get_current_cycle(period)
        cycle = state["cycle"]
        items = state["items"]

        pending_items = [item["title"] for item in items if not item["completed"]]
        if period == "daily":
            prefix = "Dia encerrado com pendencias"
        elif period == "weekly":
            prefix = "Semana encerrada com pendencias"
        else:
            prefix = "Avulsos encerrados com pendencias"

        if pending_items:
            pending_summary = f"{prefix}: " + ", ".join(pending_items)
        else:
            pending_summary = "Todas as tarefas foram concluídas."

        self.checklist_repository.finalize_cycle(
            cycle_id=cycle["id"],
            finalized_at=to_iso_datetime(now_local()),
            pending_summary=pending_summary,
        )

        self._create_next_cycle(period)
        return {
            "pending_summary": pending_summary,
            "pending_items": pending_items,
        }

    def list_history(self, period: str, limit: int = 10) -> list[dict]:
        return self.checklist_repository.list_history(period, limit)

    def _create_next_cycle(self, period: str) -> None:
        if period == "daily" or period == "adhoc":
            target_date = next_day(date.today())
            cycle_key = day_key(target_date)
        else:
            target_date = next_week_start(date.today())
            cycle_key = week_key(target_date)

        existing = self.checklist_repository.get_cycle(period, cycle_key)
        if existing:
            return

        cycle_id = self.checklist_repository.create_cycle(
            period=period,
            cycle_key=cycle_key,
            started_at=to_iso_datetime(now_local()),
            created_at=to_iso_datetime(now_local()),
        )
        templates = self.checklist_repository.list_templates(period)
        for template in templates:
            self.checklist_repository.add_cycle_item(cycle_id, template["id"], template["title"])

    def _current_key(self, period: str) -> str:
        if period == "daily" or period == "adhoc":
            return day_key()
        if period == "weekly":
            return week_key()
        raise ValueError("Periodo invalido para checklist.")
