from __future__ import annotations

from pathlib import Path
from re import sub

from distribuidora.config import APP_PATHS
from distribuidora.repositories.shopping_repository import ShoppingRepository
from distribuidora.utils.dates import now_local, to_iso_datetime


class ShoppingService:
    def __init__(self, shopping_repository: ShoppingRepository) -> None:
        self.shopping_repository = shopping_repository

    def list_templates(self) -> list[dict]:
        return self.shopping_repository.list_templates()

    def create_template(self, name: str) -> int:
        name = (name or "").strip()
        if not name:
            raise ValueError("Informe o nome do molde.")

        return self.shopping_repository.create_template(
            name=name,
            created_at=to_iso_datetime(now_local()),
        )

    def update_template(self, template_id: int, name: str) -> None:
        name = (name or "").strip()
        if not name:
            raise ValueError("Informe o nome do molde.")
        self.shopping_repository.update_template_name(template_id, name)

    def delete_template(self, template_id: int) -> None:
        self.shopping_repository.delete_template(template_id)

    def list_template_items(self, template_id: int) -> list[dict]:
        return self.shopping_repository.list_template_items(template_id)

    def add_template_item(self, template_id: int, name: str) -> int:
        name = (name or "").strip()
        if not name:
            raise ValueError("Informe o nome do item.")

        current_items = self.shopping_repository.list_template_items(template_id)
        next_position = len(current_items) + 1

        return self.shopping_repository.add_template_item(
            template_id=template_id,
            name=name,
            position=next_position,
            created_at=to_iso_datetime(now_local()),
        )

    def update_template_item(self, item_id: int, name: str) -> None:
        name = (name or "").strip()
        if not name:
            raise ValueError("Informe o nome do item.")
        self.shopping_repository.update_template_item_name(item_id, name)

    def delete_template_item(self, item_id: int) -> None:
        self.shopping_repository.delete_template_item(item_id)

    def create_run_from_template(self, template_id: int) -> int:
        template = self.shopping_repository.get_template(template_id)
        if not template:
            raise ValueError("Molde nao encontrado.")

        template_items = self.shopping_repository.list_template_items(template_id)
        if not template_items:
            raise ValueError("O molde nao possui itens para gerar checklist.")

        run_id = self.shopping_repository.create_run(
            template_id=template_id,
            created_at=to_iso_datetime(now_local()),
        )
        for item in template_items:
            self.shopping_repository.add_run_item(run_id, item["name"])

        return run_id

    def get_open_run(self, template_id: int) -> dict | None:
        run = self.shopping_repository.get_open_run(template_id)
        if not run:
            return None

        items = self.shopping_repository.list_run_items(run["id"])
        run["items"] = items
        return run

    def toggle_run_item(self, item_id: int, checked: bool) -> None:
        self.shopping_repository.toggle_run_item(item_id, checked)

    def finalize_run(self, run_id: int) -> str:
        run = self.shopping_repository.get_run(run_id)
        if not run:
            raise ValueError("Checklist de compras nao encontrado.")

        template = self.shopping_repository.get_template(run["template_id"])
        template_name = template["name"] if template else "lista"
        checked_items = [item for item in self.shopping_repository.list_run_items(run_id) if item["checked"]]

        if not checked_items:
            raise ValueError("Nenhum item marcado para gerar TXT.")

        safe_template_name = sub(r"[^A-Za-z0-9_-]", "_", template_name.strip()) or "lista"
        timestamp = now_local().strftime("%Y%m%d_%H%M")
        filename = f"compras_{safe_template_name}_{timestamp}.txt"
        export_path = APP_PATHS.exports_dir / filename

        lines = [f"Lista de compras - {template_name}", ""]
        for item in checked_items:
            lines.append(f"[ ] {item['name']}")

        export_path.write_text("\n".join(lines), encoding="utf-8")

        self.shopping_repository.finalize_run(
            run_id=run_id,
            finalized_at=to_iso_datetime(now_local()),
            export_path=str(export_path),
        )
        return str(export_path)
