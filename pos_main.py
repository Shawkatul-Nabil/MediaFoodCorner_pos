import flet as ft
from supabase import create_client, Client
from datetime import datetime
import urllib.parse  # REQUIRED FOR RAWBT PRINTER INTEGRATION

# --- SUPABASE CONNECTION ---
SUPABASE_URL = "https://uhvbgdlbbybbrsktsnuq.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InVodmJnZGxiYnliYnJza3RzbnVxIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NzE2MDc0MzEsImV4cCI6MjA4NzE4MzQzMX0.hxh0_LNTdsI8BNggpDyFvtJCs068rCLYYqqM2mROXOc"

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

def main(page: ft.Page):
    page.title = "Media Food Corner POS"
    page.theme_mode = ft.ThemeMode.LIGHT 
    
    # LOCKING THE SCREEN PHYSICS
    page.scroll = False 
    page.padding = 0 
    page.bgcolor = "white"

    cart = {}

    cart_list = ft.ListView(spacing=5, height=130)
    total_text = ft.Text("Total: ৳0", size=22, weight=ft.FontWeight.BOLD, color="black")

    variant_dialog = ft.AlertDialog(
        title=ft.Text("Select Option"), 
        content=ft.Row([], wrap=True, alignment=ft.MainAxisAlignment.CENTER),
        open=False
    )
    page.overlay.append(variant_dialog)

    level_dd = ft.Dropdown(label="Level", options=[ft.dropdown.Option(f"Level {i}") for i in range(1, 9)], width=110)
    block_dd = ft.Dropdown(label="Block", options=[ft.dropdown.Option(f"Block {char}") for char in ["A", "B", "C", "D"]], width=110)
    shop_tf = ft.TextField(label="Shop No.", keyboard_type=ft.KeyboardType.NUMBER, width=110)

    # --- REFRESH CART UI ---
    def refresh_cart_ui():
        cart_list.controls.clear()
        total_amount = 0
        
        for name, data in cart.items():
            qty = data["qty"]
            price = data["price"]
            subtotal = qty * price
            total_amount += subtotal
            
            item_row = ft.Container(
                content=ft.Column([
                    ft.Text(name, weight=ft.FontWeight.BOLD, size=14, color="black"),
                    ft.Row([
                        ft.Text(f"{qty}x ৳{price} = ৳{subtotal}", size=14, color="grey700"),
                        ft.Container(
                            content=ft.Text("X", color="white", weight=ft.FontWeight.BOLD, size=12),
                            bgcolor="red600",
                            padding=ft.padding.only(left=10, right=10, top=3, bottom=3),
                            border_radius=5,
                            ink=True,
                            data=name,
                            on_click=remove_from_cart
                        )
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
                ], spacing=2),
                padding=ft.padding.only(bottom=5),
                border=ft.border.only(bottom=ft.border.BorderSide(1, "grey300"))
            )
            cart_list.controls.append(item_row)
            
        total_text.value = f"Total: ৳{total_amount}"
        page.update()

    def add_to_cart(name, price):
        if name in cart:
            cart[name]["qty"] += 1
        else:
            cart[name] = {"price": price, "qty": 1}
        refresh_cart_ui()

    def remove_from_cart(e):
        item_name = e.control.data
        if item_name in cart:
            cart[item_name]["qty"] -= 1
            if cart[item_name]["qty"] <= 0:
                del cart[item_name]
        refresh_cart_ui()

    # --- CHECKOUT & BLUETOOTH PRINT LOGIC ---
    def finalize_order(e):
        payment_method = e.control.data
        if not cart: return

        # Due Check
        if payment_method == "DUE (SHOP)":
            if not level_dd.value or not block_dd.value or not shop_tf.value.strip():
                page.overlay.append(ft.SnackBar(ft.Text("ERROR: Enter Level, Block, and Shop No!"), bgcolor="red600", open=True))
                page.update()
                return

        total_amount = sum(data['price'] * data['qty'] for data in cart.values())
        now_iso = datetime.now().isoformat()
        
        try:
            is_cash = (payment_method == "CASH")
            loc_level = level_dd.value if level_dd.value else None
            loc_block = block_dd.value if block_dd.value else None
            loc_shop = shop_tf.value.strip() if shop_tf.value.strip() else "Walk-in"

            order_data = {
                "level": loc_level,
                "block": loc_block,
                "shop_no": loc_shop,
                "payment_method": payment_method,
                "total_amount": total_amount,
                "is_collected": is_cash,
                "collected_at": now_iso if is_cash else None
            }
            
            order_response = supabase.table("orders").insert(order_data).execute()
            new_order_id = order_response.data[0]['id']
            
            items_data = []
            receipt_items = ""
            for name, data in cart.items():
                for _ in range(data["qty"]):
                    items_data.append({"order_id": new_order_id, "item_name": name, "price": data["price"]})
                # Building physical receipt lines
                receipt_items += f"{data['qty']}x {name[:12].ljust(12)} {str(data['price'] * data['qty']).rjust(5)}\n"
                    
            if items_data: supabase.table("order_items").insert(items_data).execute()

            # --- RAWBT PRINTER TRIGGER ---
            date_str = datetime.now().strftime("%Y-%m-%d %H:%M")
            loc_str = "Walk-in" if loc_shop == "Walk-in" else f"{loc_level} {loc_block} Shop {loc_shop}"

            receipt =  "   MEDIA FOOD CORNER   \n======================\n"
            receipt += f"ORDER: #{new_order_id}\nDATE: {date_str}\nLOC:  {loc_str}\nTYPE: {payment_method}\n----------------------\nQTY ITEM       PRICE\n----------------------\n"
            receipt += receipt_items
            receipt += f"----------------------\nTOTAL:        Tk {total_amount}\n======================\n"

            # Fire to Android RawBT Driver
            encoded_text = urllib.parse.quote(receipt)
            page.launch_url(f"rawbt:{encoded_text}")

            page.overlay.append(ft.SnackBar(ft.Text("✅ Order Logged & Printed!"), bgcolor="green600", open=True))
            
            # Reset UI
            cart.clear(); refresh_cart_ui()
            level_dd.value = None; block_dd.value = None; shop_tf.value = ""
            checkout_dialog.open = False
            page.update()

        except Exception as ex:
            error_message = str(ex)
            page.overlay.append(ft.SnackBar(ft.Text(f"DB Fail: {error_message[:60]}..."), bgcolor="red600", open=True, duration=5000))
            page.update()

    def open_checkout(e):
        if not cart: 
            page.overlay.append(ft.SnackBar(ft.Text("Cart is empty!"), bgcolor="orange600", open=True))
            page.update()
            return 
        checkout_dialog.open = True
        page.update()
        
    def close_checkout(e):
        checkout_dialog.open = False
        page.update()

    cash_btn = ft.Container(content=ft.Text("CASH", size=14, weight=ft.FontWeight.BOLD, color="white"), bgcolor="green600", width=100, height=50, border_radius=10, ink=True, alignment=ft.Alignment.CENTER, data="CASH", on_click=finalize_order)
    due_shop_btn = ft.Container(content=ft.Text("DUE (SHOP)", size=14, weight=ft.FontWeight.BOLD, color="white"), bgcolor="orange600", width=100, height=50, border_radius=10, ink=True, alignment=ft.Alignment.CENTER, data="DUE (SHOP)", on_click=finalize_order)
    due_person_btn = ft.Container(content=ft.Text("DUE (PERSON)", size=14, weight=ft.FontWeight.BOLD, color="white"), bgcolor="red500", width=100, height=50, border_radius=10, ink=True, alignment=ft.Alignment.CENTER, data="DUE (PERSON)", on_click=finalize_order)
    cancel_btn = ft.Container(content=ft.Text("Cancel", color="grey700", weight=ft.FontWeight.BOLD), padding=10, ink=True, on_click=close_checkout, alignment=ft.Alignment.CENTER)

    checkout_dialog = ft.AlertDialog(
        title=ft.Text("Complete Order"), 
        content=ft.Column([
            ft.Text("Delivery Location:", weight=ft.FontWeight.BOLD, size=14), 
            ft.Row([level_dd, block_dd, shop_tf], wrap=True, alignment=ft.MainAxisAlignment.CENTER), 
            ft.Divider(color="transparent", height=5), 
            ft.Text("Payment Method:", weight=ft.FontWeight.BOLD, size=14), 
            ft.Row([cash_btn, due_shop_btn, due_person_btn], wrap=True, alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(height=5),
            cancel_btn
        ], tight=True, scroll=ft.ScrollMode.ADAPTIVE),
        open=False
    )
    page.overlay.append(checkout_dialog)

    def variant_clicked(e):
        data = e.control.data
        add_to_cart(data["name"], data["price"])
        variant_dialog.open = False
        page.update()

    def handle_product_click(e):
        product = e.control.data
        if "variants" in product and len(product["variants"]) > 0:
            variant_dialog.title.value = f"Select {product['name']} Option"
            variant_buttons = []
            for v in product["variants"]:
                btn = ft.Container(
                    content=ft.Column([ft.Text(v["name"], size=14, weight=ft.FontWeight.BOLD, color="black"), ft.Text(f"৳{v['price']}", size=12, color="black54")], alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=1),
                    data={"name": f"{product['name']} ({v['name']})", "price": v["price"]},
                    on_click=variant_clicked, width=90, height=70, bgcolor="grey200", border_radius=10, ink=True, alignment=ft.Alignment.CENTER,
                )
                variant_buttons.append(btn)
            variant_dialog.content.controls = variant_buttons
            variant_dialog.open = True
            page.update()
        else: add_to_cart(product["name"], product["price"])

    product_grid = ft.Row(wrap=True, spacing=8, run_spacing=8, alignment=ft.MainAxisAlignment.START)

    def load_cloud_menu():
        try:
            prod_res = supabase.table("products").select("*").order("id").execute()
            var_res = supabase.table("product_variants").select("*").execute()
            product_grid.controls.clear()
            for p in prod_res.data:
                matching_variants = [v for v in var_res.data if v["product_id"] == p["id"]]
                prod_data = {"name": p["name"], "color": p["color_theme"], "price": p["base_price"]}
                if matching_variants: prod_data["variants"] = [{"name": v["variant_name"], "price": v["price"]} for v in matching_variants]
                
                product_grid.controls.append(
                    ft.Container(
                        data=prod_data, 
                        content=ft.Column([ft.Text("[ Image ]", size=11, color="white70"), ft.Text(prod_data["name"], size=13, weight=ft.FontWeight.BOLD, color="white", text_align=ft.TextAlign.CENTER)], alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=2), 
                        bgcolor=prod_data["color"], border_radius=10, ink=True, on_click=handle_product_click, alignment=ft.Alignment.CENTER,
                        width=85, height=85
                    )
                )
            page.update()
        except Exception as ex: print(f"Error loading menu: {ex}")

    # The Expanding Menu Area 
    menu_area = ft.Column([product_grid], expand=True, scroll=ft.ScrollMode.AUTO)

    # The Compact Docked Cart (Locked to bottom)
    cart_container = ft.Container(
        content=ft.Column([
            cart_list, 
            ft.Divider(color="grey400", height=1), 
            ft.Row([
                total_text, 
                ft.Container(content=ft.Text("Checkout", size=18, weight=ft.FontWeight.BOLD, color="white"), bgcolor="green600", padding=ft.padding.only(left=20, right=20, top=10, bottom=10), border_radius=8, alignment=ft.Alignment.CENTER, ink=True, on_click=open_checkout)
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
        ], spacing=5), 
        padding=10, bgcolor="white", border_radius=10, border=ft.border.all(1, "grey300"),
        shadow=ft.BoxShadow(spread_radius=1, blur_radius=5, color="grey300")
    )

    # FLAT LAYOUT HIERARCHY
    main_layout = ft.Column([
        ft.Container(content=ft.Text("MFC Point of Sale", size=20, weight=ft.FontWeight.BOLD, color="black"), padding=ft.padding.only(left=10, top=10)),
        ft.Container(content=menu_area, expand=True, padding=10),
        cart_container
    ], expand=True, spacing=0)

    # 🛡️ BULLETPROOF FIX: SafeArea with expand=True prevents layout collapse
    page.add(ft.SafeArea(main_layout, expand=True))
    load_cloud_menu()

if __name__ == "__main__":
    ft.run(main)