import flet as ft
from supabase import create_client, Client
from datetime import datetime
import socket  # 🛡️ BULLETPROOF FIX: The Industrial Raw Printing Protocol

# --- SUPABASE CONNECTION ---
SUPABASE_URL = "https://uhvbgdlbbybbrsktsnuq.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InVodmJnZGxiYnliYnJza3RzbnVxIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NzE2MDc0MzEsImV4cCI6MjA4NzE4MzQzMX0.hxh0_LNTdsI8BNggpDyFvtJCs068rCLYYqqM2mROXOc"

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# --- SECURITY CREDENTIALS ---
ADMIN_USER = "nabil"
ADMIN_PASS = "admin123"

def main(page: ft.Page):
    page.title = "MFC Admin Dashboard"
    page.theme_mode = ft.ThemeMode.DARK 
    page.padding = 10
    page.scroll = False # Main page is locked, internal containers will scroll
    
    header = ft.Container(content=ft.Text("Admin Vault", size=24, weight=ft.FontWeight.BOLD, color="blue400"), padding=ft.padding.only(bottom=10))

    # ==========================================
    # --- ORDER DETAILS POPUP LOGIC ---
    # ==========================================
    order_details_list = ft.ListView(expand=True, spacing=10, height=250)
    def close_details(e): items_dialog.open = False; page.update()
    close_btn = ft.Container(content=ft.Text("Close", color="blue400", weight=ft.FontWeight.BOLD), padding=10, ink=True, on_click=close_details, border_radius=5)
    items_dialog = ft.AlertDialog(title=ft.Text("Order Details", weight=ft.FontWeight.BOLD), content=order_details_list, actions=[close_btn])
    page.overlay.append(items_dialog)

    def view_order_details(e):
        order_id = e.control.data
        items_dialog.title.value = f"Items for Order #{order_id}"
        order_details_list.controls.clear()
        try:
            res = supabase.table("order_items").select("*").eq("order_id", order_id).execute()
            for item in res.data: order_details_list.controls.append(ft.Text(f"• {item['item_name']} - ৳{item['price']}", size=16))
            if not res.data: order_details_list.controls.append(ft.Text("No items found.", color="red400"))
        except: pass
        items_dialog.open = True; page.update()

    # ==========================================
    # --- TAB 1: LIVE PULSE LOGIC & UI ---
    # ==========================================
    orders_list_ui = ft.ListView(expand=True, spacing=10)
    
    def load_orders(e=None):
        try:
            response = supabase.table("orders").select("*").order("id", desc=True).limit(50).execute()
            orders_list_ui.controls.clear()
            for o in response.data:
                lvl, blk, shp = o.get("level") or "", o.get("block") or "", o.get("shop_no") or ""
                location = "Walk-in" if (not lvl and not blk and (not shp or shp == "EMPTY")) else f"{lvl} {blk} Shop {shp}".strip()
                payment_type, is_collected = o.get("payment_method"), o.get("is_collected")
                
                if payment_type == "CASH": status, status_color = "Paid (Cash)", "green400"
                elif is_collected: status, status_color = "Due Collected", "green400"
                else: status, status_color = "Pending Due", "orange400"

                card = ft.Container(
                    content=ft.Column([
                        ft.Row([
                            ft.Text(f"#{o.get('id')} - {location}", weight=ft.FontWeight.BOLD, size=16),
                            ft.Text(f"৳{o.get('total_amount')}", weight=ft.FontWeight.BOLD, size=18, color="blue400")
                        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                        ft.Row([
                            ft.Text(payment_type, size=14, color="grey500"),
                            ft.Text(status, color=status_color, weight=ft.FontWeight.BOLD, size=14)
                        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                        ft.Container(height=5),
                        ft.Container(content=ft.Text("View Items", color="white", size=12, weight=ft.FontWeight.BOLD), bgcolor="grey800", padding=8, border_radius=5, alignment=ft.Alignment.CENTER, ink=True, data=o.get('id'), on_click=view_order_details)
                    ]), bgcolor="grey900", padding=15, border_radius=10, border=ft.border.all(1, "grey800")
                )
                orders_list_ui.controls.append(card)
            page.update()
        except: pass

    refresh_orders_btn = ft.Container(content=ft.Text("Refresh", color="white", weight=ft.FontWeight.BOLD), bgcolor="blue600", padding=10, border_radius=8, ink=True, on_click=load_orders)
    live_pulse_content = ft.Column([ft.Row([ft.Text("Live Feed", size=24, weight=ft.FontWeight.BOLD), refresh_orders_btn], alignment=ft.MainAxisAlignment.SPACE_BETWEEN), ft.Divider(color="grey800"), orders_list_ui], expand=True, visible=True)

    # ==========================================
    # --- TAB 2: MENU MANAGER LOGIC & UI ---
    # ==========================================
    current_product_id_for_variants = None
    variant_list_ui = ft.ListView(expand=True, spacing=5, height=150)
    new_var_name = ft.TextField(label="Variant Name", expand=True)
    new_var_price = ft.TextField(label="Price (৳)", width=100, keyboard_type=ft.KeyboardType.NUMBER)

    def load_variants_for_dialog(product_id):
        variant_list_ui.controls.clear()
        try:
            res = supabase.table("product_variants").select("*").eq("product_id", product_id).execute()
            for v in res.data: variant_list_ui.controls.append(ft.Text(f"• {v['variant_name']} - ৳{v['price']}"))
        except: pass
        page.update()

    def save_new_variant(e):
        if not new_var_name.value or not new_var_price.value: return
        supabase.table("product_variants").insert({"product_id": current_product_id_for_variants, "variant_name": new_var_name.value, "price": int(new_var_price.value)}).execute()
        new_var_name.value = ""; new_var_price.value = ""; load_variants_for_dialog(current_product_id_for_variants)

    add_var_btn = ft.Container(content=ft.Text("Add", color="white", weight=ft.FontWeight.BOLD), bgcolor="green600", padding=10, border_radius=5, ink=True, on_click=save_new_variant, alignment=ft.Alignment.CENTER)
    def close_variant_dialog(e): variant_dialog.open = False; page.update()
    close_var_btn = ft.Container(content=ft.Text("Done", color="blue400", weight=ft.FontWeight.BOLD), padding=10, ink=True, on_click=close_variant_dialog, border_radius=5)
    variant_dialog = ft.AlertDialog(title=ft.Text("Manage Variants", weight=ft.FontWeight.BOLD), content=ft.Column([ft.Text("Current Variants:", weight=ft.FontWeight.BOLD), ft.Container(content=variant_list_ui, border=ft.border.all(1, "grey800"), border_radius=5, padding=10), ft.Row([new_var_name, new_var_price]), add_var_btn], tight=True), actions=[close_var_btn])
    page.overlay.append(variant_dialog)

    def open_variant_manager(e):
        nonlocal current_product_id_for_variants
        current_product_id_for_variants = e.control.data['id']
        variant_dialog.title.value = f"Variants for: {e.control.data['name']}"
        load_variants_for_dialog(e.control.data['id']); variant_dialog.open = True; page.update()

    new_prod_name = ft.TextField(label="Product Name")
    new_prod_price = ft.TextField(label="Base Price", keyboard_type=ft.KeyboardType.NUMBER)
    new_prod_color = ft.Dropdown(label="Color", options=[ft.dropdown.Option("red400"), ft.dropdown.Option("blue400"), ft.dropdown.Option("green400"), ft.dropdown.Option("yellow600"), ft.dropdown.Option("orange400"), ft.dropdown.Option("brown400"), ft.dropdown.Option("pink400"), ft.dropdown.Option("purple400")])
    menu_list_ui = ft.ListView(expand=True, spacing=10)

    def load_menu():
        try:
            res = supabase.table("products").select("*").order("id").execute()
            menu_list_ui.controls.clear()
            for p in res.data: 
                card = ft.Container(
                    content=ft.Row([
                        ft.Column([ft.Text(p.get("name"), weight=ft.FontWeight.BOLD, size=16), ft.Text(f"Base: ৳{p.get('base_price')}", color="grey500")]),
                        ft.Container(content=ft.Text("⚙️ Variants", color="white", size=12), bgcolor="blue600", padding=8, border_radius=5, ink=True, data=p, on_click=open_variant_manager)
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    bgcolor="grey900", padding=15, border_radius=10, border=ft.border.all(1, p.get("color_theme", "grey800"))
                )
                menu_list_ui.controls.append(card)
            page.update()
        except: pass

    def save_new_product(e):
        if not new_prod_name.value or not new_prod_price.value or not new_prod_color.value: return
        supabase.table("products").insert({"name": new_prod_name.value, "base_price": int(new_prod_price.value), "color_theme": new_prod_color.value}).execute()
        new_prod_name.value = ""; new_prod_price.value = ""; new_prod_color.value = None; load_menu(); page.update()

    save_prod_btn = ft.Container(content=ft.Text("Save Product", color="white", weight=ft.FontWeight.BOLD), bgcolor="green600", padding=15, border_radius=8, ink=True, on_click=save_new_product, alignment=ft.Alignment.CENTER)
    
    menu_manager_content = ft.Column([
        ft.Text("Add New Item", size=20, weight=ft.FontWeight.BOLD), 
        ft.Row([new_prod_name, new_prod_price], expand=True), 
        new_prod_color, save_prod_btn, 
        ft.Divider(color="grey800"), 
        ft.Text("Live Menu", size=20, weight=ft.FontWeight.BOLD), 
        menu_list_ui
    ], expand=True, visible=False, scroll=ft.ScrollMode.ADAPTIVE)

    # ==========================================
    # --- TAB 3 & BLUETOOTH PRINT LOGIC ---
    # ==========================================
    receipt_text_ui = ft.Text(font_family="monospace", size=12, color="black")
    def close_receipt(e): receipt_dialog.open = False; page.update()
    
    # 🛡️ BULLETPROOF FIX: The Industrial Raw Socket Tunnel
    def send_to_printer(e):
        receipt_text = receipt_text_ui.value
        try:
            # Bypass Android's UI security entirely.
            # Open a raw TCP tunnel directly to RawBT's background port.
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(2.0)
            s.connect(('127.0.0.1', 9100))
            
            # Send the text + a few extra newlines to push the paper out
            full_print = receipt_text + "\n\n\n\n"
            s.sendall(full_print.encode('utf-8'))
            s.close()
            
            page.overlay.append(ft.SnackBar(ft.Text("✅ Printed via RAW Port 9100!"), bgcolor="green600", open=True))
        except Exception as ex:
            print(f"Socket Error: {ex}")
            page.overlay.append(ft.SnackBar(ft.Text("ERROR: Is LanShare 9100 ON in RawBT?"), bgcolor="red600", open=True))
            
        page.update()

    action_row = ft.Row([ft.Container(content=ft.Text("Close", color="grey700", weight=ft.FontWeight.BOLD), padding=10, ink=True, on_click=close_receipt), ft.Container(content=ft.Text("Print to Bluetooth", color="white", weight=ft.FontWeight.BOLD), bgcolor="blue600", padding=10, ink=True, on_click=send_to_printer, border_radius=5)], alignment=ft.MainAxisAlignment.END)
    receipt_dialog = ft.AlertDialog(content=ft.Container(content=receipt_text_ui, bgcolor="white", padding=15, border_radius=5, height=350), actions=[action_row])
    page.overlay.append(receipt_dialog)

    def generate_print_preview(e):
        data = e.control.data
        try:
            res = supabase.table("order_items").select("*").in_("order_id", data["order_ids"]).execute()
            date_str = datetime.now().strftime("%Y-%m-%d %H:%M")
            receipt =  "   MEDIA FOOD CORNER   \n======================\n"
            receipt += f"DATE: {date_str}\nLOC:  {data['location']}\nTYPE: {data['type']}\n----------------------\nQTY ITEM       PRICE\n----------------------\n"
            for item in res.data: receipt += f" 1x {item['item_name'][:10].ljust(10)} {str(item['price']).rjust(5)}\n"
            receipt += f"----------------------\nTOTAL:        Tk {data['total_amount']}\n======================\n"
            receipt_text_ui.value = receipt; receipt_dialog.open = True; page.update()
        except: pass

    # Partial Pay Logic
    pp_amount_input = ft.TextField(label="Amount Paid Now (৳)", keyboard_type=ft.KeyboardType.NUMBER)
    pp_current_data = None 
    def close_pp_dialog(e): pp_dialog.open = False; page.update()
    def confirm_partial_pay(e):
        if not pp_amount_input.value: return
        now_iso = datetime.now().isoformat()
        try:
            paid_now = int(pp_amount_input.value)
            total_due = pp_current_data["total_amount"]
            remaining = total_due - paid_now
            
            if remaining <= 0:
                supabase.table("orders").update({"is_collected": True, "collected_at": now_iso}).in_("id", pp_current_data["order_ids"]).execute()
                page.overlay.append(ft.SnackBar(ft.Text("Full amount paid! Bill Settled."), bgcolor="green600", open=True))
            else:
                last_order_id = pp_current_data["order_ids"][-1]
                res = supabase.table("orders").select("total_amount").eq("id", last_order_id).execute()
                last_total = res.data[0]["total_amount"]
                supabase.table("orders").update({"total_amount": last_total - remaining}).eq("id", last_order_id).execute()
                supabase.table("order_items").insert({"order_id": last_order_id, "item_name": "Unpaid (Rolled Over)", "price": -remaining}).execute()
                supabase.table("orders").update({"is_collected": True, "collected_at": now_iso}).in_("id", pp_current_data["order_ids"]).execute()
                
                new_order = {
                    "level": pp_current_data["raw_level"] if pp_current_data["raw_level"] else None,
                    "block": pp_current_data["raw_block"] if pp_current_data["raw_block"] else None,
                    "shop_no": pp_current_data["raw_shop"] if pp_current_data["raw_shop"] else "EMPTY",
                    "payment_method": pp_current_data["type"], "total_amount": remaining, "is_collected": False, "collected_at": None
                }
                res = supabase.table("orders").insert(new_order).execute()
                new_id = res.data[0]['id']
                supabase.table("order_items").insert({"order_id": new_id, "item_name": "Previous Due Balance", "price": remaining}).execute()
                page.overlay.append(ft.SnackBar(ft.Text(f"Partial paid! ৳{remaining} rolled over."), bgcolor="orange600", open=True))

            pp_dialog.open = False; pp_amount_input.value = ""
            load_dues(); load_khata(); load_orders(); load_analytics(); page.update()
        except: pass

    pp_dialog = ft.AlertDialog(title=ft.Text("Partial Payment", weight=ft.FontWeight.BOLD), content=ft.Column([pp_amount_input], tight=True), actions=[ft.Container(content=ft.Text("Cancel", color="grey500"), on_click=close_pp_dialog, ink=True, padding=10), ft.Container(content=ft.Text("Confirm", color="white", weight=ft.FontWeight.BOLD), bgcolor="orange600", padding=10, border_radius=5, ink=True, on_click=confirm_partial_pay)])
    page.overlay.append(pp_dialog)

    def open_partial_pay(e):
        nonlocal pp_current_data
        pp_current_data = e.control.data
        pp_dialog.title.value = f"Partial Pay: ৳{pp_current_data['total_amount']} Due"
        pp_dialog.open = True; page.update()

    dues_list_view = ft.ListView(expand=True, spacing=15)
    def mark_bill_as_paid(e):
        order_ids_to_update = e.control.data
        try:
            supabase.table("orders").update({"is_collected": True, "collected_at": datetime.now().isoformat()}).in_("id", order_ids_to_update).execute()
            page.overlay.append(ft.SnackBar(ft.Text("Bill Settled!"), bgcolor="green600", open=True))
            load_dues(); load_khata(); load_orders(); load_analytics()
        except: pass

    def load_dues(e=None):
        try:
            res = supabase.table("orders").select("*").eq("is_collected", False).neq("payment_method", "CASH").execute()
            dues_list_view.controls.clear()
            grouped_dues = {}

            for o in res.data:
                lvl, blk, shp = o.get("level") or "", o.get("block") or "", o.get("shop_no") or ""
                location = "Walk-in" if (not lvl and not blk and (not shp or shp == "EMPTY")) else f"{lvl} {blk} Shop {shp}".strip()
                pay_method = o.get("payment_method")
                group_key = f"{location}|{pay_method}"

                if group_key not in grouped_dues: 
                    grouped_dues[group_key] = {"location": location, "type": pay_method, "total_amount": 0, "order_ids": [], "raw_level": lvl, "raw_block": blk, "raw_shop": shp }
                grouped_dues[group_key]["total_amount"] += o.get("total_amount", 0)
                grouped_dues[group_key]["order_ids"].append(o.get("id"))

            if not grouped_dues: dues_list_view.controls.append(ft.Text("No pending dues! Excellent.", color="green400", size=16))
            
            for key, data in grouped_khata_due_logic.items():
                bill_color = "orange600" if data["type"] == "DUE (SHOP)" else "red500"
                bill_card = ft.Container(
                    border=ft.border.all(1, "grey700"), border_radius=10, padding=15, bgcolor="grey900",
                    content=ft.Column([
                        ft.Row([
                            ft.Text(data["location"], size=18, weight=ft.FontWeight.BOLD, color="white"),
                            ft.Text(f"৳{data['total_amount']}", size=20, weight=ft.FontWeight.BOLD, color="white"),
                        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                        ft.Text(data["type"], size=14, weight=ft.FontWeight.BOLD, color=bill_color),
                        ft.Container(height=10),
                        ft.Row([
                            ft.Container(content=ft.Text("Print", weight=ft.FontWeight.BOLD, color="white", size=12), bgcolor="blue600", padding=8, border_radius=5, ink=True, data=data, on_click=generate_print_preview, expand=1, alignment=ft.Alignment.CENTER),
                            ft.Container(width=5),
                            ft.Container(content=ft.Text("Partial", weight=ft.FontWeight.BOLD, color="white", size=12), bgcolor="orange600", padding=8, border_radius=5, ink=True, data=data, on_click=open_partial_pay, expand=1, alignment=ft.Alignment.CENTER),
                            ft.Container(width=5),
                            ft.Container(content=ft.Text("Full", weight=ft.FontWeight.BOLD, color="white", size=12), bgcolor="green600", padding=8, border_radius=5, ink=True, data=data["order_ids"], on_click=mark_bill_as_paid, expand=1, alignment=ft.Alignment.CENTER)
                        ])
                    ])
                )
                dues_list_view.controls.append(bill_card)
            page.update()
        except: pass

    grouped_khata_due_logic = {}
    def proxy_load_dues():
        nonlocal grouped_khata_due_logic
        try:
            res = supabase.table("orders").select("*").eq("is_collected", False).neq("payment_method", "CASH").execute()
            grouped_khata_due_logic.clear()
            for o in res.data:
                lvl, blk, shp = o.get("level") or "", o.get("block") or "", o.get("shop_no") or ""
                location = "Walk-in" if (not lvl and not blk and (not shp or shp == "EMPTY")) else f"{lvl} {blk} Shop {shp}".strip()
                group_key = f"{location}|{o.get('payment_method')}"
                if group_key not in grouped_khata_due_logic: grouped_khata_due_logic[group_key] = {"location": location, "type": o.get("payment_method"), "total_amount": 0, "order_ids": [], "raw_level": lvl, "raw_block": blk, "raw_shop": shp }
                grouped_khata_due_logic[group_key]["total_amount"] += o.get("total_amount", 0)
                grouped_khata_due_logic[group_key]["order_ids"].append(o.get("id"))
        except: pass

    refresh_dues_btn = ft.Container(content=ft.Text("Refresh", color="white", weight=ft.FontWeight.BOLD), bgcolor="blue600", padding=10, border_radius=8, ink=True, on_click=lambda e: (proxy_load_dues(), load_dues()))
    due_collection_content = ft.Column([ft.Row([ft.Text("Due Bills", size=24, weight=ft.FontWeight.BOLD), refresh_dues_btn], alignment=ft.MainAxisAlignment.SPACE_BETWEEN), ft.Divider(color="grey800"), dues_list_view], expand=True, visible=False)

    # ==========================================
    # --- TAB 4: KHATA (LEDGER) ---
    # ==========================================
    khata_list_ui = ft.ListView(expand=True, spacing=10)

    def load_khata(e=None):
        try:
            res = supabase.table("orders").select("*").eq("is_collected", True).neq("payment_method", "CASH").order("id", desc=True).limit(100).execute()
            khata_list_ui.controls.clear()
            grouped_khata = {}
            for o in res.data:
                lvl, blk, shp = o.get("level") or "", o.get("block") or "", o.get("shop_no") or ""
                location = "Walk-in" if (not lvl and not blk and (not shp or shp == "EMPTY")) else f"{lvl} {blk} Shop {shp}".strip()
                coll_at = o.get("collected_at")
                date_str = coll_at[:10] if coll_at else o.get("created_at")[:10]
                group_key = f"{date_str}|{location}|{o.get('payment_method')}"
                
                if group_key not in grouped_khata:
                    grouped_khata[group_key] = {"date": date_str, "location": location, "type": o.get("payment_method"), "total_settled": 0}
                grouped_khata[group_key]["total_settled"] += o.get("total_amount", 0)

            for key, data in grouped_khata.items():
                if data["total_settled"] > 0: 
                    card = ft.Container(
                        content=ft.Row([
                            ft.Column([ft.Text(data["location"], weight=ft.FontWeight.BOLD), ft.Text(data["date"], size=12, color="grey500")]),
                            ft.Text(f"+ ৳{data['total_settled']}", color="green400", weight=ft.FontWeight.BOLD, size=18)
                        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                        bgcolor="grey900", padding=15, border_radius=10, border=ft.border.all(1, "green900")
                    )
                    khata_list_ui.controls.append(card)
            page.update()
        except: pass

    refresh_khata_btn = ft.Container(content=ft.Text("Refresh", color="white", weight=ft.FontWeight.BOLD), bgcolor="blue600", padding=10, border_radius=8, ink=True, on_click=load_khata)
    khata_content = ft.Column([ft.Row([ft.Text("Settled Ledger", size=24, weight=ft.FontWeight.BOLD), refresh_khata_btn], alignment=ft.MainAxisAlignment.SPACE_BETWEEN), ft.Divider(color="grey800"), khata_list_ui], expand=True, visible=False)

    # ==========================================
    # --- TAB 5: ANALYTICS & PROFIT ---
    # ==========================================
    cash_drawer_text = ft.Text("৳0", size=24, weight=ft.FontWeight.BOLD, color="white")
    market_stuck_text = ft.Text("৳0", size=24, weight=ft.FontWeight.BOLD, color="white")
    gross_today_text = ft.Text("৳0", size=20, weight=ft.FontWeight.BOLD, color="white")
    gross_month_text = ft.Text("৳0", size=20, weight=ft.FontWeight.BOLD, color="white")

    def create_stat_card(title, value_control, bg_color):
        return ft.Container(content=ft.Column([ft.Text(title, size=12, weight=ft.FontWeight.BOLD, color="white70"), value_control], alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER), bgcolor=bg_color, border_radius=10, padding=15, expand=1, alignment=ft.Alignment.CENTER)

    def load_analytics(e=None):
        try:
            res = supabase.table("orders").select("*").execute()
            today_str = datetime.now().strftime("%Y-%m-%d")
            month_str = datetime.now().strftime("%Y-%m")
            cash_today = 0; stuck_total = 0; gross_today = 0; gross_month = 0
            
            for o in res.data:
                amt = o.get("total_amount", 0); is_coll = o.get("is_collected", False); pm = o.get("payment_method")
                created_date = o.get("created_at", "")[:10]; created_month = o.get("created_at", "")[:7]
                coll_at = o.get("collected_at"); collected_date = coll_at[:10] if coll_at else ""
                
                if not is_coll and pm != "CASH": stuck_total += amt
                if collected_date == today_str: cash_today += amt
                if created_date == today_str: gross_today += amt
                if created_month == month_str: gross_month += amt
                        
            cash_drawer_text.value = f"৳{cash_today}"
            market_stuck_text.value = f"৳{stuck_total}"
            gross_today_text.value = f"৳{gross_today}"
            gross_month_text.value = f"৳{gross_month}"
            page.update()
        except: pass

    cost_input = ft.TextField(label="Manual Cost (৳)", keyboard_type=ft.KeyboardType.NUMBER, expand=True)
    profit_text = ft.Text("Net: ৳0", size=20, weight=ft.FontWeight.BOLD, color="grey500")
    
    def calculate_profit(e):
        if not cost_input.value: return
        try:
            cost = int(cost_input.value); cash_in_drawer = int(cash_drawer_text.value.replace("৳", ""))
            net_profit = cash_in_drawer - cost
            profit_text.value = f"Net: ৳{net_profit}"
            profit_text.color = "green400" if net_profit >= 0 else "red400"
            page.update()
        except: pass

    calc_profit_btn = ft.Container(content=ft.Text("Calc", color="white", weight=ft.FontWeight.BOLD), bgcolor="blue600", padding=15, border_radius=5, ink=True, on_click=calculate_profit)
    profit_bar = ft.Container(content=ft.Column([ft.Text("End of Shift Calculator:", size=16, weight=ft.FontWeight.BOLD), ft.Row([cost_input, calc_profit_btn]), profit_text]), bgcolor="grey900", padding=15, border_radius=10)

    refresh_analytics_btn = ft.Container(content=ft.Text("Refresh", color="white", weight=ft.FontWeight.BOLD), bgcolor="blue600", padding=10, border_radius=8, ink=True, on_click=load_analytics)

    analytics_content = ft.Column([
        ft.Row([ft.Text("Analytics", size=24, weight=ft.FontWeight.BOLD), refresh_analytics_btn], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
        ft.Row([create_stat_card("DRAWER", cash_drawer_text, "green700"), create_stat_card("STUCK", market_stuck_text, "red700")]),
        profit_bar, ft.Divider(color="grey800"),
        ft.Row([create_stat_card("Gross Today", gross_today_text, "blue700"), create_stat_card("Gross Month", gross_month_text, "purple700")])
    ], expand=True, visible=False, scroll=ft.ScrollMode.ADAPTIVE)

    # ==========================================
    # --- CUSTOM BULLETPROOF NAVIGATION ---
    # ==========================================
    tabs_views = [live_pulse_content, menu_manager_content, due_collection_content, khata_content, analytics_content]
    content_area = ft.Column(tabs_views, expand=True)

    nav_buttons = []

    def on_nav_change(index):
        for i, view in enumerate(tabs_views):
            view.visible = (i == index)
        for i, btn in enumerate(nav_buttons):
            btn.content.controls[1].color = "blue400" if i == index else "grey500"
        page.update()

    def create_nav_btn(emoji, label, index):
        return ft.Container(
            content=ft.Column([
                ft.Text(emoji, size=24),
                ft.Text(label, size=11, color="blue400" if index == 0 else "grey500", weight=ft.FontWeight.BOLD)
            ], spacing=2, alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            expand=1, ink=True, on_click=lambda e: on_nav_change(index), padding=ft.padding.only(top=5, bottom=5)
        )

    nav_buttons = [
        create_nav_btn("📋", "Live", 0),
        create_nav_btn("🍔", "Menu", 1),
        create_nav_btn("⏳", "Dues", 2),
        create_nav_btn("✅", "Ledger", 3),
        create_nav_btn("📈", "Stats", 4),
    ]

    custom_bottom_nav = ft.Container(
        content=ft.Row(nav_buttons, alignment=ft.MainAxisAlignment.SPACE_AROUND),
        bgcolor="grey900",
        border=ft.border.only(top=ft.border.BorderSide(1, "grey800"))
    )

    # FLAT LAYOUT: Combines Header, Content, and Bottom Dock
    master_layout = ft.Column([
        header,
        content_area,
        custom_bottom_nav
    ], expand=True, spacing=0)

    # ==========================================
    # --- SECURE LOGIN SCREEN ---
    # ==========================================
    username_field = ft.TextField(label="Username", width=250)
    password_field = ft.TextField(label="Password", password=True, can_reveal_password=True, width=250)
    
    def attempt_login(e):
        if username_field.value == ADMIN_USER and password_field.value == ADMIN_PASS:
            page.controls.clear()
            
            # SAFEAREA EXPAND FIX: Dashboard fits screen perfectly
            safe_dashboard = ft.SafeArea(master_layout, expand=True)
            page.add(safe_dashboard)
            
            proxy_load_dues()
            load_orders(); load_menu(); load_dues(); load_khata(); load_analytics()
            page.update()
        else:
            page.overlay.append(ft.SnackBar(ft.Text("Access Denied!"), bgcolor="red600", open=True))
            page.update()

    login_btn = ft.Container(content=ft.Text("LOGIN", color="white", weight=ft.FontWeight.BOLD), bgcolor="blue600", padding=15, border_radius=8, ink=True, on_click=attempt_login, alignment=ft.Alignment.CENTER, width=250)
    
    login_view = ft.Column([
        ft.Text("🔒", size=50), 
        ft.Text("Admin Portal", size=24, weight=ft.FontWeight.BOLD), 
        ft.Container(height=20), 
        username_field, 
        password_field, 
        login_btn
    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, alignment=ft.MainAxisAlignment.CENTER, expand=True)

    # SAFEAREA EXPAND FIX: Login Screen fits perfectly
    page.add(ft.SafeArea(login_view, expand=True))

if __name__ == "__main__":
    ft.run(main)