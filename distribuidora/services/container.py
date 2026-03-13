from __future__ import annotations

from dataclasses import dataclass

from distribuidora.database import Database
from distribuidora.repositories.bill_repository import BillRepository
from distribuidora.repositories.checklist_repository import ChecklistRepository
from distribuidora.repositories.customer_repository import CustomerRepository
from distribuidora.repositories.debt_repository import DebtRepository
from distribuidora.repositories.event_repository import EventRepository
from distribuidora.repositories.order_repository import SupplierOrderRepository
from distribuidora.repositories.scheduled_order_repository import ScheduledOrderRepository
from distribuidora.repositories.shopping_repository import ShoppingRepository
from distribuidora.services.bill_service import BillService
from distribuidora.services.checklist_service import ChecklistService
from distribuidora.services.dashboard_service import DashboardService
from distribuidora.services.debt_service import DebtService
from distribuidora.services.event_service import EventService
from distribuidora.services.order_service import OrderService
from distribuidora.services.scheduled_order_service import ScheduledOrderService
from distribuidora.services.shopping_service import ShoppingService


@dataclass
class ServiceContainer:
    database: Database
    debt_service: DebtService
    scheduled_order_service: ScheduledOrderService
    order_service: OrderService
    bill_service: BillService
    event_service: EventService
    checklist_service: ChecklistService
    shopping_service: ShoppingService
    dashboard_service: DashboardService



def build_services() -> ServiceContainer:
    database = Database()
    database.initialize()

    customer_repository = CustomerRepository(database)
    debt_repository = DebtRepository(database)
    scheduled_order_repository = ScheduledOrderRepository(database)
    order_repository = SupplierOrderRepository(database)
    bill_repository = BillRepository(database)
    event_repository = EventRepository(database)
    checklist_repository = ChecklistRepository(database)
    shopping_repository = ShoppingRepository(database)

    event_service = EventService(event_repository)

    debt_service = DebtService(customer_repository, debt_repository, event_service)
    scheduled_order_service = ScheduledOrderService(customer_repository, scheduled_order_repository, event_service)
    order_service = OrderService(order_repository, event_service)
    bill_service = BillService(bill_repository, event_service)
    checklist_service = ChecklistService(checklist_repository)
    shopping_service = ShoppingService(shopping_repository)
    dashboard_service = DashboardService(
        scheduled_order_repository=scheduled_order_repository,
        order_repository=order_repository,
        bill_repository=bill_repository,
        event_repository=event_repository,
    )

    return ServiceContainer(
        database=database,
        debt_service=debt_service,
        scheduled_order_service=scheduled_order_service,
        order_service=order_service,
        bill_service=bill_service,
        event_service=event_service,
        checklist_service=checklist_service,
        shopping_service=shopping_service,
        dashboard_service=dashboard_service,
    )
