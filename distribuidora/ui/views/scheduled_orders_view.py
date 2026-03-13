from __future__ import annotations

from datetime import datetime
from tkinter import messagebox, ttk

import customtkinter as ctk

from distribuidora.services.scheduled_order_service import ScheduledOrderService
from distribuidora.ui.input_masks import attach_date_mask, attach_time_mask
from distribuidora.ui.logo import create_logo_label
from distribuidora.ui.theme import COLORS
from distribuidora.ui.widgets import make_section_title, make_treeview
from distribuidora.utils.dates import BR_DATE_FMT, format_br_datetime, parse_iso_datetime
from .base_view import BaseView


class ScheduledOrderFormDialog(ctk.CTkToplevel):
    def __init__(self, parent, scheduled_order_service: ScheduledOrderService, on_success, existing_order: dict | None = None) -> None:
        super().__init__(parent)
        self.scheduled_order_service = scheduled_order_service
        self.on_success = on_success
        self.existing_order = existing_order

        self.title("Editar Pedido Agendado" if existing_order else "Novo Pedido Agendado")
        self.geometry("620x620")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.customers = self.scheduled_order_service.list_customers()
        self.customer_map = {self._customer_label(item): item["id"] for item in self.customers}

        wrapper = ctk.CTkFrame(self, fg_color=COLORS["main_bg"])
        wrapper.pack(fill="both", expand=True, padx=12, pady=12)

        ctk.CTkLabel(wrapper, text="Selecionar Cliente Existente", anchor="w", font=("Segoe UI", 12, "bold")).pack(fill="x", pady=(4, 0))
        self.customer_combo = ctk.CTkComboBox(
            wrapper,
            values=["(Nenhum)"] + list(self.customer_map.keys()),
            width=560,
        )
        self.customer_combo.pack(fill="x", pady=(4, 10))
        self.customer_combo.set("(Nenhum)")

        ctk.CTkLabel(wrapper, text="Ou cadastrar cliente na hora", anchor="w", font=("Segoe UI", 12, "bold")).pack(fill="x")
        self.name_entry = ctk.CTkEntry(wrapper, placeholder_text="Nome")
        self.name_entry.pack(fill="x", pady=(6, 4))
        self.address_entry = ctk.CTkEntry(wrapper, placeholder_text="Endereco")
        self.address_entry.pack(fill="x", pady=4)
        self.phone_entry = ctk.CTkEntry(wrapper, placeholder_text="Numero")
        self.phone_entry.pack(fill="x", pady=4)

        ctk.CTkLabel(wrapper, text="Pedido", anchor="w", font=("Segoe UI", 12, "bold")).pack(fill="x", pady=(10, 0))
        self.description_text = ctk.CTkTextbox(wrapper, height=170)
        self.description_text.pack(fill="x", pady=(4, 6))

        row = ctk.CTkFrame(wrapper, fg_color="transparent")
        row.pack(fill="x", pady=4)
        row.grid_columnconfigure((0, 1), weight=1)

        self.date_entry = ctk.CTkEntry(row, placeholder_text="Data (dd/mm/aaaa)")
        self.date_entry.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.time_entry = ctk.CTkEntry(row, placeholder_text="Hora (HH:MM)")
        self.time_entry.grid(row=0, column=1, sticky="ew", padx=(6, 0))

        attach_date_mask(self.date_entry)
        attach_time_mask(self.time_entry)

        buttons = ctk.CTkFrame(wrapper, fg_color="transparent")
        buttons.pack(fill="x", pady=(16, 0))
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
            text="Salvar Alteracoes" if existing_order else "Salvar Pedido",
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_dark"],
            command=self._save,
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0))

        self._prefill_if_editing()

    def _customer_label(self, customer: dict) -> str:
        name = customer.get("name") or "Sem nome"
        return f"{customer['id']} - {name}"

    def _prefill_if_editing(self) -> None:
        if not self.existing_order:
            now = datetime.now()
            self.date_entry.insert(0, now.strftime(BR_DATE_FMT))
            self.time_entry.insert(0, now.strftime("%H:%M"))
            return

        order = self.existing_order
        if order.get("customer_id"):
            customer_id = int(order["customer_id"])
            for label, current_id in self.customer_map.items():
                if current_id == customer_id:
                    self.customer_combo.set(label)
                    break
        elif order.get("customer_name_snapshot"):
            self.name_entry.insert(0, order.get("customer_name_snapshot") or "")

        if order.get("description"):
            self.description_text.insert("1.0", order.get("description") or "")

        dt = parse_iso_datetime(order.get("scheduled_datetime"))
        if dt:
            self.date_entry.insert(0, dt.strftime(BR_DATE_FMT))
            self.time_entry.insert(0, dt.strftime("%H:%M"))

    def _save(self) -> None:
        try:
            selection = self.customer_combo.get()
            selected_customer_id = None
            if selection and selection != "(Nenhum)":
                selected_customer_id = self.customer_map.get(selection)

            description = self.description_text.get("1.0", "end").strip()

            if self.existing_order:
                self.scheduled_order_service.update_order(
                    scheduled_order_id=int(self.existing_order["id"]),
                    selected_customer_id=selected_customer_id,
                    new_customer_name=self.name_entry.get(),
                    new_customer_address=self.address_entry.get(),
                    new_customer_phone=self.phone_entry.get(),
                    description=description,
                    date_text=self.date_entry.get(),
                    time_text=self.time_entry.get(),
                )
            else:
                self.scheduled_order_service.create_order(
                    selected_customer_id=selected_customer_id,
                    new_customer_name=self.name_entry.get(),
                    new_customer_address=self.address_entry.get(),
                    new_customer_phone=self.phone_entry.get(),
                    description=description,
                    date_text=self.date_entry.get(),
                    time_text=self.time_entry.get(),
                )
        except Exception as exc:
            messagebox.showerror("Erro", str(exc), parent=self)
            return

        self.on_success()
        self.destroy()


