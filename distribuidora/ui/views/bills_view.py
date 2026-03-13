from __future__ import annotations

import os
from tkinter import filedialog, messagebox, ttk

import customtkinter as ctk

from distribuidora.services.bill_service import BillService
from distribuidora.ui.input_masks import attach_date_mask, attach_time_mask
from distribuidora.ui.theme import COLORS
from distribuidora.ui.widgets import make_section_title, make_treeview
from distribuidora.utils.dates import BR_DATE_FMT, format_br_datetime, parse_iso_datetime
from distribuidora.utils.formatters import format_money
from .base_view import BaseView


class BillFormDialog(ctk.CTkToplevel):
    def __init__(self, parent, bill_service: BillService, on_success, existing_bill: dict | None = None) -> None:
        super().__init__(parent)
        self.bill_service = bill_service
        self.on_success = on_success
        self.existing_bill = existing_bill
        self.pdf_path: str | None = None

        self.title("Editar Boleto" if existing_bill else "Registrar Boleto")
        self.geometry("520x380")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        wrapper = ctk.CTkFrame(self, fg_color=COLORS["main_bg"])
        wrapper.pack(fill="both", expand=True, padx=12, pady=12)

        self.title_entry = ctk.CTkEntry(wrapper, placeholder_text="Nome/Referencia do boleto")
        self.title_entry.pack(fill="x", pady=(6, 4))

        self.amount_entry = ctk.CTkEntry(wrapper, placeholder_text="Valor (R$)")
        self.amount_entry.pack(fill="x", pady=4)

        date_row = ctk.CTkFrame(wrapper, fg_color="transparent")
        date_row.pack(fill="x", pady=4)
        date_row.grid_columnconfigure((0, 1), weight=1)

        self.date_entry = ctk.CTkEntry(date_row, placeholder_text="Data (dd/mm/aaaa)")
        self.date_entry.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.time_entry = ctk.CTkEntry(date_row, placeholder_text="Hora (HH:MM)")
        self.time_entry.grid(row=0, column=1, sticky="ew", padx=(6, 0))

        attach_date_mask(self.date_entry)
        attach_time_mask(self.time_entry)

        file_row = ctk.CTkFrame(wrapper, fg_color="transparent")
        file_row.pack(fill="x", pady=(10, 4))
        file_row.grid_columnconfigure(0, weight=1)

        self.file_label = ctk.CTkLabel(file_row, text="Nenhum PDF selecionado", anchor="w")
        self.file_label.grid(row=0, column=0, sticky="ew")

        ctk.CTkButton(
            file_row,
            text="Anexar PDF",
            command=self._select_file,
            fg_color="#3A6B4F",
            hover_color="#2D553F",
            width=110,
        ).grid(row=0, column=1, padx=(10, 0))

        buttons = ctk.CTkFrame(wrapper, fg_color="transparent")
        buttons.pack(fill="x", pady=(18, 0))
        buttons.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(
            buttons,
            text="Cancelar",
            command=self.destroy,
            fg_color="#9AA79E",
            hover_color="#879288",
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))

        ctk.CTkButton(
            buttons,
            text="Salvar Alteracoes" if existing_bill else "Salvar",
            command=self._save,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_dark"],
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0))

        self._prefill_if_editing()

    def _prefill_if_editing(self) -> None:
        if not self.existing_bill:
            return

        bill = self.existing_bill
        if bill.get("title"):
            self.title_entry.insert(0, bill.get("title") or "")
        if bill.get("amount") is not None:
            self.amount_entry.insert(0, f"{float(bill['amount']):.2f}".replace(".", ","))

        due = parse_iso_datetime(bill.get("due_datetime"))
        if due:
            self.date_entry.insert(0, due.strftime(BR_DATE_FMT))
            self.time_entry.insert(0, due.strftime("%H:%M"))

        if bill.get("pdf_original_name"):
            self.file_label.configure(text=f"Atual: {bill['pdf_original_name']}")

    def _select_file(self) -> None:
        path = filedialog.askopenfilename(
            title="Selecionar boleto PDF",
            filetypes=[("PDF", "*.pdf"), ("Todos", "*.*")],
        )
        if path:
            self.pdf_path = path
            self.file_label.configure(text=os.path.basename(path))

    def _save(self) -> None:
        try:
            if self.existing_bill:
                self.bill_service.update_bill(
                    bill_id=int(self.existing_bill["id"]),
                    title=self.title_entry.get(),
                    amount_text=self.amount_entry.get(),
                    date_text=self.date_entry.get(),
                    time_text=self.time_entry.get(),
                    pdf_source_path=self.pdf_path,
                )
            else:
                self.bill_service.create_bill(
                    title=self.title_entry.get(),
                    amount_text=self.amount_entry.get(),
                    date_text=self.date_entry.get(),
                    time_text=self.time_entry.get(),
                    pdf_source_path=self.pdf_path,
                )
        except Exception as exc:
            messagebox.showerror("Erro", str(exc), parent=self)
            return

        self.on_success()
        self.destroy()


