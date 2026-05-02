import tkinter as tk
from tkinter import ttk, messagebox
from decimal import Decimal
from datetime import date
from typing import Dict, Any, List
from controllers.product_controller import ProductController
from models import Product, Category, Supplier
from utils.helpers import format_currency


class ProductView(ttk.Frame):
    def __init__(self, parent, current_user: Dict[str, Any] = None):
        super().__init__(parent)
        self.current_user = current_user
        self._create_widgets()
    
    def _create_widgets(self):
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self._create_products_list_tab()
        self._create_add_product_tab()
        self._create_categories_tab()
        self._create_suppliers_tab()
    
    def _create_products_list_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="商品列表")
        
        toolbar = ttk.Frame(frame)
        toolbar.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Label(toolbar, text="搜索:").pack(side=tk.LEFT, padx=5)
        self.product_search_entry = ttk.Entry(toolbar, width=30)
        self.product_search_entry.pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="搜索", command=self._search_products).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="刷新", command=self._load_products).pack(side=tk.LEFT, padx=5)
        
        list_frame = ttk.Frame(frame)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        columns = ('id', 'barcode', 'name', 'category', 'unit', 'purchase_price', 'selling_price', 'stock')
        self.products_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=20)
        
        self.products_tree.heading('id', text='ID')
        self.products_tree.heading('barcode', text='条码')
        self.products_tree.heading('name', text='商品名称')
        self.products_tree.heading('category', text='分类')
        self.products_tree.heading('unit', text='单位')
        self.products_tree.heading('purchase_price', text='进价')
        self.products_tree.heading('selling_price', text='售价')
        self.products_tree.heading('stock', text='库存')
        
        self.products_tree.column('id', width=50)
        self.products_tree.column('barcode', width=100)
        self.products_tree.column('name', width=200)
        self.products_tree.column('category', width=100)
        self.products_tree.column('unit', width=60)
        self.products_tree.column('purchase_price', width=80)
        self.products_tree.column('selling_price', width=80)
        self.products_tree.column('stock', width=60)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.products_tree.yview)
        self.products_tree.configure(yscrollcommand=scrollbar.set)
        
        self.products_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.products_tree.bind('<Double-1>', self._edit_product)
        
        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Button(btn_frame, text="新增商品", command=lambda: self.notebook.select(1)).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="编辑商品", command=self._edit_product).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="删除商品", command=self._delete_product).pack(side=tk.LEFT, padx=5)
        
        self._load_products()
    
    def _create_add_product_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="新增/编辑商品")
        
        form_frame = ttk.LabelFrame(frame, text="商品信息", padding=20)
        form_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        row = 0
        
        ttk.Label(form_frame, text="条码:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.new_barcode = ttk.Entry(form_frame, width=30)
        self.new_barcode.grid(row=row, column=1, sticky=tk.EW, pady=5, padx=5)
        row += 1
        
        ttk.Label(form_frame, text="商品名称:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.new_name = ttk.Entry(form_frame, width=30)
        self.new_name.grid(row=row, column=1, sticky=tk.EW, pady=5, padx=5)
        row += 1
        
        ttk.Label(form_frame, text="分类:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.new_category = ttk.Combobox(form_frame, width=27, state='readonly')
        self.new_category.grid(row=row, column=1, sticky=tk.EW, pady=5, padx=5)
        row += 1
        
        ttk.Label(form_frame, text="供应商:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.new_supplier = ttk.Combobox(form_frame, width=27, state='readonly')
        self.new_supplier.grid(row=row, column=1, sticky=tk.EW, pady=5, padx=5)
        row += 1
        
        ttk.Label(form_frame, text="单位:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.new_unit = ttk.Entry(form_frame, width=30)
        self.new_unit.grid(row=row, column=1, sticky=tk.EW, pady=5, padx=5)
        self.new_unit.insert(0, '个')
        row += 1
        
        ttk.Label(form_frame, text="进价:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.new_purchase_price = ttk.Entry(form_frame, width=30)
        self.new_purchase_price.grid(row=row, column=1, sticky=tk.EW, pady=5, padx=5)
        self.new_purchase_price.insert(0, '0.00')
        row += 1
        
        ttk.Label(form_frame, text="售价:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.new_selling_price = ttk.Entry(form_frame, width=30)
        self.new_selling_price.grid(row=row, column=1, sticky=tk.EW, pady=5, padx=5)
        self.new_selling_price.insert(0, '0.00')
        row += 1
        
        ttk.Label(form_frame, text="初始库存:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.new_stock = ttk.Entry(form_frame, width=30)
        self.new_stock.grid(row=row, column=1, sticky=tk.EW, pady=5, padx=5)
        self.new_stock.insert(0, '0')
        row += 1
        
        ttk.Label(form_frame, text="最低库存预警:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.new_min_stock = ttk.Entry(form_frame, width=30)
        self.new_min_stock.grid(row=row, column=1, sticky=tk.EW, pady=5, padx=5)
        self.new_min_stock.insert(0, '10')
        row += 1
        
        ttk.Label(form_frame, text="描述:").grid(row=row, column=0, sticky=tk.NW, pady=5)
        self.new_description = tk.Text(form_frame, width=30, height=4)
        self.new_description.grid(row=row, column=1, sticky=tk.EW, pady=5, padx=5)
        row += 1
        
        form_frame.columnconfigure(1, weight=1)
        
        self._edit_product_id = None
        
        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill=tk.X, padx=20, pady=10)
        
        ttk.Button(btn_frame, text="保存", command=self._save_product).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="清空", command=self._clear_product_form).pack(side=tk.LEFT, padx=5)
        
        self._load_categories_and_suppliers()
    
    def _create_categories_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="商品分类")
        
        toolbar = ttk.Frame(frame)
        toolbar.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Label(toolbar, text="分类名称:").pack(side=tk.LEFT, padx=5)
        self.category_name_entry = ttk.Entry(toolbar, width=20)
        self.category_name_entry.pack(side=tk.LEFT, padx=5)
        
        ttk.Label(toolbar, text="描述:").pack(side=tk.LEFT, padx=5)
        self.category_desc_entry = ttk.Entry(toolbar, width=30)
        self.category_desc_entry.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(toolbar, text="添加分类", command=self._add_category).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="刷新", command=self._load_categories).pack(side=tk.LEFT, padx=5)
        
        list_frame = ttk.Frame(frame)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        columns = ('id', 'name', 'description', 'created_at')
        self.categories_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=15)
        
        self.categories_tree.heading('id', text='ID')
        self.categories_tree.heading('name', text='分类名称')
        self.categories_tree.heading('description', text='描述')
        self.categories_tree.heading('created_at', text='创建时间')
        
        self.categories_tree.column('id', width=50)
        self.categories_tree.column('name', width=150)
        self.categories_tree.column('description', width=300)
        self.categories_tree.column('created_at', width=150)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.categories_tree.yview)
        self.categories_tree.configure(yscrollcommand=scrollbar.set)
        
        self.categories_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        ttk.Button(frame, text="删除选中分类", command=self._delete_category).pack(pady=5)
        
        self._load_categories()
    
    def _create_suppliers_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="供应商管理")
        
        toolbar = ttk.Frame(frame)
        toolbar.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Button(toolbar, text="刷新列表", command=self._load_suppliers).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="添加供应商", command=self._show_add_supplier_dialog).pack(side=tk.LEFT, padx=5)
        
        list_frame = ttk.Frame(frame)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        columns = ('id', 'name', 'contact_person', 'phone', 'address', 'created_at')
        self.suppliers_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=15)
        
        self.suppliers_tree.heading('id', text='ID')
        self.suppliers_tree.heading('name', text='供应商名称')
        self.suppliers_tree.heading('contact_person', text='联系人')
        self.suppliers_tree.heading('phone', text='电话')
        self.suppliers_tree.heading('address', text='地址')
        self.suppliers_tree.heading('created_at', text='创建时间')
        
        self.suppliers_tree.column('id', width=50)
        self.suppliers_tree.column('name', width=150)
        self.suppliers_tree.column('contact_person', width=100)
        self.suppliers_tree.column('phone', width=120)
        self.suppliers_tree.column('address', width=200)
        self.suppliers_tree.column('created_at', width=150)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.suppliers_tree.yview)
        self.suppliers_tree.configure(yscrollcommand=scrollbar.set)
        
        self.suppliers_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Button(btn_frame, text="编辑供应商", command=self._edit_supplier).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="删除供应商", command=self._delete_supplier).pack(side=tk.LEFT, padx=5)
        
        self._load_suppliers()
    
    def _load_products(self):
        products = ProductController.get_all_products()
        self._update_products_list(products)
    
    def _search_products(self):
        keyword = self.product_search_entry.get().strip()
        if not keyword:
            self._load_products()
            return
        
        products = ProductController.search_products(keyword)
        self._update_products_list(products)
    
    def _update_products_list(self, products):
        for item in self.products_tree.get_children():
            self.products_tree.delete(item)
        
        for p in products:
            self.products_tree.insert('', tk.END, iid=p['id'], values=(
                p['id'],
                p.get('barcode', ''),
                p['name'],
                p.get('category_name', ''),
                p.get('unit', '个'),
                format_currency(p['purchase_price']),
                format_currency(p['selling_price']),
                p['stock']
            ))
    
    def _load_categories_and_suppliers(self):
        categories = Category.get_all()
        self._category_map = {c['name']: c['id'] for c in categories}
        self.new_category['values'] = [''] + [c['name'] for c in categories]
        self.new_category.current(0)
        
        suppliers = Supplier.get_all()
        self._supplier_map = {s['name']: s['id'] for s in suppliers}
        self.new_supplier['values'] = [''] + [s['name'] for s in suppliers]
        self.new_supplier.current(0)
    
    def _edit_product(self, event=None):
        selection = self.products_tree.selection()
        if not selection:
            messagebox.showwarning("提示", "请先选择商品")
            return
        
        product_id = int(selection[0])
        product = ProductController.get_product(product_id)
        
        if not product:
            messagebox.showerror("错误", "商品不存在")
            return
        
        self._edit_product_id = product_id
        
        self.new_barcode.delete(0, tk.END)
        self.new_barcode.insert(0, product.get('barcode', ''))
        
        self.new_name.delete(0, tk.END)
        self.new_name.insert(0, product['name'])
        
        category_name = ''
        for name, cid in self._category_map.items():
            if cid == product.get('category_id'):
                category_name = name
                break
        self.new_category.set(category_name)
        
        supplier_name = ''
        for name, sid in self._supplier_map.items():
            if sid == product.get('supplier_id'):
                supplier_name = name
                break
        self.new_supplier.set(supplier_name)
        
        self.new_unit.delete(0, tk.END)
        self.new_unit.insert(0, product.get('unit', '个'))
        
        self.new_purchase_price.delete(0, tk.END)
        self.new_purchase_price.insert(0, str(product.get('purchase_price', '0.00')))
        
        self.new_selling_price.delete(0, tk.END)
        self.new_selling_price.insert(0, str(product.get('selling_price', '0.00')))
        
        self.new_stock.delete(0, tk.END)
        self.new_stock.insert(0, str(product.get('stock', 0)))
        
        self.new_min_stock.delete(0, tk.END)
        self.new_min_stock.insert(0, str(product.get('min_stock', 10)))
        
        self.new_description.delete('1.0', tk.END)
        if product.get('description'):
            self.new_description.insert('1.0', product['description'])
        
        self.notebook.select(1)
    
    def _clear_product_form(self):
        self._edit_product_id = None
        self.new_barcode.delete(0, tk.END)
        self.new_name.delete(0, tk.END)
        self.new_category.current(0)
        self.new_supplier.current(0)
        self.new_unit.delete(0, tk.END)
        self.new_unit.insert(0, '个')
        self.new_purchase_price.delete(0, tk.END)
        self.new_purchase_price.insert(0, '0.00')
        self.new_selling_price.delete(0, tk.END)
        self.new_selling_price.insert(0, '0.00')
        self.new_stock.delete(0, tk.END)
        self.new_stock.insert(0, '0')
        self.new_min_stock.delete(0, tk.END)
        self.new_min_stock.insert(0, '10')
        self.new_description.delete('1.0', tk.END)
    
    def _save_product(self):
        name = self.new_name.get().strip()
        if not name:
            messagebox.showwarning("提示", "商品名称不能为空")
            return
        
        try:
            purchase_price = Decimal(self.new_purchase_price.get().strip())
            selling_price = Decimal(self.new_selling_price.get().strip())
            stock = int(self.new_stock.get().strip())
            min_stock = int(self.new_min_stock.get().strip())
        except ValueError:
            messagebox.showerror("错误", "价格或库存格式错误")
            return
        
        category_name = self.new_category.get()
        category_id = self._category_map.get(category_name) if category_name else None
        
        supplier_name = self.new_supplier.get()
        supplier_id = self._supplier_map.get(supplier_name) if supplier_name else None
        
        product_data = {
            'barcode': self.new_barcode.get().strip() or None,
            'name': name,
            'category_id': category_id,
            'supplier_id': supplier_id,
            'unit': self.new_unit.get().strip() or '个',
            'purchase_price': purchase_price,
            'selling_price': selling_price,
            'stock': stock,
            'min_stock': min_stock,
            'description': self.new_description.get('1.0', tk.END).strip() or None
        }
        
        operator = self.current_user.get('username') if self.current_user else None
        
        try:
            if self._edit_product_id:
                ProductController.update_product(self._edit_product_id, product_data, operator)
                messagebox.showinfo("成功", "商品更新成功")
            else:
                ProductController.add_product(product_data, operator)
                messagebox.showinfo("成功", "商品添加成功")
            
            self._clear_product_form()
            self._load_products()
            self._load_categories_and_suppliers()
            
        except ValueError as e:
            messagebox.showerror("错误", str(e))
    
    def _delete_product(self):
        selection = self.products_tree.selection()
        if not selection:
            messagebox.showwarning("提示", "请先选择商品")
            return
        
        product_id = int(selection[0])
        product = ProductController.get_product(product_id)
        
        if not product:
            messagebox.showerror("错误", "商品不存在")
            return
        
        if not messagebox.askyesno("确认", f"确定要删除商品 '{product['name']}' 吗？"):
            return
        
        operator = self.current_user.get('username') if self.current_user else None
        
        try:
            ProductController.delete_product(product_id, operator)
            messagebox.showinfo("成功", "商品删除成功")
            self._load_products()
        except ValueError as e:
            messagebox.showerror("错误", str(e))
    
    def _load_categories(self):
        categories = Category.get_all()
        
        for item in self.categories_tree.get_children():
            self.categories_tree.delete(item)
        
        for c in categories:
            self.categories_tree.insert('', tk.END, iid=c['id'], values=(
                c['id'],
                c['name'],
                c.get('description', ''),
                c['created_at']
            ))
    
    def _add_category(self):
        name = self.category_name_entry.get().strip()
        if not name:
            messagebox.showwarning("提示", "分类名称不能为空")
            return
        
        description = self.category_desc_entry.get().strip()
        operator = self.current_user.get('username') if self.current_user else None
        
        try:
            ProductController.add_category(name, description, operator)
            messagebox.showinfo("成功", "分类添加成功")
            self.category_name_entry.delete(0, tk.END)
            self.category_desc_entry.delete(0, tk.END)
            self._load_categories()
            self._load_categories_and_suppliers()
        except ValueError as e:
            messagebox.showerror("错误", str(e))
    
    def _delete_category(self):
        selection = self.categories_tree.selection()
        if not selection:
            messagebox.showwarning("提示", "请先选择分类")
            return
        
        category_id = int(selection[0])
        category = Category.get_by_id(category_id)
        
        if not category:
            messagebox.showerror("错误", "分类不存在")
            return
        
        if not messagebox.askyesno("确认", f"确定要删除分类 '{category['name']}' 吗？"):
            return
        
        try:
            Category.delete(category_id)
            messagebox.showinfo("成功", "分类删除成功")
            self._load_categories()
            self._load_categories_and_suppliers()
        except Exception as e:
            messagebox.showerror("错误", f"删除失败: {e}")
    
    def _load_suppliers(self):
        suppliers = Supplier.get_all()
        
        for item in self.suppliers_tree.get_children():
            self.suppliers_tree.delete(item)
        
        for s in suppliers:
            self.suppliers_tree.insert('', tk.END, iid=s['id'], values=(
                s['id'],
                s['name'],
                s.get('contact_person', ''),
                s.get('phone', ''),
                s.get('address', ''),
                s['created_at']
            ))
    
    def _show_add_supplier_dialog(self, supplier_data: Dict[str, Any] = None):
        dialog = tk.Toplevel(self)
        dialog.title("添加供应商" if not supplier_data else "编辑供应商")
        dialog.geometry("400x350")
        dialog.transient(self)
        dialog.grab_set()
        
        frame = ttk.LabelFrame(dialog, text="供应商信息", padding=20)
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        row = 0
        entries = {}
        
        fields = [
            ('name', '供应商名称:', True),
            ('contact_person', '联系人:', False),
            ('phone', '电话:', False),
            ('address', '地址:', False),
            ('email', '邮箱:', False)
        ]
        
        for field, label, required in fields:
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky=tk.W, pady=5)
            entry = ttk.Entry(frame, width=30)
            entry.grid(row=row, column=1, sticky=tk.EW, pady=5, padx=5)
            
            if supplier_data and supplier_data.get(field):
                entry.insert(0, supplier_data[field])
            
            entries[field] = entry
            row += 1
        
        frame.columnconfigure(1, weight=1)
        
        def save_supplier():
            supplier_dict = {}
            for field, entry in entries.items():
                supplier_dict[field] = entry.get().strip() or None
            
            if not supplier_dict.get('name'):
                messagebox.showwarning("提示", "供应商名称不能为空")
                return
            
            operator = self.current_user.get('username') if self.current_user else None
            
            try:
                if supplier_data:
                    Supplier.update(supplier_data['id'], supplier_dict)
                    messagebox.showinfo("成功", "供应商更新成功")
                else:
                    ProductController.add_supplier(supplier_dict, operator)
                    messagebox.showinfo("成功", "供应商添加成功")
                
                dialog.destroy()
                self._load_suppliers()
                self._load_categories_and_suppliers()
            except Exception as e:
                messagebox.showerror("错误", str(e))
        
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(btn_frame, text="保存", command=save_supplier).pack(side=tk.LEFT, padx=5, expand=True, fill=tk.X)
        ttk.Button(btn_frame, text="取消", command=dialog.destroy).pack(side=tk.RIGHT, padx=5, expand=True, fill=tk.X)
    
    def _edit_supplier(self):
        selection = self.suppliers_tree.selection()
        if not selection:
            messagebox.showwarning("提示", "请先选择供应商")
            return
        
        supplier_id = int(selection[0])
        supplier = Supplier.get_by_id(supplier_id)
        
        if not supplier:
            messagebox.showerror("错误", "供应商不存在")
            return
        
        self._show_add_supplier_dialog(dict(supplier))
    
    def _delete_supplier(self):
        selection = self.suppliers_tree.selection()
        if not selection:
            messagebox.showwarning("提示", "请先选择供应商")
            return
        
        supplier_id = int(selection[0])
        supplier = Supplier.get_by_id(supplier_id)
        
        if not supplier:
            messagebox.showerror("错误", "供应商不存在")
            return
        
        if not messagebox.askyesno("确认", f"确定要删除供应商 '{supplier['name']}' 吗？"):
            return
        
        try:
            Supplier.delete(supplier_id)
            messagebox.showinfo("成功", "供应商删除成功")
            self._load_suppliers()
            self._load_categories_and_suppliers()
        except Exception as e:
            messagebox.showerror("错误", f"删除失败: {e}")
