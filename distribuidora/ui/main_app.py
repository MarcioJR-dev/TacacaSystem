from __future__ import annotations

import customtkinter as ctk

from distribuidora.services.container import ServiceContainer, build_services
from distribuidora.ui.logo import create_logo_label
from distribuidora.ui.theme import COLORS, setup_theme, setup_treeview_style
from distribuidora.utils.clock import now_brasilia
from distribuidora.ui.views.bills_view import BillsView
from distribuidora.ui.views.calendar_view import CalendarView
from distribuidora.ui.views.checklists_view import ChecklistsView
from distribuidora.ui.views.dashboard_view import DashboardView
from distribuidora.ui.views.debts_view import DebtsView
from distribuidora.ui.views.orders_view import OrdersView
from distribuidora.ui.views.scheduled_orders_view import ScheduledOrdersView
from distribuidora.ui.views.shopping_view import ShoppingView


class MainApp(ctk.CTk):
    def __init__(self, services: ServiceContainer) -> None:
        setup_theme()
        super().__init__()
        self.withdraw()
        self.services = services

        setup_treeview_style(self)

        self.title("Sistema Distribuidora")
        self.geometry("1460x900")
        self.minsize(1200, 760)

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.sidebar = ctk.CTkFrame(self, fg_color=COLORS["sidebar"], corner_radius=0, width=240)
        self.sidebar.grid(row=0, column=0, sticky="nsw")
        self.sidebar.grid_rowconfigure(9, weight=1)

        logo = create_logo_label(self.sidebar, width_limit=170)
        logo.grid(row=0, column=0, padx=20, pady=(18, 10), sticky="w")

        subtitle = ctk.CTkLabel(
            self.sidebar,
            text="Distribuidora offline",
            font=("Segoe UI", 12),
            text_color="#BFDAC8",
        )
        subtitle.grid(row=1, column=0, padx=20, sticky="w")

        self.content = ctk.CTkFrame(self, fg_color=COLORS["main_bg"], corner_radius=0)
        self.content.grid(row=0, column=1, sticky="nsew")
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(1, weight=1)

        self.topbar = ctk.CTkFrame(self.content, fg_color=COLORS["main_bg"], height=46)
        self.topbar.grid(row=0, column=0, sticky="ew", padx=16, pady=(10, 0))
        self.topbar.grid_columnconfigure(0, weight=1)

        self.clock_label = ctk.CTkLabel(
            self.topbar,
            text="--/--/---- --:--:--",
            anchor="e",
            font=("Segoe UI", 28, "bold"),
            text_color=COLORS["text"],
        )
        self.clock_label.grid(row=0, column=0, sticky="e")

        self.pages: dict[str, ctk.CTkFrame] = {}
        self.nav_buttons: dict[str, ctk.CTkButton] = {}

        self._build_pages()
        self._build_sidebar_buttons()
        self._start_clock()

        self.show_page("dashboard")
        self.after(50, self._show_after_load)

    def _build_pages(self) -> None:
        global_refresh = self.refresh_cross_views

        self.pages["dashboard"] = DashboardView(self.content, self.services.dashboard_service, self.refresh_cross_views)
        self.pages["scheduled_orders"] = ScheduledOrdersView(self.content, self.services.scheduled_order_service, global_refresh)
        self.pages["debts"] = DebtsView(self.content, self.services.debt_service, global_refresh)
        self.pages["orders"] = OrdersView(self.content, self.services.order_service, global_refresh)
        self.pages["bills"] = BillsView(self.content, self.services.bill_service, global_refresh)
        self.pages["checklists"] = ChecklistsView(self.content, self.services.checklist_service, global_refresh)
        self.pages["calendar"] = CalendarView(self.content, self.services.event_service, global_refresh)
        self.pages["shopping"] = ShoppingView(self.content, self.services.shopping_service, global_refresh)

        for frame in self.pages.values():
            frame.grid(row=1, column=0, sticky="nsew")

    def _build_sidebar_buttons(self) -> None:
        items = [
            ("dashboard", "Pagina Principal"),
            ("scheduled_orders", "Pedidos Agendados"),
            ("debts", "Clientes Endividados"),
            ("orders", "Receber Encomendas"),
            ("bills", "Boletos a Vencer"),
            ("checklists", "Checklists"),
            ("calendar", "Calendario"),
            ("shopping", "Lista de Compras"),
        ]

        for index, (key, label) in enumerate(items, start=2):
            button = ctk.CTkButton(
                self.sidebar,
                text=label,
                command=lambda page_key=key: self.show_page(page_key),
                anchor="w",
                fg_color="transparent",
                hover_color=COLORS["sidebar_hover"],
                text_color="#EAF6ED",
                font=("Segoe UI", 13, "bold"),
                corner_radius=8,
                width=200,
                height=42,
            )
            button.grid(row=index, column=0, padx=16, pady=4, sticky="ew")
            self.nav_buttons[key] = button

    def show_page(self, page_key: str) -> None:
        for key, button in self.nav_buttons.items():
            if key == page_key:
                button.configure(fg_color=COLORS["sidebar_hover"])
            else:
                button.configure(fg_color="transparent")

        frame = self.pages[page_key]
        frame.tkraise()

        on_show = getattr(frame, "on_show", None)
        if callable(on_show):
            on_show()

    def refresh_cross_views(self) -> None:
        dashboard = self.pages.get("dashboard")
        calendar = self.pages.get("calendar")

        if dashboard and hasattr(dashboard, "refresh_data"):
            dashboard.refresh_data()
        if calendar and hasattr(calendar, "refresh_data"):
            calendar.refresh_data()

    def _start_clock(self) -> None:
        now = now_brasilia()
        self.clock_label.configure(text=now.strftime("%d/%m/%Y %H:%M:%S"))
        self.after(1000, self._start_clock)

    def _show_after_load(self) -> None:
        self.update_idletasks()
        self.deiconify()



def run() -> None:
    services = build_services()
    app = MainApp(services)
    app.mainloop()
