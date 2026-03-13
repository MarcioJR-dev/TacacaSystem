from __future__ import annotations

from datetime import timedelta

from distribuidora.repositories.bill_repository import BillRepository
from distribuidora.repositories.event_repository import EventRepository
from distribuidora.repositories.order_repository import SupplierOrderRepository
from distribuidora.repositories.scheduled_order_repository import ScheduledOrderRepository
from distribuidora.utils.dates import now_local, to_iso_datetime


class DashboardService:
    def __init__(
        self,
        scheduled_order_repository: ScheduledOrderRepository,
        order_repository: SupplierOrderRepository,
        bill_repository: BillRepository,
        event_repository: EventRepository,
    ) -> None:
        self.scheduled_order_repository = scheduled_order_repository
        self.order_repository = order_repository
        self.bill_repository = bill_repository
        self.event_repository = event_repository

    def get_dashboard_data(self, window_days: int = 7) -> dict:
        now = now_local()
        end = now + timedelta(days=window_days)

        scheduled_orders = self.scheduled_order_repository.list_pending_until(to_iso_datetime(end))
        orders = self.order_repository.list_pending_until(to_iso_datetime(end))
        bills = self.bill_repository.list_pending_until(to_iso_datetime(end))
        events = self.event_repository.list_next(to_iso_datetime(end))

        return {
            "window_days": window_days,
            "counts": {
                "scheduled_orders": self.scheduled_order_repository.count_pending(),
                "orders": self.order_repository.count_pending(),
                "bills": self.bill_repository.count_pending(),
                "events": len(events),
            },
            "scheduled_orders": scheduled_orders,
            "orders": orders,
            "bills": bills,
            "events": events,
            "now_iso": to_iso_datetime(now),
        }
