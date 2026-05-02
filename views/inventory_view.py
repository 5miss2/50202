import tkinter as tk
from tkinter import ttk, messagebox
from decimal import Decimal
from datetime import date, datetime, timedelta
from typing import Dict, Any, List
from controllers.product_controller import ProductController
from models import Product, Category, Supplier, InventoryRecord
from utils.helpers import format_currency


class InventoryView(ttk.Frame):
    def __init__(self, parent, current_user: Dict[str, Any] = None):
        super().__init__(parent)
        self.current_user = current_user
        self._create_widgets()
    
    def _create_widgets(self):
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self._create_stock_in_tab()
        self._create_inventory_records_tab()
        self._create_low_stock_tab()
    
    def _create_stock_in_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="商品入库")
        
        search_frame = ttk.LabelFrame(frame, text="选择商品", padding=10)
        search_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(search_frame, text="条码/名称:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.stock_in_search = ttk.Entry(search_frame, width=40)
        self.stock_in_search.grid(row=0, column=1, sticky=tk.EW, pady=5, padx=5)
        ttk.Button(search_frame, text="搜索", command=self._search_product_for_stock_in).grid(row=0, column=2, pady=5)
        
        search_frame.columnconfigure(1, weight=1)
        
        product_list_frame = ttk.LabelFrame(frame, text="商品列表", padding=10)
        product_list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        columns = ('id', 'barcode', 'name', 'category', 'stock', 'purchase_price', 'selling_price')
        self.stock_in_tree = ttk.Treeview(product_list_frame, columns=columns, show='headings', height=10)
        
        self.stock_in_tree.heading('id', text='ID')
        self.stock_in_tree.heading('barcode', text='条码')
        self.stock_in_tree.heading('name', text='商品名称')
        self.stock_in_tree.heading('category', text='分类')
        self.stock_in_tree.heading('stock', text='当前库存')
        self.stock_in_tree.heading('purchase_price', text='进价')
        self.stock_in_tree.heading('selling_price', text='售价')
        
        self.stock_in_tree.column('id', width=50)
        self.stock_in_tree.column('barcode', width=100)
        self.stock_in_tree.column('name', width=200)
        self.stock_in_tree.column('category', width=100)
        self.stock_in_tree.column('stock', width=80)
        self.stock_in_tree.column('purchase_price', width=80)
        self.stock_in_tree.column('selling_price', width=80)
        
        scrollbar = ttk.Scrollbar(product_list_frame, orient=tk.VERTICAL, command=self.stock_in_tree.yview)
        self.stock_in_tree.configure(yscrollcommand=scrollbar.set)
        
        self.stock_in_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.stock_in_tree.bind('<<TreeviewSelect>>', self._on_product_select)
        self.stock_in_search.bind('<Return>', lambda e: self._search_product_for_stock_in())
        
        form_frame = ttk.LabelFrame(frame, text="入库信息", padding=20)
        form_frame.pack(fill=tk.X, padx=10, pady=10)
        
        row = 0
        
        ttk.Label(form_frame, text="商品名称:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.selected_product_label = ttk.Label(form_frame, text="请选择商品", foreground='gray')
        self.selected_product_label.grid(row=row, column=1, sticky=tk.W, pady=5, padx=5)
        row += 1
        
        ttk.Label(form_frame, text="当前库存:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.current_stock_label = ttk.Label(form_frame, text="-")
        self.current_stock_label.grid(row=row, column=1, sticky=tk.W, pady=5, padx=5)
        row += 1
        
        ttk.Label(form_frame, text="入库数量:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.stock_in_quantity = ttk.Entry(form_frame, width=20)
        self.stock_in_quantity.grid(row=row, column=1, sticky=tk.W, pady=5, padx=5)
        row += 1
        
        ttk.Label(form_frame, text="进价(可修改):").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.stock_in_price = ttk.Entry(form_frame, width=20)
        self.stock_in_price.grid(row=row, column=1, sticky=tk.W, pady=5, padx=5)
        row += 1
        
        ttk.Label(form_frame, text="供应商:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.stock_in_supplier = ttk.Combobox(form_frame, width=17, state='readonly')
        self.stock_in_supplier.grid(row=row, column=1, sticky=tk.W, pady=5, padx=5)
        row += 1
        
        ttk.Label(form_frame, text="备注:").grid(row=row, column=0, sticky=tk.NW, pady=5)
        self.stock_in_remark = tk.Text(form_frame, width=40, height=3)
        self.stock_in_remark.grid(row=row, column=1, sticky=tk.EW, pady=5, padx=5)
        row += 1
        
        form_frame.columnconfigure(1, weight=1)
        
        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(btn_frame, text="确认入库", command=self._do_stock_in, style='Accent.TButton').pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="清空", command=self._clear_stock_in_form).pack(side=tk.LEFT, padx=5)
        
        self._selected_product_id = None
        self._load_products_for_stock_in()
        self._load_suppliers()
    
    def _create_inventory_records_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="库存记录")
        
        filter_frame = ttk.LabelFrame(frame, text="查询条件", padding=10)
        filter_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(filter_frame, text="开始日期:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.record_start_date = ttk.Entry(filter_frame, width=12)
        self.record_start_date.grid(row=0, column=1, sticky=tk.W, pady=5, padx=5)
        self.record_start_date.insert(0, (date.today() - timedelta(days=30)).strftime('%Y-%m-%d'))
        
        ttk.Label(filter_frame, text="结束日期:").grid(row=0, column=2, sticky=tk.W, pady=5, padx=(20, 0))
        self.record_end_date = ttk.Entry(filter_frame, width=12)
        self.record_end_date.grid(row=0, column=3, sticky=tk.W, pady=5, padx=5)
        self.record_end_date.insert(0, date.today().strftime('%Y-%m-%d'))
        
        ttk.Label(filter_frame, text="类型:").grid(row=0, column=4, sticky=tk.W, pady=5, padx=(20, 0))
        self.record_type = ttk.Combobox(filter_frame, width=10, state='readonly')
        self.record_type['values'] = ['全部', '入库', '出库']
        self.record_type.current(0)
        self.record_type.grid(row=0, column=5, sticky=tk.W, pady=5, padx=5)
        
        ttk.Button(filter_frame, text="查询", command=self._search_inventory_records).grid(row=0, column=6, pady=5, padx=20)
        
        list_frame = ttk.LabelFrame(frame, text="库存记录", padding=10)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        columns = ('created_at', 'product_name', 'type', 'quantity', 'previous_stock', 'new_stock', 'purchase_price', 'operator', 'remark')
        self.records_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=15)
        
        self.records_tree.heading('created_at', text='时间')
        self.records_tree.heading('product_name', text='商品名称')
        self.records_tree.heading('type', text='类型')
        self.records_tree.heading('quantity', text='数量')
        self.records_tree.heading('previous_stock', text='变更前')
        self.records_tree.heading('new_stock', text='变更后')
        self.records_tree.heading('purchase_price', text='进价')
        self.records_tree.heading('operator', text='操作员')
        self.records_tree.heading('remark', text='备注')
        
        self.records_tree.column('created_at', width=150)
        self.records_tree.column('product_name', width=150)
        self.records_tree.column('type', width=60)
        self.records_tree.column('quantity', width=60)
        self.records_tree.column('previous_stock', width=70)
        self.records_tree.column('new_stock', width=70)
        self.records_tree.column('purchase_price', width=80)
        self.records_tree.column('operator', width=80)
        self.records_tree.column('remark', width=150)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.records_tree.yview)
        self.records_tree.configure(yscrollcommand=scrollbar.set)
        
        self.records_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    def _create_low_stock_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="库存预警")
        
        toolbar = ttk.Frame(frame)
        toolbar.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(toolbar, text="预警阈值:").pack(side=tk.LEFT, padx=5)
        self.alert_threshold = ttk.Entry(toolbar, width=10)
        self.alert_threshold.pack(side=tk.LEFT, padx=5)
        self.alert_threshold.insert(0, '10')
        
        ttk.Button(toolbar, text="查询", command=self._search_low_stock).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="刷新", command=self._search_low_stock).pack(side=tk.LEFT, padx=5)
        
        list_frame = ttk.LabelFrame(frame, text="预警商品列表", padding=10)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        columns = ('id', 'barcode', 'name', 'category', 'stock', 'min_stock', 'selling_price')
        self.low_stock_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=15)
        
        self.low_stock_tree.heading('id', text='ID')
        self.low_stock_tree.heading('barcode', text='条码')
        self.low_stock_tree.heading('name', text='商品名称')
        self.low_stock_tree.heading('category', text='分类')
        self.low_stock_tree.heading('stock', text='当前库存')
        self.low_stock_tree.heading('min_stock', text='预警值')
        self.low_stock_tree.heading('selling_price', text='售价')
        
        self.low_stock_tree.column('id', width=50)
        self.low_stock_tree.column('barcode', width=100)
        self.low_stock_tree.column('name', width=200)
        self.low_stock_tree.column('category', width=100)
        self.low_stock_tree.column('stock', width=80)
        self.low_stock_tree.column('min_stock', width=80)
        self.low_stock_tree.column('selling_price', width=80)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.low_stock_tree.yview)
        self.low_stock_tree.configure(yscrollcommand=scrollbar.set)
        
        self.low_stock_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self._search_low_stock()
    
    def _load_products_for_stock_in(self):
        products = Product.get_all_with_category()
        
        for item in self.stock_in_tree.get_children():
            self.stock_in_tree.delete(item)
        
        for p in products:
            if p.get('is_active', True):
                self.stock_in_tree.insert('', tk.END, iid=p['id'], values=(
                    p['id'],
                    p.get('barcode', ''),
                    p['name'],
                    p.get('category_name', ''),
                    p['stock'],
                    format_currency(p['purchase_price']),
                    format_currency(p['selling_price'])
                ))
    
    def _search_product_for_stock_in(self):
        keyword = self.stock_in_search.get().strip()
        if not keyword:
            self._load_products_for_stock_in()
            return
        
        products = Product.search(keyword)
        
        for item in self.stock_in_tree.get_children():
            self.stock_in_tree.delete(item)
        
        for p in products:
            if p.get('is_active', True):
                self.stock_in_tree.insert('', tk.END, iid=p['id'], values=(
                    p['id'],
                    p.get('barcode', ''),
                    p['name'],
                    p.get('category_name', ''),
                    p['stock'],
                    format_currency(p['purchase_price']),
                    format_currency(p['selling_price'])
                ))
    
    def _load_suppliers(self):
        suppliers = Supplier.get_all()
        self._supplier_map = {'': None}
        
        for s in suppliers:
            self._supplier_map[s['name']] = s['id']
        
        self.stock_in_supplier['values'] = [''] + [s['name'] for s in suppliers]
        self.stock_in_supplier.current(0)
    
    def _on_product_select(self, event=None):
        selection = self.stock_in_tree.selection()
        if not selection:
            return
        
        product_id = int(selection[0])
        product = Product.get_by_id(product_id)
        
        if not product:
            return
        
        self._selected_product_id = product_id
        self.selected_product_label.config(text=product['name'], foreground='black')
        self.current_stock_label.config(text=str(product['stock']))
        
        self.stock_in_price.delete(0, tk.END)
        self.stock_in_price.insert(0, str(product.get('purchase_price', '0.00')))
        
        self.stock_in_quantity.delete(0, tk.END)
        self.stock_in_quantity.insert(0, '1')
    
    def _clear_stock_in_form(self):
        self._selected_product_id = None
        self.selected_product_label.config(text="请选择商品", foreground='gray')
        self.current_stock_label.config(text="-")
        self.stock_in_quantity.delete(0, tk.END)
        self.stock_in_price.delete(0, tk.END)
        self.stock_in_supplier.current(0)
        self.stock_in_remark.delete('1.0', tk.END)
        self.stock_in_tree.selection_remove(self.stock_in_tree.selection())
    
    def _do_stock_in(self):
        if not self._selected_product_id:
            messagebox.showwarning("提示", "请先选择商品")
            return
        
        try:
            quantity = int(self.stock_in_quantity.get().strip())
            if quantity <= 0:
                raise ValueError()
        except ValueError:
            messagebox.showerror("错误", "入库数量必须是正整数")
            return
        
        try:
            price_str = self.stock_in_price.get().strip()
            purchase_price = Decimal(price_str) if price_str else None
        except ValueError:
            messagebox.showerror("错误", "进价格式错误")
            return
        
        supplier_name = self.stock_in_supplier.get()
        supplier_id = self._supplier_map.get(supplier_name)
        
        remark = self.stock_in_remark.get('1.0', tk.END).strip() or None
        operator = self.current_user.get('username') if self.current_user else None
        
        try:
            ProductController.stock_in(
                product_id=self._selected_product_id,
                quantity=quantity,
                purchase_price=purchase_price,
                supplier_id=supplier_id,
                operator=operator,
                remark=remark
            )
            
            messagebox.showinfo("成功", "入库成功")
            self._clear_stock_in_form()
            self._load_products_for_stock_in()
            
        except ValueError as e:
            messagebox.showerror("错误", str(e))
    
    def _search_inventory_records(self):
        try:
            start_date = datetime.strptime(self.record_start_date.get().strip(), '%Y-%m-%d').date()
            end_date = datetime.strptime(self.record_end_date.get().strip(), '%Y-%m-%d').date()
        except ValueError:
            messagebox.showerror("错误", "日期格式错误，请使用 YYYY-MM-DD 格式")
            return
        
        type_filter = self.record_type.get()
        
        records = InventoryRecord.get_by_date_range(start_date, end_date)
        
        if type_filter == '入库':
            records = [r for r in records if r.get('type') == 'in']
        elif type_filter == '出库':
            records = [r for r in records if r.get('type') == 'out']
        
        for item in self.records_tree.get_children():
            self.records_tree.delete(item)
        
        type_map = {'in': '入库', 'out': '出库'}
        
        for r in records:
            self.records_tree.insert('', tk.END, values=(
                r['created_at'],
                r.get('product_name', ''),
                type_map.get(r.get('type'), r.get('type')),
                r['quantity'],
                r.get('previous_stock', ''),
                r.get('new_stock', ''),
                format_currency(r.get('purchase_price')) if r.get('purchase_price') else '',
                r.get('operator', ''),
                r.get('remark', '')
            ))
    
    def _search_low_stock(self):
        try:
            threshold = int(self.alert_threshold.get().strip())
            if threshold < 0:
                raise ValueError()
        except ValueError:
            messagebox.showerror("错误", "预警阈值必须是非负整数")
            return
        
        products = ProductController.get_low_stock_products(threshold)
        
        for item in self.low_stock_tree.get_children():
            self.low_stock_tree.delete(item)
        
        for p in products:
            self.low_stock_tree.insert('', tk.END, iid=p['id'], values=(
                p['id'],
                p.get('barcode', ''),
                p['name'],
                p.get('category_name', ''),
                p['stock'],
                p.get('min_stock', threshold),
                format_currency(p['selling_price'])
            ))
