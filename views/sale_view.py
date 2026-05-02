import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from decimal import Decimal
from datetime import date, datetime
from typing import Dict, Any, List, Optional
from controllers.sale_controller import SaleController
from controllers.payment_controller import PaymentController, DiscountController
from models import Product, Discount, Payment, SaleOrder, SaleOrderItem
from utils.helpers import format_currency
from config import PAYMENT_METHODS


class CartItemFrame(ttk.Frame):
    def __init__(self, parent, item_data: Dict[str, Any], remove_callback, update_callback):
        super().__init__(parent)
        
        self.item_data = item_data
        self.remove_callback = remove_callback
        self.update_callback = update_callback
        
        self._create_widgets()
    
    def _create_widgets(self):
        ttk.Label(self, text=self.item_data['product_name'], width=20).pack(side=tk.LEFT, padx=5)
        ttk.Label(self, text=f"¥{self.item_data['unit_price']:.2f}", width=10).pack(side=tk.LEFT, padx=5)
        
        qty_frame = ttk.Frame(self)
        qty_frame.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(qty_frame, text="-", width=2, command=self._decrease_qty).pack(side=tk.LEFT)
        self.qty_label = ttk.Label(qty_frame, text=str(self.item_data['quantity']), width=3)
        self.qty_label.pack(side=tk.LEFT, padx=2)
        ttk.Button(qty_frame, text="+", width=2, command=self._increase_qty).pack(side=tk.LEFT)
        
        ttk.Label(self, text=f"¥{self.item_data['subtotal']:.2f}", width=10).pack(side=tk.LEFT, padx=5)
        ttk.Button(self, text="删除", command=self._remove).pack(side=tk.LEFT, padx=5)
    
    def _decrease_qty(self):
        new_qty = self.item_data['quantity'] - 1
        if new_qty <= 0:
            self._remove()
        else:
            self.update_callback(self.item_data['product_id'], new_qty)
    
    def _increase_qty(self):
        new_qty = self.item_data['quantity'] + 1
        self.update_callback(self.item_data['product_id'], new_qty)
    
    def _remove(self):
        self.remove_callback(self.item_data['product_id'])
    
    def update_display(self):
        self.qty_label.config(text=str(self.item_data['quantity']))