class ScheduledOrdersView(BaseView):
    def __init__(self, parent, scheduled_order_service: ScheduledOrderService, global_refresh_callback) -> None:
        super().__init__(parent, fg_color=COLORS["main_bg"])
        self.scheduled_order_service = scheduled_order_service
        self.global_refresh_callback = global_refresh_callback
        self.order_cache: dict[int, dict] = {}

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 10))
        header.grid_columnconfigure(0, weight=1)

        make_section_title(header, "Pedidos Agendados").grid(row=0, column=0, sticky="w")
        create_logo_label(header, width_limit=80).grid(row=0, column=1, padx=(8, 8), sticky="e")

        buttons = ctk.CTkFrame(header, fg_color="transparent")
        buttons.grid(row=0, column=2, sticky="e")

        ctk.CTkButton(
            buttons,
            text="Novo Pedido",
            command=self.open_new_dialog,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_dark"],
            width=120,
        ).grid(row=0, column=0, padx=4)

        ctk.CTkButton(
            buttons,
            text="Editar",
            command=self.edit_selected,
            fg_color="#3A6B4F",
            hover_color="#2D553F",
            width=90,
        ).grid(row=0, column=1, padx=4)

        ctk.CTkButton(
            buttons,
            text="Remover",
            command=self.remove_selected,
            fg_color="#3A6B4F",
            hover_color="#2D553F",
            width=95,
        ).grid(row=0, column=2, padx=4)

        ctk.CTkButton(
            buttons,
            text="Marcar Concluido",
            command=self.mark_selected_completed,
            fg_color="#3A6B4F",
            hover_color="#2D553F",
            width=130,
        ).grid(row=0, column=3, padx=4)

        ctk.CTkButton(
            buttons,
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
            columns=["id", "cliente", "pedido", "data", "status"],
            headings=["ID", "Cliente", "Pedido", "Data/Hora", "Status"],
            widths=[50, 180, 360, 170, 110],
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
        for item in self.scheduled_order_service.list_orders():
            order_id = int(item["id"])
            self.order_cache[order_id] = item

            dt = parse_iso_datetime(item.get("scheduled_datetime"))
            is_overdue = item.get("status") == "scheduled" and dt is not None and dt < now
            tag = "overdue" if is_overdue else "received" if item.get("status") == "completed" else ""

            status = "CONCLUIDO" if item.get("status") == "completed" else "AGENDADO"
            description = (item.get("description") or "-").replace("\n", " | ")

            self.tree.insert(
                "",
                "end",
                values=(
                    order_id,
                    item.get("customer_name") or item.get("customer_name_snapshot") or "Sem cliente",
                    description[:120],
                    format_br_datetime(item.get("scheduled_datetime")),
                    status,
                ),
                tags=(tag,) if tag else (),
            )

    def open_new_dialog(self) -> None:
        ScheduledOrderFormDialog(self, self.scheduled_order_service, self._on_data_changed)

    def _get_selected_id(self) -> int | None:
        selected = self.tree.selection()
        if not selected:
            return None
        values = self.tree.item(selected[0], "values")
        return int(values[0]) if values else None

    def edit_selected(self) -> None:
        order_id = self._get_selected_id()
        if order_id is None:
            messagebox.showwarning("Selecao", "Selecione um pedido para editar.")
            return

        order = self.order_cache.get(order_id)
        if not order:
            messagebox.showwarning("Erro", "Pedido nao encontrado.")
            return

        ScheduledOrderFormDialog(self, self.scheduled_order_service, self._on_data_changed, existing_order=order)

    def remove_selected(self) -> None:
        order_id = self._get_selected_id()
        if order_id is None:
            messagebox.showwarning("Selecao", "Selecione um pedido para remover.")
            return

        if not messagebox.askyesno("Confirmacao", "Deseja remover o pedido selecionado?"):
            return

        try:
            self.scheduled_order_service.delete_order(order_id)
        except Exception as exc:
            messagebox.showerror("Erro", str(exc))
            return

        self._on_data_changed()

    def mark_selected_completed(self) -> None:
        order_id = self._get_selected_id()
        if order_id is None:
            messagebox.showwarning("Selecao", "Selecione um pedido.")
            return

        try:
            self.scheduled_order_service.mark_completed(order_id)
        except Exception as exc:
            messagebox.showerror("Erro", str(exc))
            return

        self._on_data_changed()

    def _on_data_changed(self) -> None:
        self.refresh_data()
        self.global_refresh_callback()
