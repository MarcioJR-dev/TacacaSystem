from __future__ import annotations

from datetime import datetime
from tkinter import ttk

import customtkinter as ctk

from distribuidora.services.dashboard_service import DashboardService
from distribuidora.ui.logo import create_logo_label
from distribuidora.ui.theme import COLORS
from distribuidora.ui.widgets import make_section_title, make_treeview
from distribuidora.utils.dates import format_br_datetime, parse_iso_datetime
from distribuidora.utils.formatters import format_money
from .base_view import BaseView


class DashboardView(BaseView):
    def __init__(self, parent, dashboard_service: DashboardService, refresh_callback) -> None:
        super().__init__(parent, fg_color=COLORS["main_bg"])
        self.dashboard_service = dashboard_service
        self.refresh_callback = refresh_callback

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 10))
        header.grid_columnconfigure(0, weight=1)

        title = make_section_title(header, "Painel Principal")
        title.grid(row=0, column=0, sticky="w")

        refresh_button = ctk.CTkButton(
            header,
            text="Atualizar",
            command=self.refresh_data,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_dark"],
            width=120,
        )
        refresh_button.grid(row=0, column=1, sticky="e", padx=(0, 8))
        create_logo_label(header, width_limit=72).grid(row=0, column=2, sticky="e")

        cards = ctk.CTkFrame(self, fg_color="transparent")
        cards.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 10))
        cards.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.count_labels: dict[str, ctk.CTkLabel] = {}
        card_specs = [
            ("scheduled_orders", "Pedidos agendados"),
            ("orders", "Encomendas"),
            ("bills", "Boletos a vencer"),
            ("events", "Eventos gerais"),
        ]
        for index, (key, label_text) in enumerate(card_specs):
            card = ctk.CTkFrame(cards, fg_color=COLORS["card"], corner_radius=12)
            card.grid(row=0, column=index, padx=6, sticky="nsew")
            card.grid_columnconfigure(0, weight=1)

            title_label = ctk.CTkLabel(
                card,
                text=label_text,
                text_color=COLORS["muted"],
                font=("Segoe UI", 12),
            )
            title_label.grid(row=0, column=0, padx=12, pady=(12, 4), sticky="w")

            value_label = ctk.CTkLabel(
                card,
                text="0",
                text_color=COLORS["text"],
                font=("Segoe UI", 26, "bold"),
            )
            value_label.grid(row=1, column=0, padx=12, pady=(0, 12), sticky="w")
            self.count_labels[key] = value_label

        content = ctk.CTkFrame(self, fg_color="transparent")
        content.grid(row=2, column=0, sticky="nsew", padx=20, pady=(0, 20))
        content.grid_columnconfigure((0, 1), weight=1)
        content.grid_rowconfigure((0, 1), weight=1)

        self.scheduled_order_tree = self._build_box(content, 0, 0, "Pedidos Agendados", ["cliente", "pedido", "data"], ["Cliente", "Pedido", "Data/Hora"], [190, 250, 140])
        self.order_tree = self._build_box(content, 0, 1, "Receber Encomendas", ["fornecedor", "descricao", "data"], ["Fornecedor", "Descricao", "Data/Hora"], [180, 220, 140])
        self.bill_tree = self._build_box(content, 1, 0, "Boletos a Vencer", ["nome", "valor", "vencimento"], ["Boleto", "Valor", "Vencimento"], [220, 120, 140])
        self.event_tree = self._build_box(content, 1, 1, "Eventos", ["origem", "titulo", "data"], ["Origem", "Titulo", "Data/Hora"], [100, 230, 140])

    def _build_box(self, parent, row: int, column: int, title_text: str, columns: list[str], headings: list[str], widths: list[int]) -> ttk.Treeview:
        box = ctk.CTkFrame(parent, fg_color=COLORS["card"], corner_radius=12)
        box.grid(row=row, column=column, sticky="nsew", padx=6, pady=6)
        box.grid_columnconfigure(0, weight=1)
        box.grid_rowconfigure(1, weight=1)

        title = ctk.CTkLabel(
            box,
            text=title_text,
            font=("Segoe UI", 14, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        )
        title.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 6))

        tree = make_treeview(box, columns=columns, headings=headings, widths=widths)
        tree.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))

        scroll = ttk.Scrollbar(box, orient="vertical", command=tree.yview)
        tree.configure(yscroll=scroll.set)
        scroll.grid(row=1, column=1, sticky="ns", pady=(0, 10))
        return tree

    def on_show(self) -> None:
        self.refresh_data()

    def refresh_data(self) -> None:
        data = self.dashboard_service.get_dashboard_data(window_days=7)
        counts = data["counts"]
        for key, value in counts.items():
            if key in self.count_labels:
                self.count_labels[key].configure(text=str(value))

        now = datetime.now()

        self._fill_scheduled_orders(data["scheduled_orders"], now)
        self._fill_orders(data["orders"], now)
        self._fill_bills(data["bills"], now)
        self._fill_events(data["events"], now)

    def _clear_tree(self, tree: ttk.Treeview) -> None:
        for row in tree.get_children():
            tree.delete(row)

    def _fill_scheduled_orders(self, rows: list[dict], now: datetime) -> None:
        self._clear_tree(self.scheduled_order_tree)
        for row in rows[:20]:
            scheduled_dt = parse_iso_datetime(row.get("scheduled_datetime"))
            tags = ("overdue",) if scheduled_dt and scheduled_dt < now else ()
            description = (row.get("description") or "-").replace("\n", " | ")
            self.scheduled_order_tree.insert(
                "",
                "end",
                values=(
                    row.get("customer_label") or "Sem cliente",
                    description[:80],
                    format_br_datetime(row.get("scheduled_datetime")),
                ),
                tags=tags,
            )

    def _fill_orders(self, rows: list[dict], now: datetime) -> None:
        self._clear_tree(self.order_tree)
        for row in rows[:20]:
            due_dt = parse_iso_datetime(row.get("scheduled_datetime"))
            tags = ("overdue",) if due_dt and due_dt < now else ()
            self.order_tree.insert(
                "",
                "end",
                values=(
                    row.get("supplier_name") or "Sem fornecedor",
                    row.get("description") or "-",
                    format_br_datetime(row.get("scheduled_datetime")),
                ),
                tags=tags,
            )

    def _fill_bills(self, rows: list[dict], now: datetime) -> None:
        self._clear_tree(self.bill_tree)
        for row in rows[:20]:
            due_dt = parse_iso_datetime(row.get("due_datetime"))
            tags = ("overdue",) if due_dt and due_dt < now else ()
            self.bill_tree.insert(
                "",
                "end",
                values=(
                    row.get("title") or "Sem nome",
                    format_money(row.get("amount")),
                    format_br_datetime(row.get("due_datetime")),
                ),
                tags=tags,
            )

    def _fill_events(self, rows: list[dict], now: datetime) -> None:
        self._clear_tree(self.event_tree)
        for row in rows[:20]:
            event_dt = parse_iso_datetime(row.get("event_datetime"))
            tags = ("overdue",) if event_dt and event_dt < now else ()
            source = {
                "manual": "Manual",
                "debt": "Divida",
                "order": "Encomenda",
                "bill": "Boleto",
                "scheduled_order": "Pedido",
            }.get(row.get("source"), row.get("source") or "-")
            self.event_tree.insert(
                "",
                "end",
                values=(
                    source,
                    row.get("title") or "-",
                    format_br_datetime(row.get("event_datetime")),
                ),
                tags=tags,
            )