class BillsView(BaseView):
    def __init__(self, parent, bill_service: BillService, global_refresh_callback) -> None:
        super().__init__(parent, fg_color=COLORS["main_bg"])
        self.bill_service = bill_service
        self.global_refresh_callback = global_refresh_callback
        self.bill_cache: dict[int, dict] = {}

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 10))
        header.grid_columnconfigure(0, weight=1)

        make_section_title(header, "Boletos a Vencer").grid(row=0, column=0, sticky="w")

        actions = ctk.CTkFrame(header, fg_color="transparent")
        actions.grid(row=0, column=1, sticky="e")

        ctk.CTkButton(
            actions,
            text="Novo Boleto",
            command=self.open_new_dialog,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_dark"],
            width=120,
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
            text="Marcar Pago",
            command=self.mark_selected_paid,
            fg_color="#3A6B4F",
            hover_color="#2D553F",
            width=110,
        ).grid(row=0, column=3, padx=4)

        ctk.CTkButton(
            actions,
            text="Abrir PDF",
            command=self.open_selected_pdf,
            fg_color="#3A6B4F",
            hover_color="#2D553F",
            width=100,
        ).grid(row=0, column=4, padx=4)

        ctk.CTkButton(
            actions,
            text="Atualizar",
            command=self.refresh_data,
            fg_color="#9AA79E",
            hover_color="#879288",
            width=100,
        ).grid(row=0, column=5, padx=4)

        table = ctk.CTkFrame(self, fg_color=COLORS["card"], corner_radius=12)
        table.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 20))
        table.grid_columnconfigure(0, weight=1)
        table.grid_rowconfigure(0, weight=1)

        self.tree = make_treeview(
            table,
            columns=["id", "nome", "valor", "vencimento", "anexo", "status"],
            headings=["ID", "Boleto", "Valor", "Vencimento", "PDF", "Status"],
            widths=[50, 250, 120, 160, 180, 100],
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
        self.bill_cache.clear()

        from datetime import datetime

        now = datetime.now()
        for bill in self.bill_service.list_bills():
            bill_id = int(bill["id"])
            self.bill_cache[bill_id] = bill

            due_dt = parse_iso_datetime(bill.get("due_datetime"))
            is_overdue = bill.get("status") == "pending" and due_dt is not None and due_dt < now
            tag = "overdue" if is_overdue else "paid" if bill.get("status") == "paid" else ""

            self.tree.insert(
                "",
                "end",
                values=(
                    bill_id,
                    bill.get("title") or "Sem nome",
                    format_money(bill.get("amount")),
                    format_br_datetime(bill.get("due_datetime")),
                    bill.get("pdf_original_name") or "-",
                    "PAGO" if bill.get("status") == "paid" else "PENDENTE",
                ),
                tags=(tag,) if tag else (),
            )

    def open_new_dialog(self) -> None:
        BillFormDialog(self, self.bill_service, self._on_data_changed)

    def _get_selected_id(self) -> int | None:
        selected = self.tree.selection()
        if not selected:
            return None
        values = self.tree.item(selected[0], "values")
        return int(values[0]) if values else None

    def edit_selected(self) -> None:
        bill_id = self._get_selected_id()
        if bill_id is None:
            messagebox.showwarning("Selecao", "Selecione um boleto para editar.")
            return

        bill = self.bill_cache.get(bill_id)
        if not bill:
            messagebox.showwarning("Erro", "Boleto nao encontrado.")
            return

        BillFormDialog(self, self.bill_service, self._on_data_changed, existing_bill=bill)

    def remove_selected(self) -> None:
        bill_id = self._get_selected_id()
        if bill_id is None:
            messagebox.showwarning("Selecao", "Selecione um boleto para remover.")
            return

        if not messagebox.askyesno("Confirmacao", "Deseja remover o boleto selecionado?"):
            return

        try:
            self.bill_service.delete_bill(bill_id)
        except Exception as exc:
            messagebox.showerror("Erro", str(exc))
            return

        self._on_data_changed()

    def mark_selected_paid(self) -> None:
        bill_id = self._get_selected_id()
        if bill_id is None:
            messagebox.showwarning("Selecao", "Selecione um boleto.")
            return

        try:
            self.bill_service.mark_paid(bill_id)
        except Exception as exc:
            messagebox.showerror("Erro", str(exc))
            return

        self._on_data_changed()

    def open_selected_pdf(self) -> None:
        bill_id = self._get_selected_id()
        if bill_id is None:
            messagebox.showwarning("Selecao", "Selecione um boleto com PDF anexado.")
            return

        path = self.bill_service.get_pdf_path(bill_id)
        if not path:
            messagebox.showwarning("PDF", "Nenhum PDF encontrado para este boleto.")
            return

        try:
            os.startfile(path)
        except Exception as exc:
            messagebox.showerror("Erro", f"Nao foi possivel abrir o PDF: {exc}")

    def _on_data_changed(self) -> None:
        self.refresh_data()
        self.global_refresh_callback()