class SaleView(ttk.Frame):
    def __init__(self, parent, current_user: Dict[str, Any] = None):
        super().__init__(parent)
        self.current_user = current_user
        self.sale_controller = SaleController()
        self._create_widgets()
    
    def _create_widgets(self):
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self._create_checkout_tab()
        self._create_orders_tab()
    
    def _create_checkout_tab(self):
        checkout_frame = ttk.Frame(self.notebook)
        self.notebook.add(checkout_frame, text="收银开单")
        
        left_frame = ttk.Frame(checkout_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        search_frame = ttk.LabelFrame(left_frame, text="商品搜索", padding=10)
        search_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(search_frame, text="条码/名称:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.search_entry = ttk.Entry(search_frame, width=40)
        self.search_entry.grid(row=0, column=1, sticky=tk.EW, pady=5, padx=5)
        ttk.Button(search_frame, text="搜索", command=self._search_product).grid(row=0, column=2, pady=5)
        ttk.Button(search_frame, text="添加到购物车", command=self._add_selected_to_cart).grid(row=0, column=3, pady=5, padx=5)
        
        search_frame.columnconfigure(1, weight=1)
        
        products_frame = ttk.LabelFrame(left_frame, text="商品列表", padding=10)
        products_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        columns = ('barcode', 'name', 'category', 'price', 'stock')
        self.products_tree = ttk.Treeview(products_frame, columns=columns, show='headings', height=10)
        
        self.products_tree.heading('barcode', text='条码')
        self.products_tree.heading('name', text='商品名称')
        self.products_tree.heading('category', text='分类')
        self.products_tree.heading('price', text='售价')
        self.products_tree.heading('stock', text='库存')
        
        self.products_tree.column('barcode', width=100)
        self.products_tree.column('name', width=180)
        self.products_tree.column('category', width=80)
        self.products_tree.column('price', width=80)
        self.products_tree.column('stock', width=60)
        
        scrollbar = ttk.Scrollbar(products_frame, orient=tk.VERTICAL, command=self.products_tree.yview)
        self.products_tree.configure(yscrollcommand=scrollbar.set)
        
        self.products_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.products_tree.bind('<Double-1>', lambda e: self._add_selected_to_cart())
        self.search_entry.bind('<Return>', lambda e: self._search_product())
        
        right_frame = ttk.Frame(checkout_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, padx=5, pady=5)
        
        cart_frame = ttk.LabelFrame(right_frame, text="购物车", padding=10, width=400)
        cart_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        cart_frame.pack_propagate(False)
        
        self.cart_canvas = tk.Canvas(cart_frame)
        scrollbar = ttk.Scrollbar(cart_frame, orient="vertical", command=self.cart_canvas.yview)
        self.cart_items_frame = ttk.Frame(self.cart_canvas)
        
        self.cart_items_frame.bind(
            "<Configure>",
            lambda e: self.cart_canvas.configure(scrollregion=self.cart_canvas.bbox("all"))
        )
        
        self.cart_canvas.create_window((0, 0), window=self.cart_items_frame, anchor="nw", width=380)
        self.cart_canvas.configure(yscrollcommand=scrollbar.set)
        
        self.cart_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        summary_frame = ttk.LabelFrame(right_frame, text="结算信息", padding=10)
        summary_frame.pack(fill=tk.X, pady=5)
        
        info_frame = ttk.Frame(summary_frame)
        info_frame.pack(fill=tk.X, pady=2)
        
        ttk.Label(info_frame, text="件数:").grid(row=0, column=0, sticky=tk.W)
        self.items_count_label = ttk.Label(info_frame, text="0", font=("Arial", 10, "bold"))
        self.items_count_label.grid(row=0, column=1, sticky=tk.W, padx=5)
        
        ttk.Label(info_frame, text="小计:").grid(row=0, column=2, sticky=tk.W, padx=(20, 0))
        self.subtotal_label = ttk.Label(info_frame, text="¥0.00", font=("Arial", 10, "bold"))
        self.subtotal_label.grid(row=0, column=3, sticky=tk.W, padx=5)
        
        discount_frame = ttk.Frame(summary_frame)
        discount_frame.pack(fill=tk.X, pady=2)
        
        ttk.Label(discount_frame, text="优惠:").pack(side=tk.LEFT)
        self.discount_combo = ttk.Combobox(discount_frame, width=25, state='readonly')
        self.discount_combo.pack(side=tk.LEFT, padx=5)
        self.discount_combo.bind('<<ComboboxSelected>>', self._on_discount_selected)
        
        self.discount_amount_label = ttk.Label(discount_frame, text="-¥0.00", foreground='red')
        self.discount_amount_label.pack(side=tk.LEFT, padx=5)
        
        total_frame = ttk.Frame(summary_frame)
        total_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(total_frame, text="应收:").pack(side=tk.LEFT)
        self.total_label = ttk.Label(total_frame, text="¥0.00", font=("Arial", 16, "bold"), foreground='red')
        self.total_label.pack(side=tk.LEFT, padx=10)
        
        payment_frame = ttk.LabelFrame(right_frame, text="支付方式", padding=10)
        payment_frame.pack(fill=tk.X, pady=5)
        
        self.payment_vars = {}
        self.payment_entries = {}
        
        methods = list(PAYMENT_METHODS.keys())
        for i, method in enumerate(methods):
            frame = ttk.Frame(payment_frame)
            frame.pack(fill=tk.X, pady=2)
            
            var = tk.BooleanVar(value=True if method == 'cash' else False)
            self.payment_vars[method] = var
            
            ttk.Checkbutton(frame, text=PAYMENT_METHODS[method], variable=var, 
                           command=lambda m=method: self._on_payment_method_toggle(m)).pack(side=tk.LEFT)
            
            entry = ttk.Entry(frame, width=15)
            entry.pack(side=tk.RIGHT, padx=5)
            entry.bind('<KeyRelease>', lambda e, m=method: self._update_payment_total())
            self.payment_entries[method] = entry
            
            if method != 'cash':
                entry.config(state='disabled')
        
        total_payment_frame = ttk.Frame(payment_frame)
        total_payment_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(total_payment_frame, text="已收:").pack(side=tk.LEFT)
        self.paid_label = ttk.Label(total_payment_frame, text="¥0.00", font=("Arial", 12, "bold"))
        self.paid_label.pack(side=tk.LEFT, padx=10)
        
        ttk.Label(total_payment_frame, text="找零:").pack(side=tk.LEFT, padx=(20, 0))
        self.change_label = ttk.Label(total_payment_frame, text="¥0.00", font=("Arial", 12, "bold"), foreground='green')
        self.change_label.pack(side=tk.LEFT, padx=10)
        
        button_frame = ttk.Frame(right_frame)
        button_frame.pack(fill=tk.X, pady=10)
        
        ttk.Button(button_frame, text="清空购物车", command=self._clear_cart).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="挂单", command=self._suspend_order).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="结账", command=self._checkout, style='Accent.TButton').pack(side=tk.RIGHT, padx=5)
        
        self._load_discounts()
        self._load_products()
    
    def _create_orders_tab(self):
        orders_frame = ttk.Frame(self.notebook)
        self.notebook.add(orders_frame, text="订单查询")
        
        filter_frame = ttk.LabelFrame(orders_frame, text="查询条件", padding=10)
        filter_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Label(filter_frame, text="订单号:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.order_no_entry = ttk.Entry(filter_frame, width=20)
        self.order_no_entry.grid(row=0, column=1, sticky=tk.W, pady=5, padx=5)
        
        ttk.Label(filter_frame, text="开始日期:").grid(row=0, column=2, sticky=tk.W, pady=5, padx=(20, 0))
        self.start_date_entry = ttk.Entry(filter_frame, width=12)
        self.start_date_entry.grid(row=0, column=3, sticky=tk.W, pady=5, padx=5)
        self.start_date_entry.insert(0, date.today().strftime('%Y-%m-%d'))
        
        ttk.Label(filter_frame, text="结束日期:").grid(row=0, column=4, sticky=tk.W, pady=5, padx=(20, 0))
        self.end_date_entry = ttk.Entry(filter_frame, width=12)
        self.end_date_entry.grid(row=0, column=5, sticky=tk.W, pady=5, padx=5)
        self.end_date_entry.insert(0, date.today().strftime('%Y-%m-%d'))
        
        ttk.Button(filter_frame, text="查询", command=self._search_orders).grid(row=0, column=6, pady=5, padx=20)
        
        list_frame = ttk.LabelFrame(orders_frame, text="订单列表", padding=10)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        columns = ('order_no', 'created_at', 'customer', 'total_amount', 'status', 'operator')
        self.orders_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=15)
        
        self.orders_tree.heading('order_no', text='订单号')
        self.orders_tree.heading('created_at', text='时间')
        self.orders_tree.heading('customer', text='客户')
        self.orders_tree.heading('total_amount', text='金额')
        self.orders_tree.heading('status', text='状态')
        self.orders_tree.heading('operator', text='操作员')
        
        self.orders_tree.column('order_no', width=150)
        self.orders_tree.column('created_at', width=150)
        self.orders_tree.column('customer', width=100)
        self.orders_tree.column('total_amount', width=100)
        self.orders_tree.column('status', width=80)
        self.orders_tree.column('operator', width=80)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.orders_tree.yview)
        self.orders_tree.configure(yscrollcommand=scrollbar.set)
        
        self.orders_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.orders_tree.bind('<Double-1>', self._show_order_detail)
        
        btn_frame = ttk.Frame(orders_frame)
        btn_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Button(btn_frame, text="查看详情", command=self._show_order_detail).pack(side=tk.LEFT, padx=5)
    
    def _load_products(self):
        products = Product.get_all_with_category()
        self._update_products_list(products)
    
    def _search_product(self):
        keyword = self.search_entry.get().strip()
        if not keyword:
            self._load_products()
            return
        
        products = Product.search(keyword)
        self._update_products_list(products)
    
    def _update_products_list(self, products):
        for item in self.products_tree.get_children():
            self.products_tree.delete(item)
        
        for p in products:
            self.products_tree.insert('', tk.END, iid=p['id'], values=(
                p.get('barcode', ''),
                p['name'],
                p.get('category_name', ''),
                format_currency(p['selling_price']),
                p['stock']
            ))
    
    def _add_selected_to_cart(self):
        selection = self.products_tree.selection()
        if not selection:
            messagebox.showwarning("提示", "请先选择商品")
            return
        
        product_id = int(selection[0])
        product = Product.get_by_id(product_id)
        
        if not product:
            messagebox.showerror("错误", "商品不存在")
            return
        
        try:
            cart_item = self.sale_controller.add_to_cart(product, 1)
            self._refresh_cart_display()
        except ValueError as e:
            messagebox.showerror("错误", str(e))
    
    def _refresh_cart_display(self):
        for widget in self.cart_items_frame.winfo_children():
            widget.destroy()
        
        cart_items = self.sale_controller.get_cart_items()
        for item in cart_items:
            item_frame = CartItemFrame(
                self.cart_items_frame, 
                item, 
                self._remove_from_cart,
                self._update_cart_item_quantity
            )
            item_frame.pack(fill=tk.X, pady=2)
        
        self._update_summary()
    
    def _remove_from_cart(self, product_id: int):
        self.sale_controller.remove_from_cart(product_id)
        self._refresh_cart_display()
    
    def _update_cart_item_quantity(self, product_id: int, quantity: int):
        try:
            self.sale_controller.update_cart_item_quantity(product_id, quantity)
            self._refresh_cart_display()
        except ValueError as e:
            messagebox.showerror("错误", str(e))
    
    def _update_summary(self):
        summary = self.sale_controller.get_cart_total()
        
        self.items_count_label.config(text=str(summary['total_quantity']))
        self.subtotal_label.config(text=format_currency(summary['subtotal']))
        self.discount_amount_label.config(text=f"-{format_currency(summary['discount_amount'])}")
        self.total_label.config(text=format_currency(summary['total_amount']))
        
        self._update_payment_total()
    
    def _load_discounts(self):
        discounts = Discount.get_active()
        discount_list = [("无优惠", None)]
        
        for d in discounts:
            if d['type'] == 'percentage':
                display = f"{d['name']} ({d['value']}%)"
            else:
                display = f"{d['name']} (减{d['value']}元)"
            discount_list.append((display, d))
        
        self._discount_data = {str(d[1]['id']) if d[1] else 'none': d[1] for d in discount_list}
        self.discount_combo['values'] = [d[0] for d in discount_list]
        
        if discount_list:
            self.discount_combo.current(0)
    
    def _on_discount_selected(self, event=None):
        selection = self.discount_combo.get()
        discounts = Discount.get_active()
        
        if selection == "无优惠":
            self.sale_controller.set_discount(None)
        else:
            for d in discounts:
                if d['type'] == 'percentage':
                    display = f"{d['name']} ({d['value']}%)"
                else:
                    display = f"{d['name']} (减{d['value']}元)"
                
                if display == selection:
                    self.sale_controller.set_discount(discount_id=d['id'])
                    break
        
        self._update_summary()
    
    def _on_payment_method_toggle(self, method: str):
        var = self.payment_vars[method]
        entry = self.payment_entries[method]
        
        if var.get():
            entry.config(state='normal')
        else:
            entry.config(state='disabled')
            entry.delete(0, tk.END)
        
        self._update_payment_total()
    
    def _update_payment_total(self):
        total_paid = Decimal('0.00')
        
        for method, var in self.payment_vars.items():
            if var.get():
                entry = self.payment_entries[method]
                value = entry.get().strip()
                if value:
                    try:
                        total_paid += Decimal(value)
                    except:
                        pass
        
        self.paid_label.config(text=format_currency(total_paid))
        
        summary = self.sale_controller.get_cart_total()
        total_amount = summary['total_amount']
        
        if total_paid >= total_amount:
            change = total_paid - total_amount
            self.change_label.config(text=format_currency(change))
        else:
            self.change_label.config(text="¥0.00")
    
    def _clear_cart(self):
        if self.sale_controller.get_cart_items():
            if messagebox.askyesno("确认", "确定要清空购物车吗？"):
                self.sale_controller.clear_cart()
                self._refresh_cart_display()
    
    def _suspend_order(self):
        messagebox.showinfo("提示", "挂单功能开发中...")
    
    def _checkout(self):
        cart_items = self.sale_controller.get_cart_items()
        if not cart_items:
            messagebox.showwarning("提示", "购物车为空")
            return
        
        payments = []
        total_paid = Decimal('0.00')
        
        for method, var in self.payment_vars.items():
            if var.get():
                entry = self.payment_entries[method]
                value = entry.get().strip()
                if not value:
                    value = '0.00'
                
                try:
                    amount = Decimal(value)
                    if amount > 0:
                        payments.append({
                            'payment_method': method,
                            'amount': amount
                        })
                        total_paid += amount
                except:
                    messagebox.showerror("错误", f"{PAYMENT_METHODS[method]}金额格式错误")
                    return
        
        summary = self.sale_controller.get_cart_total()
        if total_paid < summary['total_amount']:
            messagebox.showerror("错误", "支付金额不足")
            return
        
        try:
            operator = self.current_user.get('username') if self.current_user else None
            
            order = self.sale_controller.checkout(
                payments=payments,
                operator=operator
            )
            
            change = total_paid - summary['total_amount'] if total_paid > summary['total_amount'] else Decimal('0.00')
            
            msg = f"结账成功！\n\n"
            msg += f"订单号: {order['order_no']}\n"
            msg += f"应收: {format_currency(summary['total_amount'])}\n"
            msg += f"实收: {format_currency(total_paid)}\n"
            msg += f"找零: {format_currency(change)}\n"
            
            messagebox.showinfo("结账成功", msg)
            
            self._refresh_cart_display()
            for method, entry in self.payment_entries.items():
                entry.delete(0, tk.END)
            
            self.discount_combo.current(0)
            
        except ValueError as e:
            messagebox.showerror("错误", str(e))
    
    def _search_orders(self):
        order_no = self.order_no_entry.get().strip()
        
        try:
            start_date = datetime.strptime(self.start_date_entry.get().strip(), '%Y-%m-%d').date()
            end_date = datetime.strptime(self.end_date_entry.get().strip(), '%Y-%m-%d').date()
        except ValueError:
            messagebox.showerror("错误", "日期格式错误，请使用 YYYY-MM-DD 格式")
            return
        
        if order_no:
            order = SaleOrder.get_by_order_no(order_no)
            orders = [order] if order else []
        else:
            orders = SaleOrder.get_by_date_range(start_date, end_date)
        
        for item in self.orders_tree.get_children():
            self.orders_tree.delete(item)
        
        status_map = {
            'completed': '已完成',
            'voided': '已作废',
            'pending': '待支付'
        }
        
        for o in orders:
            self.orders_tree.insert('', tk.END, iid=o['id'], values=(
                o['order_no'],
                o['created_at'],
                o.get('customer_name', '') or '散客',
                format_currency(o['total_amount']),
                status_map.get(o.get('status', 'completed'), '未知'),
                o.get('operator', '')
            ))
    
    def _show_order_detail(self, event=None):
        selection = self.orders_tree.selection()
        if not selection:
            messagebox.showwarning("提示", "请先选择订单")
            return
        
        order_id = int(selection[0])
        order = SaleController.get_order(order_id=order_id)
        
        if not order:
            messagebox.showerror("错误", "订单不存在")
            return
        
        detail_window = tk.Toplevel(self)
        detail_window.title(f"订单详情 - {order['order_no']}")
        detail_window.geometry("600x500")
        detail_window.transient(self)
        
        info_frame = ttk.LabelFrame(detail_window, text="订单信息", padding=10)
        info_frame.pack(fill=tk.X, padx=10, pady=5)
        
        info_text = f"订单号: {order['order_no']}\n"
        info_text += f"时间: {order['created_at']}\n"
        info_text += f"客户: {order.get('customer_name', '') or '散客'}\n"
        info_text += f"小计: {format_currency(order['subtotal'])}\n"
        info_text += f"优惠: -{format_currency(order['discount_amount'])}\n"
        info_text += f"应收: {format_currency(order['total_amount'])}\n"
        info_text += f"实收: {format_currency(order['paid_amount'])}\n"
        info_text += f"找零: {format_currency(order['change_amount'])}\n"
        info_text += f"操作员: {order.get('operator', '')}"
        
        ttk.Label(info_frame, text=info_text, justify=tk.LEFT).pack(anchor=tk.W)
        
        items_frame = ttk.LabelFrame(detail_window, text="商品明细", padding=10)
        items_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        columns = ('name', 'price', 'qty', 'subtotal')
        tree = ttk.Treeview(items_frame, columns=columns, show='headings', height=8)
        
        tree.heading('name', text='商品名称')
        tree.heading('price', text='单价')
        tree.heading('qty', text='数量')
        tree.heading('subtotal', text='小计')
        
        tree.column('name', width=200)
        tree.column('price', width=100)
        tree.column('qty', width=80)
        tree.column('subtotal', width=100)
        
        for item in order.get('items', []):
            tree.insert('', tk.END, values=(
                item['product_name'],
                format_currency(item['unit_price']),
                item['quantity'],
                format_currency(item['subtotal'])
            ))
        
        tree.pack(fill=tk.BOTH, expand=True)
        
        payments = Payment.get_by_order(order['id'])
        if payments:
            payment_frame = ttk.LabelFrame(detail_window, text="支付明细", padding=10)
            payment_frame.pack(fill=tk.X, padx=10, pady=5)
            
            payment_text = ""
            for p in payments:
                method_name = PAYMENT_METHODS.get(p['payment_method'], p['payment_method'])
                payment_text += f"{method_name}: {format_currency(p['amount'])}\n"
            
            ttk.Label(payment_frame, text=payment_text, justify=tk.LEFT).pack(anchor=tk.W)
