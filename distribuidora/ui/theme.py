from __future__ import annotations

import customtkinter as ctk
from tkinter import ttk


COLORS = {
    "sidebar": "#103A2E",
    "sidebar_hover": "#1A5B45",
    "main_bg": "#F2F7F2",
    "card": "#FFFFFF",
    "accent": "#1F7A3D",
    "accent_dark": "#15562A",
    "text": "#183126",
    "muted": "#5A6F63",
    "danger": "#B3261E",
    "warning": "#C77800",
}


def setup_theme() -> None:
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("green")


def setup_treeview_style(root) -> None:
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(
        "Tacaca.Treeview",
        background="#FFFFFF",
        foreground="#183126",
        rowheight=28,
        fieldbackground="#FFFFFF",
        borderwidth=0,
    )
    style.configure(
        "Tacaca.Treeview.Heading",
        background="#DCEBDD",
        foreground="#183126",
        font=("Segoe UI", 10, "bold"),
        borderwidth=0,
    )
    style.map(
        "Tacaca.Treeview",
        background=[("selected", "#BFE0C8")],
        foreground=[("selected", "#183126")],
    )
