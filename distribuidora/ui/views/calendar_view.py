from __future__ import annotations

from datetime import datetime
from tkinter import messagebox, ttk

import customtkinter as ctk
from tkcalendar import Calendar

from distribuidora.services.event_service import EventService
from distribuidora.ui.input_masks import attach_date_mask, attach_time_mask
from distribuidora.ui.logo import create_logo_label
from distribuidora.ui.theme import COLORS
from distribuidora.ui.widgets import make_section_title, make_treeview
from distribuidora.utils.dates import BR_DATE_FMT, parse_br_datetime, parse_iso_datetime
from .base_view import BaseView


class ManualEventDialog(ctk.CTkToplevel):
    def __init__(self, parent, event_service: EventService, selected_date: datetime, on_success, event: dict | None = None) -> None:
        super().__init__(parent)
        self.event_service = event_service
        self.selected_date = selected_date
        self.on_success = on_success
        self.event = event

        self.title("Evento Manual")
        self.geometry("500x360")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        wrapper = ctk.CTkFrame(self, fg_color=COLORS["main_bg"])
        wrapper.pack(fill="both", expand=True, padx=12, pady=12)

        self.title_entry = ctk.CTkEntry(wrapper, placeholder_text="Titulo do evento")
        self.title_entry.pack(fill="x", pady=(6, 4))

        self.description_text = ctk.CTkTextbox(wrapper, height=110)
        self.description_text.pack(fill="x", pady=4)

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
            command=self.destroy,
            fg_color="#9AA79E",
            hover_color="#879288",
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))

        ctk.CTkButton(
            buttons,
            text="Salvar",
            command=self._save,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_dark"],
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0))

        self._prefill()

    def _prefill(self) -> None:
        if self.event:
            self.title_entry.insert(0, self.event.get("title") or "")
            if self.event.get("description"):
                self.description_text.insert("1.0", self.event.get("description"))

            event_dt = parse_iso_datetime(self.event.get("event_datetime"))
            if event_dt:
                self.date_entry.insert(0, event_dt.strftime(BR_DATE_FMT))
                self.time_entry.insert(0, event_dt.strftime("%H:%M"))
                return

        self.date_entry.insert(0, self.selected_date.strftime(BR_DATE_FMT))

    def _save(self) -> None:
        title = self.title_entry.get()
        description = self.description_text.get("1.0", "end").strip()

        try:
            event_dt = parse_br_datetime(self.date_entry.get(), self.time_entry.get())
            if self.event:
                self.event_service.update_manual_event(
                    event_id=int(self.event["id"]),
                    title=title,
                    description=description,
                    event_datetime=event_dt,
                )
            else:
                self.event_service.create_manual_event(
                    title=title,
                    description=description,
                    event_datetime=event_dt,
                )
        except Exception as exc:
            messagebox.showerror("Erro", str(exc), parent=self)
            return

        self.on_success()
        self.destroy()


