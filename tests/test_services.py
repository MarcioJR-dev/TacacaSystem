from __future__ import annotations

import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

from distribuidora.config import AppPaths
from distribuidora.database import Database
from distribuidora.repositories.bill_repository import BillRepository
from distribuidora.repositories.checklist_repository import ChecklistRepository
from distribuidora.repositories.customer_repository import CustomerRepository
from distribuidora.repositories.debt_repository import DebtRepository
from distribuidora.repositories.event_repository import EventRepository
from distribuidora.repositories.order_repository import SupplierOrderRepository
from distribuidora.repositories.scheduled_order_repository import ScheduledOrderRepository
from distribuidora.repositories.shopping_repository import ShoppingRepository
from distribuidora.services import bill_service as bill_service_module
from distribuidora.services import shopping_service as shopping_service_module
from distribuidora.services.bill_service import BillService
from distribuidora.services.checklist_service import ChecklistService
from distribuidora.services.dashboard_service import DashboardService
from distribuidora.services.debt_service import DebtService
from distribuidora.services.event_service import EventService
from distribuidora.services.order_service import OrderService
from distribuidora.services.scheduled_order_service import ScheduledOrderService
from distribuidora.services.shopping_service import ShoppingService
from distribuidora.utils.dates import BR_DATE_FMT, day_key, next_day, now_local


class ServiceFlowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        root = Path(self.temp_dir.name)
        data_dir = root / "data"
        attachments_dir = data_dir / "attachments"
        exports_dir = root / "exports"

        data_dir.mkdir(parents=True, exist_ok=True)
        attachments_dir.mkdir(parents=True, exist_ok=True)
        exports_dir.mkdir(parents=True, exist_ok=True)

        self.paths = AppPaths(
            base_dir=root,
            data_dir=data_dir,
            attachments_dir=attachments_dir,
            exports_dir=exports_dir,
            database_path=data_dir / "app.db",
        )

        bill_service_module.APP_PATHS = self.paths
        shopping_service_module.APP_PATHS = self.paths

        self.database = Database(str(self.paths.database_path))
        self.database.initialize()

        customer_repo = CustomerRepository(self.database)
        debt_repo = DebtRepository(self.database)
        scheduled_order_repo = ScheduledOrderRepository(self.database)
        order_repo = SupplierOrderRepository(self.database)
        bill_repo = BillRepository(self.database)
        event_repo = EventRepository(self.database)
        checklist_repo = ChecklistRepository(self.database)
        shopping_repo = ShoppingRepository(self.database)

        self.event_service = EventService(event_repo)
        self.debt_service = DebtService(customer_repo, debt_repo, self.event_service)
        self.scheduled_order_service = ScheduledOrderService(customer_repo, scheduled_order_repo, self.event_service)
        self.order_service = OrderService(order_repo, self.event_service)
        self.bill_service = BillService(bill_repo, self.event_service)
        self.checklist_service = ChecklistService(checklist_repo)
        self.shopping_service = ShoppingService(shopping_repo)
        self.dashboard_service = DashboardService(scheduled_order_repo, order_repo, bill_repo, event_repo)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_create_and_pay_debt(self) -> None:
        due = now_local() + timedelta(days=2)
        self.debt_service.create_debt(
            selected_customer_id=None,
            new_customer_name="Cliente Teste",
            new_customer_address="Rua 1",
            new_customer_phone="9999",
            description="Pedido A",
            amount_text="120,50",
            due_date_text=due.strftime(BR_DATE_FMT),
            due_time_text=due.strftime("%H:%M"),
        )

        debts = self.debt_service.list_debts()
        self.assertEqual(len(debts), 1)
        self.assertEqual(debts[0]["status"], "pending")

        self.debt_service.mark_paid(int(debts[0]["id"]))
        debts = self.debt_service.list_debts()
        self.assertEqual(debts[0]["status"], "paid")

    def test_debt_edit_and_delete(self) -> None:
        due = now_local() + timedelta(days=2)
        debt_id = self.debt_service.create_debt(
            selected_customer_id=None,
            new_customer_name="Cliente Y",
            new_customer_address="",
            new_customer_phone="",
            description="Pedido original",
            amount_text="10,00",
            due_date_text=due.strftime(BR_DATE_FMT),
            due_time_text=due.strftime("%H:%M"),
        )

        new_due = now_local() + timedelta(days=4)
        self.debt_service.update_debt(
            debt_id=debt_id,
            selected_customer_id=None,
            new_customer_name="Cliente Y",
            new_customer_address="",
            new_customer_phone="",
            description="Pedido editado",
            amount_text="15,00",
            due_date_text=new_due.strftime(BR_DATE_FMT),
            due_time_text=new_due.strftime("%H:%M"),
        )
        debt = self.debt_service.get_debt(debt_id)
        self.assertIn("editado", debt["description"])

        self.debt_service.delete_debt(debt_id)
        self.assertIsNone(self.debt_service.get_debt(debt_id))

    def test_order_updates_dashboard_and_events(self) -> None:
        due = now_local() + timedelta(days=1)
        self.order_service.create_order(
            supplier_name="Fornecedor X",
            description="Nova remessa",
            date_text=due.strftime(BR_DATE_FMT),
            time_text=due.strftime("%H:%M"),
        )

        dashboard = self.dashboard_service.get_dashboard_data(window_days=7)
        self.assertEqual(dashboard["counts"]["orders"], 1)
        self.assertEqual(len(dashboard["orders"]), 1)

        upcoming_events = self.event_service.list_upcoming(days=7)
        self.assertEqual(len(upcoming_events), 1)
        self.assertEqual(upcoming_events[0]["source"], "order")

    def test_scheduled_order_updates_dashboard_and_events(self) -> None:
        due = now_local() + timedelta(days=1)
        self.scheduled_order_service.create_order(
            selected_customer_id=None,
            new_customer_name="Cliente Agendado",
            new_customer_address="",
            new_customer_phone="",
            description="Pedido de tacaca\nSem pimenta",
            date_text=due.strftime(BR_DATE_FMT),
            time_text=due.strftime("%H:%M"),
        )

        dashboard = self.dashboard_service.get_dashboard_data(window_days=7)
        self.assertEqual(dashboard["counts"]["scheduled_orders"], 1)
        self.assertEqual(len(dashboard["scheduled_orders"]), 1)

        upcoming_events = self.event_service.list_upcoming(days=7)
        self.assertEqual(len(upcoming_events), 1)
        self.assertEqual(upcoming_events[0]["source"], "scheduled_order")

    def test_order_edit_and_delete(self) -> None:
        due = now_local() + timedelta(days=1)
        order_id = self.order_service.create_order(
            supplier_name="Fornecedor A",
            description="Entrega 1",
            date_text=due.strftime(BR_DATE_FMT),
            time_text=due.strftime("%H:%M"),
        )
        self.order_service.update_order(
            order_id=order_id,
            supplier_name="Fornecedor B",
            description="Entrega 2",
            date_text=due.strftime(BR_DATE_FMT),
            time_text=due.strftime("%H:%M"),
        )
        order = self.order_service.get_order(order_id)
        self.assertEqual(order["supplier_name"], "Fornecedor B")

        self.order_service.delete_order(order_id)
        self.assertIsNone(self.order_service.get_order(order_id))

    def test_bill_pdf_copy_and_payment(self) -> None:
        due = now_local() + timedelta(days=3)
        pdf_file = Path(self.temp_dir.name) / "boleto.pdf"
        pdf_file.write_bytes(b"%PDF-1.4 test")

        bill_id = self.bill_service.create_bill(
            title="Boleto Energia",
            amount_text="95,00",
            date_text=due.strftime(BR_DATE_FMT),
            time_text=due.strftime("%H:%M"),
            pdf_source_path=str(pdf_file),
        )

        stored_path = self.bill_service.get_pdf_path(bill_id)
        self.assertIsNotNone(stored_path)
        self.assertTrue(Path(stored_path).exists())

        self.bill_service.mark_paid(bill_id)
        bill_rows = self.bill_service.list_bills()
        self.assertEqual(bill_rows[0]["status"], "paid")

    def test_bill_edit_and_delete(self) -> None:
        due = now_local() + timedelta(days=3)
        bill_id = self.bill_service.create_bill(
            title="Boleto A",
            amount_text="55,00",
            date_text=due.strftime(BR_DATE_FMT),
            time_text=due.strftime("%H:%M"),
            pdf_source_path=None,
        )
        self.bill_service.update_bill(
            bill_id=bill_id,
            title="Boleto B",
            amount_text="66,00",
            date_text=due.strftime(BR_DATE_FMT),
            time_text=due.strftime("%H:%M"),
            pdf_source_path=None,
        )
        bill = self.bill_service.get_bill(bill_id)
        self.assertEqual(bill["title"], "Boleto B")

        self.bill_service.delete_bill(bill_id)
        self.assertIsNone(self.bill_service.get_bill(bill_id))

    def test_checklist_finalize_registers_pending_and_creates_next_cycle(self) -> None:
        self.checklist_service.add_template("daily", "Conferir caixa")
        self.checklist_service.add_template("daily", "Separar pedidos")

        state = self.checklist_service.get_current_cycle("daily")
        first_item_id = int(state["items"][0]["id"])
        self.checklist_service.toggle_item(first_item_id, True)

        result = self.checklist_service.finalize_current_cycle("daily")
        self.assertIn("Separar pedidos", result["pending_summary"])

        history = self.checklist_service.list_history("daily", limit=1)
        self.assertTrue(history)
        self.assertIn("Separar pedidos", history[0]["pending_summary"])

        from distribuidora.repositories.checklist_repository import ChecklistRepository

        repo = ChecklistRepository(self.database)
        next_cycle = repo.get_cycle("daily", day_key(next_day()))
        self.assertIsNotNone(next_cycle)

    def test_checklist_template_can_be_deleted_after_use(self) -> None:
        template_id = self.checklist_service.add_template("weekly", "Conferir estoque")
        _ = self.checklist_service.get_current_cycle("weekly")
        self.checklist_service.delete_template(template_id)
        templates = self.checklist_service.list_templates("weekly")
        self.assertEqual(len(templates), 0)

    def test_checklist_cycle_item_can_be_removed_after_generation(self) -> None:
        self.checklist_service.add_template("daily", "Separar rota")
        self.checklist_service.add_template("daily", "Conferir troco")
        state = self.checklist_service.get_current_cycle("daily")
        self.assertEqual(len(state["items"]), 2)

        target_id = int(state["items"][0]["id"])
        self.checklist_service.remove_cycle_item(target_id)

        state = self.checklist_service.get_current_cycle("daily")
        self.assertEqual(len(state["items"]), 1)

    def test_checklist_adhoc_item_flow(self) -> None:
        self.checklist_service.add_adhoc_item("Levar recibo para cliente X")
        state = self.checklist_service.get_current_cycle("adhoc")
        self.assertEqual(len(state["items"]), 1)
        self.assertEqual(state["items"][0]["title"], "Levar recibo para cliente X")

    def test_shopping_run_generates_txt_with_checked_items_only(self) -> None:
        template_id = self.shopping_service.create_template("Descartaveis")
        self.shopping_service.add_template_item(template_id, "Copo 300ml")
        self.shopping_service.add_template_item(template_id, "Guardanapo")

        run_id = self.shopping_service.create_run_from_template(template_id)
        run = self.shopping_service.get_open_run(template_id)
        self.assertIsNotNone(run)

        first_item = run["items"][0]
        second_item = run["items"][1]

        self.shopping_service.toggle_run_item(first_item["id"], True)
        self.shopping_service.toggle_run_item(second_item["id"], False)

        export_path = self.shopping_service.finalize_run(run_id)
        content = Path(export_path).read_text(encoding="utf-8")

        self.assertIn("Copo 300ml", content)
        self.assertNotIn("Guardanapo", content)

    def test_shopping_template_and_item_edit_and_delete(self) -> None:
        template_id = self.shopping_service.create_template("Descartaveis")
        item_id = self.shopping_service.add_template_item(template_id, "Saco")
        self.shopping_service.update_template(template_id, "Descartaveis Loja")
        self.shopping_service.update_template_item(item_id, "Saco 50L")

        templates = self.shopping_service.list_templates()
        self.assertEqual(templates[0]["name"], "Descartaveis Loja")
        items = self.shopping_service.list_template_items(template_id)
        self.assertEqual(items[0]["name"], "Saco 50L")

        self.shopping_service.delete_template(template_id)
        templates = self.shopping_service.list_templates()
        self.assertEqual(len(templates), 0)

    def test_manual_event_crud(self) -> None:
        dt = now_local() + timedelta(hours=2)
        event_id = self.event_service.create_manual_event(
            title="Evento Manual",
            description="Teste",
            event_datetime=dt,
        )

        events = self.event_service.list_day_events(dt)
        self.assertTrue(any(event["id"] == event_id for event in events))

        self.event_service.update_manual_event(
            event_id=event_id,
            title="Evento Editado",
            description="Atualizado",
            event_datetime=dt,
        )

        events = self.event_service.list_day_events(dt)
        self.assertTrue(any(event["title"] == "Evento Editado" for event in events))

        self.event_service.delete_manual_event(event_id)
        events = self.event_service.list_day_events(dt)
        self.assertFalse(any(event["id"] == event_id for event in events))

    def test_delete_all_events(self) -> None:
        dt = now_local() + timedelta(hours=3)
        self.event_service.create_manual_event(
            title="Evento 1",
            description=None,
            event_datetime=dt,
        )
        self.event_service.create_manual_event(
            title="Evento 2",
            description=None,
            event_datetime=dt,
        )

        self.assertGreaterEqual(len(self.event_service.list_day_events(dt)), 2)
        self.event_service.delete_all_events()
        self.assertEqual(len(self.event_service.list_day_events(dt)), 0)


if __name__ == "__main__":
    unittest.main()
