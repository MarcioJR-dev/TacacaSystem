from __future__ import annotations

from datetime import datetime
from tkinter import messagebox, ttk

import customtkinter as ctk

from distribuidora.services.debt_service import DebtService
from distribuidora.ui.input_masks import attach_date_mask, attach_time_mask
from distribuidora.ui.theme import COLORS
from distribuidora.ui.widgets import make_section_title, make_treeview
from distribuidora.utils.dates import BR_DATE_FMT, format_br_datetime, parse_iso_datetime
from distribuidora.utils.formatters import format_money
from .base_view import BaseView


class DebtFormDialog(ctk.CTkToplevel):
    def __init__(self, parent, debt_service: DebtService, on_success, existing_debt: dict | None = None) -> None:
        super().__init__(parent)
        self.debt_service = debt_service
        self.on_success = on_success
        self.existing_debt = existing_debt

        self.title("Editar Divida" if existing_debt else "Nova Divida")
        self.geometry("600x620")
        self.resizable(False, False)

        self.transient(parent)
        self.grab_set()

        self.customers = self.debt_service.list_customers()
        self.customer_map = {
            self._customer_label(item): item["id"] for item in self.customers
        }

        wrapper = ctk.CTkFrame(self, fg_color=COLORS["main_bg"])
        wrapper.pack(fill="both", expand=True, padx=12, pady=12)

        ctk.CTkLabel(wrapper, text="Selecionar Cliente Existente", anchor="w", font=("Segoe UI", 12, "bold")).pack(fill="x", pady=(4, 0))
        self.customer_combo = ctk.CTkComboBox(
            wrapper,
            values=["(Nenhum)"] + list(self.customer_map.keys()),
            width=500,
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

        ctk.CTkLabel(wrapper, text="Pedido", anchor="w").pack(fill="x", pady=(10, 0))
        self.description_text = ctk.CTkTextbox(wrapper, height=150)
        self.description_text.pack(fill="x", pady=(4, 4))

        row = ctk.CTkFrame(wrapper, fg_color="transparent")
        row.pack(fill="x", pady=4)
        row.grid_columnconfigure((0, 1, 2), weight=1)

        self.amount_entry = ctk.CTkEntry(row, placeholder_text="Valor (R$)")
        self.amount_entry.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.date_entry = ctk.CTkEntry(row, placeholder_text="Data (dd/mm/aaaa)")
        self.date_entry.grid(row=0, column=1, sticky="ew", padx=6)
        self.time_entry = ctk.CTkEntry(row, placeholder_text="Hora (HH:MM)")
        self.time_entry.grid(row=0, column=2, sticky="ew", padx=(6, 0))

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
            text="Salvar Alteracoes" if existing_debt else "Salvar Divida",
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_dark"],
            command=self._save,
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0))

        self._prefill_if_editing()

    def _customer_label(self, customer: dict) -> str:
        name = customer.get("name") or "Sem nome"
        return f"{customer['id']} - {name}"

    def _prefill_if_editing(self) -> None:
        if not self.existing_debt:
            return

        debt = self.existing_debt
        if debt.get("customer_id"):
            customer_id = int(debt["customer_id"])
            for label, current_id in self.customer_map.items():
                if current_id == customer_id:
                    self.customer_combo.set(label)
                    break
        elif debt.get("customer_name_snapshot"):
            self.name_entry.insert(0, debt.get("customer_name_snapshot") or "")

        if debt.get("description"):
            self.description_text.insert("1.0", debt.get("description") or "")
        if debt.get("amount") is not None:
            amount = f"{float(debt['amount']):.2f}".replace(".", ",")
            self.amount_entry.insert(0, amount)

        due = parse_iso_datetime(debt.get("due_datetime"))
        if due:
            self.date_entry.insert(0, due.strftime(BR_DATE_FMT))
            self.time_entry.insert(0, due.strftime("%H:%M"))

    def _save(self) -> None:
        try:
            selection = self.customer_combo.get()
            selected_customer_id = None
            if selection and selection != "(Nenhum)":
                selected_customer_id = self.customer_map.get(selection)

            description = self.description_text.get("1.0", "end").strip()

            if self.existing_debt:
                self.debt_service.update_debt(
                    debt_id=int(self.existing_debt["id"]),
                    selected_customer_id=selected_customer_id,
                    new_customer_name=self.name_entry.get(),
                    new_customer_address=self.address_entry.get(),
                    new_customer_phone=self.phone_entry.get(),
                    description=description,
                    amount_text=self.amount_entry.get(),
                    due_date_text=self.date_entry.get(),
                    due_time_text=self.time_entry.get(),
                )
            else:
                self.debt_service.create_debt(
                    selected_customer_id=selected_customer_id,
                    new_customer_name=self.name_entry.get(),
                    new_customer_address=self.address_entry.get(),
                    new_customer_phone=self.phone_entry.get(),
                    description=description,
                    amount_text=self.amount_entry.get(),
                    due_date_text=self.date_entry.get(),
                    due_time_text=self.time_entry.get(),
                )
        except Exception as exc:
            messagebox.showerror("Erro", str(exc), parent=self)
            return

        self.on_success()
        self.destroy()


