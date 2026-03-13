from __future__ import annotations

from datetime import datetime
from tkinter import messagebox, ttk

import customtkinter as ctk

from distribuidora.services.order_service import OrderService
from distribuidora.ui.input_masks import attach_date_mask, attach_time_mask
from distribuidora.ui.theme import COLORS
from distribuidora.ui.widgets import make_section_title, make_treeview
from distribuidora.utils.dates import BR_DATE_FMT, format_br_datetime, parse_iso_datetime
from .base_view import BaseView


class OrderFormDialog(ctk.CTkToplevel):
    def __init__(self, parent, order_service: OrderService, on_success, existing_order: dict | None = None) -> None:
        super().__init__(parent)
        self.order_service = order_service
        self.on_success = on_success
        self.existing_order = existing_order

        self.title("Editar Encomenda" if existing_order else "Nova Encomenda")
        self.geometry("500x320")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        wrapper = ctk.CTkFrame(self, fg_color=COLORS["main_bg"])
        wrapper.pack(fill="both", expand=True, padx=12, pady=12)

        self.supplier_entry = ctk.CTkEntry(wrapper, placeholder_text="Nome do fornecedor")
        self.supplier_entry.pack(fill="x", pady=(6, 4))

        self.description_entry = ctk.CTkEntry(wrapper, placeholder_text="Descricao")
        self.description_entry.pack(fill="x", pady=4)

        row = ctk.CTkFrame(wrapper, fg_color="transparent")
        row.pack(fill="x", pady=6)
        row.grid_columnconfigure((0, 1), weight=1)

        self.date_entry = ctk.CTkEntry(row, placeholder_text="Data (dd/mm/aaaa)")
        self.date_entry.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.time_entry = ctk.CTkEntry(row, placeholder_text="Hora (HH:MM)")
        self.time_entry.grid(row=0, column=1, sticky="ew", padx=(6, 0))

        attach_date_mask(self.date_entry)
        attach_time_mask(self.time_entry)

        buttons = ctk.CTkFrame(wrapper, fg_color="transparent")
        buttons.pack(fill="x", pady=(14, 0))
        buttons.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(
            buttons,
            text="Cancelar",
            fg_color="#9AA79E",
            hover_color="#879288",
            command=self.destroy,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))

        ctk.CTkButton(
            buttons,
            text="Salvar Alteracoes" if existing_order else "Salvar",
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_dark"],
            command=self._save,
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0))

        self._prefill_if_editing()

    def _prefill_if_editing(self) -> None:
        if not self.existing_order:
            return

        order = self.existing_order
        if order.get("supplier_name"):
            self.supplier_entry.insert(0, order.get("supplier_name") or "")
        if order.get("description"):
            self.description_entry.insert(0, order.get("description") or "")

        dt = parse_iso_datetime(order.get("scheduled_datetime"))
        if dt:
            self.date_entry.insert(0, dt.strftime(BR_DATE_FMT))
            self.time_entry.insert(0, dt.strftime("%H:%M"))

    def _save(self) -> None:
        try:
            if self.existing_order:
                self.order_service.update_order(
                    order_id=int(self.existing_order["id"]),
                    supplier_name=self.supplier_entry.get(),
                    description=self.description_entry.get(),
                    date_text=self.date_entry.get(),
                    time_text=self.time_entry.get(),
                )
            else:
                self.order_service.create_order(
                    supplier_name=self.supplier_entry.get(),
                    description=self.description_entry.get(),
                    date_text=self.date_entry.get(),
                    time_text=self.time_entry.get(),
                )
        except Exception as exc:
            messagebox.showerror("Erro", str(exc), parent=self)
            return

        self.on_success()
        self.destroy()


