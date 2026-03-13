from __future__ import annotations

import os
import subprocess
from tkinter import messagebox, ttk

import customtkinter as ctk

from distribuidora.services.shopping_service import ShoppingService
from distribuidora.ui.theme import COLORS
from distribuidora.ui.widgets import make_section_title, make_treeview
from distribuidora.utils.dates import format_br_datetime
from .base_view import BaseView


class ShoppingView(BaseView):
    def __init__(self, parent, shopping_service: ShoppingService, global_refresh_callback) -> None:
        super().__init__(parent, fg_color=COLORS["main_bg"])
        self.shopping_service = shopping_service
        self.global_refresh_callback = global_refresh_callback

        self.current_template_id: int | None = None
        self.current_run_id: int | None = None
        self.run_vars: dict[int, ctk.BooleanVar] = {}

        self.grid_columnconfigure((0, 1), weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, columnspan=2, sticky="ew", padx=20, pady=(20, 10))
        header.grid_columnconfigure(0, weight=1)

        make_section_title(header, "Lista de Compras por Molde").grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            header,
            text="Atualizar",
            command=self.refresh_data,
            fg_color="#9AA79E",
            hover_color="#879288",
            width=100,
        ).grid(row=0, column=1, sticky="e")

        self._build_left_panel()
        self._build_right_panel()

    def _build_left_panel(self) -> None:
        left = ctk.CTkFrame(self, fg_color=COLORS["card"], corner_radius=12)
        left.grid(row=1, column=0, sticky="nsew", padx=(20, 8), pady=(0, 20))
        left.grid_columnconfigure(0, weight=1)
        left.grid_rowconfigure(1, weight=1)
        left.grid_rowconfigure(5, weight=1)

        ctk.CTkLabel(left, text="Moldes", font=("Segoe UI", 14, "bold"), anchor="w").grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 6))

        self.template_tree = make_treeview(
            left,
            columns=["id", "nome"],
            headings=["ID", "Molde"],
            widths=[55, 280],
        )
        self.template_tree.grid(row=1, column=0, sticky="nsew", padx=10)
        self.template_tree.bind("<<TreeviewSelect>>", lambda _: self.load_selected_template())

        template_form = ctk.CTkFrame(left, fg_color="transparent")
        template_form.grid(row=2, column=0, sticky="ew", padx=10, pady=8)
        template_form.grid_columnconfigure(0, weight=1)

        self.template_entry = ctk.CTkEntry(template_form, placeholder_text="Novo molde (ex: descartaveis)")
        self.template_entry.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.template_entry.bind("<Return>", lambda _: self.add_template())

        ctk.CTkButton(
            template_form,
            text="+",
            width=34,
            command=self.add_template,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_dark"],
        ).grid(row=0, column=1)

        template_actions = ctk.CTkFrame(left, fg_color="transparent")
        template_actions.grid(row=3, column=0, sticky="ew", padx=10)
        template_actions.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(
            template_actions,
            text="Editar Molde",
            command=self.edit_template,
            fg_color="#3A6B4F",
            hover_color="#2D553F",
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))

        ctk.CTkButton(
            template_actions,
            text="Remover Molde",
            command=self.remove_template,
            fg_color="#3A6B4F",
            hover_color="#2D553F",
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0))

        ctk.CTkLabel(left, text="Itens do molde", font=("Segoe UI", 14, "bold"), anchor="w").grid(row=4, column=0, sticky="ew", padx=10, pady=(8, 6))

        self.items_tree = make_treeview(
            left,
            columns=["id", "item"],
            headings=["ID", "Item"],
            widths=[55, 280],
        )
        self.items_tree.grid(row=5, column=0, sticky="nsew", padx=10)

        item_form = ctk.CTkFrame(left, fg_color="transparent")
        item_form.grid(row=6, column=0, sticky="ew", padx=10, pady=8)
        item_form.grid_columnconfigure(0, weight=1)

        self.item_entry = ctk.CTkEntry(item_form, placeholder_text="Novo item (Enter para adicionar)")
        self.item_entry.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.item_entry.bind("<Return>", lambda _: self.add_item())

        ctk.CTkButton(
            item_form,
            text="+",
            width=34,
            command=self.add_item,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_dark"],
        ).grid(row=0, column=1)

        actions = ctk.CTkFrame(left, fg_color="transparent")
        actions.grid(row=7, column=0, sticky="ew", padx=10, pady=(2, 10))
        actions.grid_columnconfigure((0, 1, 2), weight=1)

        ctk.CTkButton(
            actions,
            text="Editar Item",
            command=self.edit_selected_item,
            fg_color="#3A6B4F",
            hover_color="#2D553F",
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))

        ctk.CTkButton(
            actions,
            text="Remover Item",
            command=self.remove_selected_item,
            fg_color="#3A6B4F",
            hover_color="#2D553F",
        ).grid(row=0, column=1, sticky="ew", padx=6)

        ctk.CTkButton(
            actions,
            text="Gerar Checklist",
            command=self.create_run,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_dark"],
        ).grid(row=0, column=2, sticky="ew", padx=(6, 0))

    def _build_right_panel(self) -> None:
        right = ctk.CTkFrame(self, fg_color=COLORS["card"], corner_radius=12)
        right.grid(row=1, column=1, sticky="nsew", padx=(8, 20), pady=(0, 20))
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)

        self.run_title = ctk.CTkLabel(right, text="Checklist Ativo", font=("Segoe UI", 14, "bold"), anchor="w")
        self.run_title.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 6))

        self.run_scroll = ctk.CTkScrollableFrame(right, fg_color="#F7FBF7")
        self.run_scroll.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))

        self.run_info = ctk.CTkLabel(right, text="Selecione um molde para iniciar.", anchor="w", text_color=COLORS["muted"])
        self.run_info.grid(row=2, column=0, sticky="ew", padx=10)

        actions = ctk.CTkFrame(right, fg_color="transparent")
        actions.grid(row=3, column=0, sticky="ew", padx=10, pady=(8, 10))
        actions.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(
            actions,
            text="Finalizar e Gerar TXT",
            command=self.finalize_run,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_dark"],
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))

        ctk.CTkButton(
            actions,
            text="Abrir Pasta Exports",
            command=self.open_exports_folder,
            fg_color="#3A6B4F",
            hover_color="#2D553F",
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0))

    def on_show(self) -> None:
        self.refresh_data()

    def refresh_data(self) -> None:
        self.refresh_templates()
        if self.current_template_id:
            self.load_template_items(self.current_template_id)
            self.load_open_run(self.current_template_id)

    def refresh_templates(self) -> None:
        for row in self.template_tree.get_children():
            self.template_tree.delete(row)

        templates = self.shopping_service.list_templates()
        for template in templates:
            self.template_tree.insert("", "end", values=(template["id"], template["name"]))

    def _selected_template_id(self) -> int | None:
        selection = self.template_tree.selection()
        if not selection:
            return None
        values = self.template_tree.item(selection[0], "values")
        return int(values[0]) if values else None

    def load_selected_template(self) -> None:
        template_id = self._selected_template_id()
        self.current_template_id = template_id
        if template_id is None:
            return

        self.load_template_items(template_id)
        self.load_open_run(template_id)

    def add_template(self) -> None:
        name = self.template_entry.get()
        try:
            self.shopping_service.create_template(name)
        except Exception as exc:
            messagebox.showerror("Erro", str(exc))
            return

        self.template_entry.delete(0, "end")
        self.refresh_templates()

    def edit_template(self) -> None:
        template_id = self._selected_template_id()
        if template_id is None:
            messagebox.showwarning("Selecao", "Selecione um molde para editar.")
            return

        dialog = ctk.CTkInputDialog(text="Novo nome do molde:", title="Editar Molde")
        new_name = dialog.get_input()
        if new_name is None:
            return

        try:
            self.shopping_service.update_template(template_id, new_name)
        except Exception as exc:
            messagebox.showerror("Erro", str(exc))
            return

        self.refresh_templates()

    def remove_template(self) -> None:
        template_id = self._selected_template_id()
        if template_id is None:
            messagebox.showwarning("Selecao", "Selecione um molde para remover.")
            return

        if not messagebox.askyesno("Confirmacao", "Deseja remover este molde e seus historicos?"):
            return

        try:
            self.shopping_service.delete_template(template_id)
        except Exception as exc:
            messagebox.showerror("Erro", str(exc))
            return

        if self.current_template_id == template_id:
            self.current_template_id = None
            self.current_run_id = None
            self._clear_items_and_run()

        self.refresh_templates()
        self.global_refresh_callback()

    def load_template_items(self, template_id: int) -> None:
        for row in self.items_tree.get_children():
            self.items_tree.delete(row)

        for item in self.shopping_service.list_template_items(template_id):
            self.items_tree.insert("", "end", values=(item["id"], item["name"]))

    def add_item(self) -> None:
        if not self.current_template_id:
            messagebox.showwarning("Molde", "Selecione um molde para adicionar itens.")
            return

        text = self.item_entry.get()
        try:
            self.shopping_service.add_template_item(self.current_template_id, text)
        except Exception as exc:
            messagebox.showerror("Erro", str(exc))
            return

        self.item_entry.delete(0, "end")
        self.load_template_items(self.current_template_id)

    def _selected_item_id(self) -> int | None:
        selection = self.items_tree.selection()
        if not selection:
            return None
        values = self.items_tree.item(selection[0], "values")
        return int(values[0]) if values else None

    def edit_selected_item(self) -> None:
        item_id = self._selected_item_id()
        if item_id is None:
            messagebox.showwarning("Selecao", "Selecione um item para editar.")
            return

        dialog = ctk.CTkInputDialog(text="Novo nome do item:", title="Editar Item")
        new_name = dialog.get_input()
        if new_name is None:
            return

        try:
            self.shopping_service.update_template_item(item_id, new_name)
        except Exception as exc:
            messagebox.showerror("Erro", str(exc))
            return

        if self.current_template_id:
            self.load_template_items(self.current_template_id)

    def remove_selected_item(self) -> None:
        selection = self.items_tree.selection()
        if not selection:
            messagebox.showwarning("Selecao", "Selecione um item para remover.")
            return

        values = self.items_tree.item(selection[0], "values")
        item_id = int(values[0])
        self.shopping_service.delete_template_item(item_id)

        if self.current_template_id:
            self.load_template_items(self.current_template_id)

    def create_run(self) -> None:
        if not self.current_template_id:
            messagebox.showwarning("Molde", "Selecione um molde primeiro.")
            return

        try:
            self.shopping_service.create_run_from_template(self.current_template_id)
        except Exception as exc:
            messagebox.showerror("Erro", str(exc))
            return

        self.load_open_run(self.current_template_id)
        self.global_refresh_callback()

    def load_open_run(self, template_id: int) -> None:
        run = self.shopping_service.get_open_run(template_id)
        self.current_run_id = run["id"] if run else None

        for child in self.run_scroll.winfo_children():
            child.destroy()
        self.run_vars.clear()

        if not run:
            self.run_title.configure(text="Checklist Ativo")
            self.run_info.configure(text="Nenhum checklist aberto. Clique em 'Gerar Checklist'.")
            return

        created_at = format_br_datetime(run.get("created_at"))
        self.run_title.configure(text=f"Checklist Ativo (ID {run['id']})")
        self.run_info.configure(text=f"Criado em {created_at}. Marque os itens para compra.")

        for item in run["items"]:
            var = ctk.BooleanVar(value=bool(item["checked"]))
            self.run_vars[item["id"]] = var
            checkbox = ctk.CTkCheckBox(
                self.run_scroll,
                text=item["name"],
                variable=var,
                command=lambda item_id=item["id"], value=var: self.shopping_service.toggle_run_item(item_id, value.get()),
            )
            checkbox.pack(anchor="w", padx=8, pady=4)

    def finalize_run(self) -> None:
        if not self.current_run_id:
            messagebox.showwarning("Checklist", "Nao ha checklist aberto para finalizar.")
            return

        try:
            export_path = self.shopping_service.finalize_run(self.current_run_id)
        except Exception as exc:
            messagebox.showerror("Erro", str(exc))
            return

        try:
            subprocess.Popen(["notepad.exe", export_path], shell=False)
            messagebox.showinfo("TXT gerado", f"Arquivo criado e aberto no Bloco de Notas:\n{export_path}")
        except Exception:
            messagebox.showinfo("TXT gerado", f"Arquivo criado em:\n{export_path}")

        if self.current_template_id:
            self.load_open_run(self.current_template_id)

        self.global_refresh_callback()

    def open_exports_folder(self) -> None:
        from distribuidora.config import APP_PATHS

        try:
            os.startfile(str(APP_PATHS.exports_dir))
        except Exception as exc:
            messagebox.showerror("Erro", f"Nao foi possivel abrir a pasta: {exc}")

    def _clear_items_and_run(self) -> None:
        for row in self.items_tree.get_children():
            self.items_tree.delete(row)
        for child in self.run_scroll.winfo_children():
            child.destroy()
        self.run_title.configure(text="Checklist Ativo")
        self.run_info.configure(text="Selecione um molde para iniciar.")