class DebtsView(BaseView):
    def __init__(self, parent, debt_service: DebtService, global_refresh_callback) -> None:
        super().__init__(parent, fg_color=COLORS["main_bg"])
        self.debt_service = debt_service
        self.global_refresh_callback = global_refresh_callback
        self.debt_cache: dict[int, dict] = {}

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 10))
        header.grid_columnconfigure(0, weight=1)

        title = make_section_title(header, "Clientes Endividados")
        title.grid(row=0, column=0, sticky="w")

        buttons = ctk.CTkFrame(header, fg_color="transparent")
        buttons.grid(row=0, column=1, sticky="e")

        ctk.CTkButton(
            buttons,
            text="Nova Divida",
            command=self.open_new_debt_dialog,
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
            text="Marcar como Pago",
            command=self.mark_selected_paid,
            fg_color="#3A6B4F",
            hover_color="#2D553F",
            width=140,
        ).grid(row=0, column=3, padx=4)

        ctk.CTkButton(
            buttons,
            text="Atualizar",
            command=self.refresh_data,
            fg_color="#9AA79E",
            hover_color="#879288",
            width=100,
        ).grid(row=0, column=4, padx=4)

        table_frame = ctk.CTkFrame(self, fg_color=COLORS["card"], corner_radius=12)
        table_frame.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 20))
        table_frame.grid_columnconfigure(0, weight=1)
        table_frame.grid_rowconfigure(0, weight=1)

        self.tree = make_treeview(
            table_frame,
            columns=["id", "cliente", "pedido", "valor", "vencimento", "status"],
            headings=["ID", "Cliente", "Pedido", "Valor", "Vencimento", "Status"],
            widths=[50, 170, 260, 120, 150, 120],
        )
        self.tree.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)

        yscroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=yscroll.set)
        yscroll.grid(row=0, column=1, sticky="ns", pady=10)

    def on_show(self) -> None:
        self.refresh_data()

    def refresh_data(self) -> None:
        for row in self.tree.get_children():
            self.tree.delete(row)
        self.debt_cache.clear()

        now = datetime.now()
        for debt in self.debt_service.list_debts():
            debt_id = int(debt["id"])
            self.debt_cache[debt_id] = debt

            due = parse_iso_datetime(debt.get("due_datetime"))
            is_overdue = debt.get("status") == "pending" and due is not None and due < now
            tag = "overdue" if is_overdue else "paid" if debt.get("status") == "paid" else ""

            customer_name = debt.get("customer_name") or debt.get("customer_name_snapshot") or "Sem cliente"
            status_text = "PAGO" if debt.get("status") == "paid" else "PENDENTE"

            self.tree.insert(
                "",
                "end",
                values=(
                    debt_id,
                    customer_name,
                    (debt.get("description") or "-").replace("\n", " | ")[:120],
                    format_money(debt.get("amount")),
                    format_br_datetime(debt.get("due_datetime")),
                    status_text,
                ),
                tags=(tag,) if tag else (),
            )

    def open_new_debt_dialog(self) -> None:
        DebtFormDialog(self, self.debt_service, self._on_data_changed)

    def _get_selected_id(self) -> int | None:
        selection = self.tree.selection()
        if not selection:
            return None
        values = self.tree.item(selection[0], "values")
        return int(values[0]) if values else None

    def edit_selected(self) -> None:
        debt_id = self._get_selected_id()
        if debt_id is None:
            messagebox.showwarning("Selecao", "Selecione uma divida para editar.")
            return

        debt = self.debt_cache.get(debt_id)
        if not debt:
            messagebox.showwarning("Erro", "Divida nao encontrada.")
            return

        DebtFormDialog(self, self.debt_service, self._on_data_changed, existing_debt=debt)

    def remove_selected(self) -> None:
        debt_id = self._get_selected_id()
        if debt_id is None:
            messagebox.showwarning("Selecao", "Selecione uma divida para remover.")
            return

        if not messagebox.askyesno("Confirmacao", "Deseja remover a divida selecionada?"):
            return

        try:
            self.debt_service.delete_debt(debt_id)
        except Exception as exc:
            messagebox.showerror("Erro", str(exc))
            return

        self._on_data_changed()

    def mark_selected_paid(self) -> None:
        debt_id = self._get_selected_id()
        if debt_id is None:
            messagebox.showwarning("Selecao", "Selecione uma divida para marcar como paga.")
            return

        try:
            self.debt_service.mark_paid(debt_id)
        except Exception as exc:
            messagebox.showerror("Erro", str(exc))
            return

        self._on_data_changed()

    def _on_data_changed(self) -> None:
        self.refresh_data()
        self.global_refresh_callback()