class OrdersView(BaseView):
    def __init__(self, parent, order_service: OrderService, global_refresh_callback) -> None:
        super().__init__(parent, fg_color=COLORS["main_bg"])
        self.order_service = order_service
        self.global_refresh_callback = global_refresh_callback
        self.order_cache: dict[int, dict] = {}

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 10))
        header.grid_columnconfigure(0, weight=1)

        make_section_title(header, "Receber Encomendas").grid(row=0, column=0, sticky="w")

        actions = ctk.CTkFrame(header, fg_color="transparent")
        actions.grid(row=0, column=1, sticky="e")

        ctk.CTkButton(
            actions,
            text="Nova Encomenda",
            command=self.open_new_dialog,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_dark"],
            width=130,
        ).grid(row=0, column=0, padx=4)

        ctk.CTkButton(
            actions,
            text="Editar",
            command=self.edit_selected,
            fg_color="#3A6B4F",
            hover_color="#2D553F",
            width=90,
        ).grid(row=0, column=1, padx=4)

        ctk.CTkButton(
            actions,
            text="Remover",
            command=self.remove_selected,
            fg_color="#3A6B4F",
            hover_color="#2D553F",
            width=95,
        ).grid(row=0, column=2, padx=4)

        ctk.CTkButton(
            actions,
            text="Marcar Recebida",
            command=self.mark_selected_received,
            fg_color="#3A6B4F",
            hover_color="#2D553F",
            width=130,
        ).grid(row=0, column=3, padx=4)

        ctk.CTkButton(
            actions,
            text="Atualizar",
            command=self.refresh_data,
            fg_color="#9AA79E",
            hover_color="#879288",
            width=100,
        ).grid(row=0, column=4, padx=4)

        table = ctk.CTkFrame(self, fg_color=COLORS["card"], corner_radius=12)
        table.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 20))
        table.grid_columnconfigure(0, weight=1)
        table.grid_rowconfigure(0, weight=1)

        self.tree = make_treeview(
            table,
            columns=["id", "fornecedor", "descricao", "data", "status"],
            headings=["ID", "Fornecedor", "Descricao", "Data/Hora", "Status"],
            widths=[50, 220, 300, 170, 110],
        )
        self.tree.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)

        scroll = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scroll.set)
        scroll.grid(row=0, column=1, sticky="ns", pady=10)

    def on_show(self) -> None:
        self.refresh_data()

    def refresh_data(self) -> None:
        for row in self.tree.get_children():
            self.tree.delete(row)
        self.order_cache.clear()

        now = datetime.now()
        for item in self.order_service.list_orders():
            order_id = int(item["id"])
            self.order_cache[order_id] = item

            due_dt = parse_iso_datetime(item.get("scheduled_datetime"))
            is_overdue = item.get("status") == "pending" and due_dt and due_dt < now
            status = "RECEBIDA" if item.get("status") == "received" else "PENDENTE"

            tag = "overdue" if is_overdue else "received" if item.get("status") == "received" else ""
            self.tree.insert(
                "",
                "end",
                values=(
                    order_id,
                    item.get("supplier_name") or "Sem fornecedor",
                    item.get("description") or "-",
                    format_br_datetime(item.get("scheduled_datetime")),
                    status,
                ),
                tags=(tag,) if tag else (),
            )

    def open_new_dialog(self) -> None:
        OrderFormDialog(self, self.order_service, self._on_data_changed)

    def _get_selected_id(self) -> int | None:
        selected = self.tree.selection()
        if not selected:
            return None
        values = self.tree.item(selected[0], "values")
        return int(values[0]) if values else None

    def edit_selected(self) -> None:
        order_id = self._get_selected_id()
        if order_id is None:
            messagebox.showwarning("Selecao", "Selecione uma encomenda para editar.")
            return
        order = self.order_cache.get(order_id)
        if not order:
            messagebox.showwarning("Erro", "Encomenda nao encontrada.")
            return

        OrderFormDialog(self, self.order_service, self._on_data_changed, existing_order=order)

    def remove_selected(self) -> None:
        order_id = self._get_selected_id()
        if order_id is None:
            messagebox.showwarning("Selecao", "Selecione uma encomenda para remover.")
            return

        if not messagebox.askyesno("Confirmacao", "Deseja remover a encomenda selecionada?"):
            return

        try:
            self.order_service.delete_order(order_id)
        except Exception as exc:
            messagebox.showerror("Erro", str(exc))
            return

        self._on_data_changed()

    def mark_selected_received(self) -> None:
        order_id = self._get_selected_id()
        if order_id is None:
            messagebox.showwarning("Selecao", "Selecione uma encomenda.")
            return

        try:
            self.order_service.mark_received(order_id)
        except Exception as exc:
            messagebox.showerror("Erro", str(exc))
            return

        self._on_data_changed()

    def _on_data_changed(self) -> None:
        self.refresh_data()
        self.global_refresh_callback()