class CalendarView(BaseView):
    def __init__(self, parent, event_service: EventService, global_refresh_callback) -> None:
        super().__init__(parent, fg_color=COLORS["main_bg"])
        self.event_service = event_service
        self.global_refresh_callback = global_refresh_callback

        self.grid_columnconfigure((0, 1), weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, columnspan=2, sticky="ew", padx=20, pady=(20, 10))
        header.grid_columnconfigure(0, weight=1)

        make_section_title(header, "Calendario Interativo e Eventos").grid(row=0, column=0, sticky="w")
        create_logo_label(header, width_limit=90).grid(row=0, column=1, padx=(8, 8), sticky="e")

        ctk.CTkButton(
            header,
            text="Atualizar",
            command=self.refresh_data,
            fg_color="#9AA79E",
            hover_color="#879288",
            width=100,
        ).grid(row=0, column=2, sticky="e")

        left = ctk.CTkFrame(self, fg_color=COLORS["card"], corner_radius=12)
        left.grid(row=1, column=0, sticky="nsew", padx=(20, 8), pady=(0, 20))

        calendar_host = ctk.CTkFrame(left, fg_color="transparent")
        calendar_host.pack(fill="both", expand=True, padx=10, pady=10)

        self.calendar = Calendar(
            calendar_host,
            selectmode="day",
            date_pattern="dd/mm/y",
            firstweekday="monday",
            locale="pt_BR",
        )
        self.calendar.pack(fill="both", expand=True)
        self.calendar.bind("<<CalendarSelected>>", lambda _: self.refresh_events_for_selected_date())

        right = ctk.CTkFrame(self, fg_color=COLORS["card"], corner_radius=12)
        right.grid(row=1, column=1, sticky="nsew", padx=(8, 20), pady=(0, 20))
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)
        right.grid_rowconfigure(3, weight=1)

        self.day_label = ctk.CTkLabel(right, text="Eventos do dia", font=("Segoe UI", 14, "bold"), anchor="w")
        self.day_label.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 6))

        self.tree = make_treeview(
            right,
            columns=["id", "hora", "titulo", "origem"],
            headings=["ID", "Hora", "Titulo", "Origem"],
            widths=[55, 90, 280, 110],
        )
        self.tree.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 8))

        day_scroll = ttk.Scrollbar(right, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=day_scroll.set)
        day_scroll.grid(row=1, column=1, sticky="ns", pady=(0, 8))

        ctk.CTkLabel(
            right,
            text="Proximos eventos (ordenados)",
            anchor="w",
            font=("Segoe UI", 12, "bold"),
        ).grid(row=2, column=0, sticky="ew", padx=10, pady=(4, 4))

        self.upcoming_tree = make_treeview(
            right,
            columns=["data", "hora", "titulo", "origem"],
            headings=["Data", "Hora", "Evento", "Origem"],
            widths=[100, 80, 250, 110],
        )
        self.upcoming_tree.grid(row=3, column=0, sticky="nsew", padx=10, pady=(0, 10))

        upcoming_scroll = ttk.Scrollbar(right, orient="vertical", command=self.upcoming_tree.yview)
        self.upcoming_tree.configure(yscroll=upcoming_scroll.set)
        upcoming_scroll.grid(row=3, column=1, sticky="ns", pady=(0, 10))

        actions = ctk.CTkFrame(right, fg_color="transparent")
        actions.grid(row=4, column=0, sticky="ew", padx=10, pady=(0, 10))
        actions.grid_columnconfigure((0, 1, 2, 3), weight=1)

        ctk.CTkButton(
            actions,
            text="Novo Evento",
            command=self.create_event,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_dark"],
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))

        ctk.CTkButton(
            actions,
            text="Editar",
            command=self.edit_event,
            fg_color="#3A6B4F",
            hover_color="#2D553F",
        ).grid(row=0, column=1, sticky="ew", padx=6)

        ctk.CTkButton(
            actions,
            text="Excluir",
            command=self.delete_event,
            fg_color="#3A6B4F",
            hover_color="#2D553F",
        ).grid(row=0, column=2, sticky="ew", padx=6)

        ctk.CTkButton(
            actions,
            text="Excluir Todos",
            command=self.delete_all_events,
            fg_color=COLORS["danger"],
            hover_color="#8F1F18",
        ).grid(row=0, column=3, sticky="ew", padx=(6, 0))

        self._events_cache: dict[int, dict] = {}

    def on_show(self) -> None:
        self.refresh_data()

    def refresh_data(self) -> None:
        self.refresh_events_for_selected_date()
        self.refresh_upcoming_events()

    def _selected_datetime(self) -> datetime:
        selected_date = self.calendar.selection_get()
        return datetime.combine(selected_date, datetime.min.time())

    def refresh_events_for_selected_date(self) -> None:
        selected_dt = self._selected_datetime()
        self.day_label.configure(text=f"Eventos de {selected_dt.strftime(BR_DATE_FMT)}")

        for row in self.tree.get_children():
            self.tree.delete(row)

        self._events_cache.clear()
        events = self.event_service.list_day_events(selected_dt)

        for event in events:
            event_dt = parse_iso_datetime(event.get("event_datetime"))
            hour = event_dt.strftime("%H:%M") if event_dt else "--:--"
            source_label = {
                "manual": "Manual",
                "debt": "Divida",
                "order": "Encomenda",
                "bill": "Boleto",
                "scheduled_order": "Pedido",
            }.get(event.get("source"), event.get("source") or "-")

            self._events_cache[event["id"]] = event
            self.tree.insert(
                "",
                "end",
                values=(event["id"], hour, event.get("title") or "-", source_label),
            )

    def refresh_upcoming_events(self) -> None:
        for row in self.upcoming_tree.get_children():
            self.upcoming_tree.delete(row)

        upcoming = self.event_service.list_upcoming(days=30)
        for event in upcoming[:30]:
            event_dt = parse_iso_datetime(event.get("event_datetime"))
            if event_dt:
                date_txt = event_dt.strftime(BR_DATE_FMT)
                time_txt = event_dt.strftime("%H:%M")
            else:
                date_txt = "-"
                time_txt = "-"

            source_label = {
                "manual": "Manual",
                "debt": "Divida",
                "order": "Encomenda",
                "bill": "Boleto",
                "scheduled_order": "Pedido",
            }.get(event.get("source"), event.get("source") or "-")

            self.upcoming_tree.insert(
                "",
                "end",
                values=(date_txt, time_txt, event.get("title") or "-", source_label),
            )

    def _selected_event(self) -> dict | None:
        selected = self.tree.selection()
        if not selected:
            return None

        values = self.tree.item(selected[0], "values")
        if not values:
            return None

        event_id = int(values[0])
        return self._events_cache.get(event_id)

    def create_event(self) -> None:
        ManualEventDialog(
            self,
            self.event_service,
            selected_date=self._selected_datetime(),
            on_success=self._on_data_changed,
        )

    def edit_event(self) -> None:
        event = self._selected_event()
        if not event:
            messagebox.showwarning("Selecao", "Selecione um evento.")
            return
        if event.get("source") != "manual":
            messagebox.showwarning("Edicao", "A edicao individual e permitida apenas para eventos manuais.")
            return

        ManualEventDialog(
            self,
            self.event_service,
            selected_date=self._selected_datetime(),
            on_success=self._on_data_changed,
            event=event,
        )

    def delete_event(self) -> None:
        event = self._selected_event()
        if not event:
            messagebox.showwarning("Selecao", "Selecione um evento.")
            return
        if event.get("source") != "manual":
            messagebox.showwarning("Exclusao", "A exclusao individual e permitida apenas para eventos manuais.")
            return

        if not messagebox.askyesno("Confirmacao", "Excluir este evento?"):
            return

        self.event_service.delete_manual_event(int(event["id"]))
        self._on_data_changed()

    def delete_all_events(self) -> None:
        if not messagebox.askyesno("Confirmacao", "Deseja excluir TODOS os eventos?"):
            return

        self.event_service.delete_all_events()
        self._on_data_changed()

    def _on_data_changed(self) -> None:
        self.refresh_data()
        self.global_refresh_callback()
