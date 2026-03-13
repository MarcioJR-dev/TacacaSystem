from __future__ import annotations

from tkinter import ttk

import customtkinter as ctk

from distribuidora.ui.theme import COLORS


def make_section_title(parent, text: str) -> ctk.CTkLabel:
    label = ctk.CTkLabel(
        parent,
        text=text,
        anchor="w",
        font=("Segoe UI", 18, "bold"),
        text_color=COLORS["text"],
    )
    return label


def make_treeview(parent, columns: list[str], headings: list[str], widths: list[int]) -> ttk.Treeview:
    tree = ttk.Treeview(parent, columns=columns, show="headings", style="Tacaca.Treeview")
    for column, heading, width in zip(columns, headings, widths):
        tree.heading(column, text=heading)
        tree.column(column, width=width, anchor="w")

    tree.tag_configure("overdue", foreground=COLORS["danger"])
    tree.tag_configure("paid", foreground=COLORS["muted"])
    tree.tag_configure("received", foreground=COLORS["muted"])
    return tree
