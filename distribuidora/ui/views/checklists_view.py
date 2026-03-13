from __future__ import annotations

from tkinter import messagebox, ttk

import customtkinter as ctk

from distribuidora.services.checklist_service import ChecklistService
from distribuidora.ui.theme import COLORS
from distribuidora.ui.widgets import make_treeview
from .base_view import BaseView


class ChecklistsView(BaseView):
    def __init__(self, parent, checklist_service: ChecklistService, global_refresh_callback) -> None:
        super().__init__(parent, fg_color=COLORS["main_bg"])
        self.checklist_service = checklist_service
        self.global_refresh_callback = global_refresh_callback

        self.period_vars: dict[str, dict[int, ctk.BooleanVar]] = {
            "daily": {},
            "weekly": {},
            "adhoc": {},
        }
        self.period_scrolls: dict[str, ctk.CTkScrollableFrame] = {}
        self.period_titles: dict[str, ctk.CTkLabel] = {}

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 10))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="Checklists",
            font=("Segoe UI", 20, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            header,
            text="Atualizar",
            command=self.refresh_data,
            fg_color="#9AA79E",
            hover_color="#879288",
            width=100,
        ).grid(row=0, column=1, sticky="e")

        self.tabview = ctk.CTkTabview(self, fg_color=COLORS["main_bg"])
        self.tabview.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 20))

        self.exec_tab = self.tabview.add("Execucao")
        self.edit_tab = self.tabview.add("Edicao")

        self._build_execution_tab()
        self._build_edit_tab()

    def _build_execution_tab(self) -> None:
        self.exec_tab.grid_columnconfigure((0, 1, 2), weight=1)
        self.exec_tab.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            self.exec_tab,
            text="Caminho: Checklists > Execucao",
            anchor="w",
            font=("Segoe UI", 12, "bold"),
            text_color=COLORS["muted"],
        ).grid(row=0, column=0, columnspan=3, sticky="ew", pady=(8, 8))

        self._build_period_panel(self.exec_tab, "daily", "Checklist Diario", 1, 0, allow_add=False)
        self._build_period_panel(self.exec_tab, "weekly", "Checklist Semanal", 1, 1, allow_add=False)
        self._build_period_panel(self.exec_tab, "adhoc", "Checklist Avulso", 1, 2, allow_add=True)

    def _build_period_panel(self, parent, period: str, title: str, row: int, column: int, allow_add: bool) -> None:
        panel = ctk.CTkFrame(parent, fg_color=COLORS["card"], corner_radius=12)
        panel.grid(row=row, column=column, sticky="nsew", padx=6, pady=6)
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(2, weight=1)

        title_label = ctk.CTkLabel(panel, text=title, font=("Segoe UI", 15, "bold"), anchor="w")
        title_label.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 6))
        self.period_titles[period] = title_label

        if allow_add:
            add_row = ctk.CTkFrame(panel, fg_color="transparent")
            add_row.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 6))
            add_row.grid_columnconfigure(0, weight=1)

            self.adhoc_entry = ctk.CTkEntry(add_row, placeholder_text="Nova tarefa avulsa")
            self.adhoc_entry.grid(row=0, column=0, sticky="ew", padx=(0, 6))
            self.adhoc_entry.bind("<Return>", lambda _: self.add_adhoc_item())

            ctk.CTkButton(
                add_row,
                text="+",
                width=34,
                command=self.add_adhoc_item,
                fg_color=COLORS["accent"],
                hover_color=COLORS["accent_dark"],
            ).grid(row=0, column=1)

        scroll = ctk.CTkScrollableFrame(panel, fg_color="#F7FBF7")
        scroll.grid(row=2, column=0, sticky="nsew", padx=10, pady=(0, 8))
        self.period_scrolls[period] = scroll

        finalize_text = {
            "daily": "Finalizar Dia",
            "weekly": "Finalizar Semana",
            "adhoc": "Finalizar Avulsas",
        }[period]

        ctk.CTkButton(
            panel,
            text=finalize_text,
            command=lambda p=period: self.finalize_period(p),
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_dark"],
        ).grid(row=3, column=0, sticky="ew", padx=10, pady=(0, 10))

    def _build_edit_tab(self) -> None:
        self.edit_tab.grid_columnconfigure((0, 1), weight=1)
        self.edit_tab.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            self.edit_tab,
            text="Caminho: Checklists > Edicao > Modelos Recorrentes",
            anchor="w",
            font=("Segoe UI", 12, "bold"),
            text_color=COLORS["muted"],
        ).grid(row=0, column=0, columnspan=2, sticky="ew", pady=(8, 8))

        self._build_template_editor(self.edit_tab, "daily", "Modelos Diarios", 1, 0)
        self._build_template_editor(self.edit_tab, "weekly", "Modelos Semanais", 1, 1)

    def _build_template_editor(self, parent, period: str, title: str, row: int, column: int) -> None:
        panel = ctk.CTkFrame(parent, fg_color=COLORS["card"], corner_radius=12)
        panel.grid(row=row, column=column, sticky="nsew", padx=6, pady=6)
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(panel, text=title, font=("Segoe UI", 15, "bold"), anchor="w").grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 6))

        tree = make_treeview(
            panel,
            columns=["id", "titulo"],
            headings=["ID", "Tarefa"],
            widths=[55, 250],
        )
        tree.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 8))

        form = ctk.CTkFrame(panel, fg_color="transparent")
        form.grid(row=2, column=0, sticky="ew", padx=10, pady=(0, 8))
        form.grid_columnconfigure(0, weight=1)

        entry = ctk.CTkEntry(form, placeholder_text="Nova tarefa recorrente")
        entry.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        entry.bind("<Return>", lambda _, p=period: self.add_template(p))

        ctk.CTkButton(
            form,
            text="+",
            width=34,
            command=lambda p=period: self.add_template(p),
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_dark"],
        ).grid(row=0, column=1)

        actions = ctk.CTkFrame(panel, fg_color="transparent")
        actions.grid(row=3, column=0, sticky="ew", padx=10, pady=(0, 10))
        actions.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(
            actions,
            text="Editar",
            command=lambda p=period: self.edit_selected_template(p),
            fg_color="#3A6B4F",
            hover_color="#2D553F",
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))

        ctk.CTkButton(
            actions,
            text="Remover",
            command=lambda p=period: self.remove_selected_template(p),
            fg_color="#3A6B4F",
            hover_color="#2D553F",
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0))

        if period == "daily":
            self.daily_templates_tree = tree
            self.daily_entry = entry
        else:
            self.weekly_templates_tree = tree
            self.weekly_entry = entry

    def on_show(self) -> None:
        self.refresh_data()

    def refresh_data(self) -> None:
        self._load_templates("daily")
        self._load_templates("weekly")
        self._load_cycle("daily")
        self._load_cycle("weekly")
        self._load_cycle("adhoc")

    def _load_templates(self, period: str) -> None:
        tree = self.daily_templates_tree if period == "daily" else self.weekly_templates_tree
        for row in tree.get_children():
            tree.delete(row)

        for template in self.checklist_service.list_templates(period):
            tree.insert("", "end", values=(template["id"], template["title"]))

    def _load_cycle(self, period: str) -> None:
        state = self.checklist_service.get_current_cycle(period)
        cycle = state["cycle"]
        items = state["items"]

        self.period_titles[period].configure(text=f"{self.period_titles[period].cget('text').split('(')[0].strip()} ({cycle['cycle_key']})")
        container = self.period_scrolls[period]
        vars_map = self.period_vars[period]

        for child in container.winfo_children():
            child.destroy()
        vars_map.clear()

        if not items:
            ctk.CTkLabel(container, text="Sem tarefas neste ciclo.", text_color=COLORS["muted"]).pack(anchor="w", padx=8, pady=8)
            return

        for item in items:
            row = ctk.CTkFrame(container, fg_color="transparent")
            row.pack(fill="x", padx=8, pady=4)
            row.grid_columnconfigure(0, weight=1)

            var = ctk.BooleanVar(value=bool(item["completed"]))
            vars_map[int(item["id"])] = var

            ctk.CTkCheckBox(
                row,
                text=item["title"],
                variable=var,
                command=lambda item_id=item["id"], value=var: self.toggle_item(int(item_id), bool(value.get())),
            ).grid(row=0, column=0, sticky="w")

            ctk.CTkButton(
                row,
                text="Remover",
                width=80,
                fg_color="#9AA79E",
                hover_color="#879288",
                command=lambda item_id=item["id"]: self.remove_cycle_item(int(item_id)),
            ).grid(row=0, column=1, sticky="e")

    def add_template(self, period: str) -> None:
        entry = self.daily_entry if period == "daily" else self.weekly_entry
        text = entry.get()
        try:
            self.checklist_service.add_template(period, text)
        except Exception as exc:
            messagebox.showerror("Erro", str(exc))
            return

        entry.delete(0, "end")
        self._on_data_changed()

    def add_adhoc_item(self) -> None:
        text = self.adhoc_entry.get()
        try:
            self.checklist_service.add_adhoc_item(text)
        except Exception as exc:
            messagebox.showerror("Erro", str(exc))
            return

        self.adhoc_entry.delete(0, "end")
        self._on_data_changed()

    def remove_selected_template(self, period: str) -> None:
        tree = self.daily_templates_tree if period == "daily" else self.weekly_templates_tree
        selection = tree.selection()
        if not selection:
            messagebox.showwarning("Selecao", "Selecione uma tarefa para remover.")
            return

        values = tree.item(selection[0], "values")
        template_id = int(values[0])

        self.checklist_service.delete_template(template_id)
        self._on_data_changed()

    def edit_selected_template(self, period: str) -> None:
        tree = self.daily_templates_tree if period == "daily" else self.weekly_templates_tree
        selection = tree.selection()
        if not selection:
            messagebox.showwarning("Selecao", "Selecione uma tarefa para editar.")
            return

        values = tree.item(selection[0], "values")
        template_id = int(values[0])
        dialog = ctk.CTkInputDialog(text="Novo nome da tarefa:", title="Editar Tarefa")
        dialog_input = dialog.get_input()
        if dialog_input is None:
            return

        new_title = dialog_input.strip()
        if not new_title:
            messagebox.showwarning("Validacao", "O titulo nao pode ficar vazio.")
            return

        try:
            self.checklist_service.update_template(template_id, new_title)
        except Exception as exc:
            messagebox.showerror("Erro", str(exc))
            return

        self._on_data_changed()

    def toggle_item(self, item_id: int, checked: bool) -> None:
        self.checklist_service.toggle_item(item_id, checked)

    def remove_cycle_item(self, item_id: int) -> None:
        if not messagebox.askyesno("Confirmacao", "Remover este item desta checklist atual?"):
            return
        self.checklist_service.remove_cycle_item(item_id)
        self._on_data_changed()

    def finalize_period(self, period: str) -> None:
        try:
            result = self.checklist_service.finalize_current_cycle(period)
        except Exception as exc:
            messagebox.showerror("Erro", str(exc))
            return

        messagebox.showinfo("Ciclo finalizado", result["pending_summary"])
        self._on_data_changed()

    def _on_data_changed(self) -> None:
        self.refresh_data()
        self.global_refresh_callback()
