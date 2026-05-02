import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
from models import User
from config import APP_NAME, VERSION
from views.sale_view import SaleView
from views.product_view import ProductView
from views.inventory_view import InventoryView
from views.report_view import ReportView
from views.settlement_view import SettlementView


class LoginDialog(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title(f"{APP_NAME} - 登录")
        self.geometry("400x300")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        
        self.result = None
        self._create_widgets()
        self.center_window()
        
        self.protocol("WM_DELETE_WINDOW", self._on_close)
    
    def _create_widgets(self):
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        title_label = ttk.Label(
            main_frame, 
            text=f"{APP_NAME} v{VERSION}",
            font=("Arial", 16, "bold")
        )
        title_label.pack(pady=(0, 20))
        
        form_frame = ttk.Frame(main_frame)
        form_frame.pack(fill=tk.X, pady=10)
        
        ttk.Label(form_frame, text="用户名:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.username_entry = ttk.Entry(form_frame, width=30)
        self.username_entry.grid(row=0, column=1, sticky=tk.EW, pady=5, padx=(10, 0))
        self.username_entry.insert(0, "admin")
        
        ttk.Label(form_frame, text="密码:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.password_entry = ttk.Entry(form_frame, width=30, show="*")
        self.password_entry.grid(row=1, column=1, sticky=tk.EW, pady=5, padx=(10, 0))
        self.password_entry.insert(0, "admin123")
        
        form_frame.columnconfigure(1, weight=1)
        
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=20)
        
        ttk.Button(button_frame, text="登录", command=self._do_login).pack(side=tk.LEFT, padx=5, expand=True, fill=tk.X)
        ttk.Button(button_frame, text="退出", command=self._on_close).pack(side=tk.RIGHT, padx=5, expand=True, fill=tk.X)
        
        self.password_entry.bind('<Return>', lambda e: self._do_login())
    
    def _do_login(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        
        if not username or not password:
            messagebox.showwarning("提示", "请输入用户名和密码")
            return
        
        user = User.authenticate(username, password)
        if user:
            self.result = user
            self.destroy()
        else:
            messagebox.showerror("错误", "用户名或密码错误")
    
    def _on_close(self):
        self.result = None
        self.destroy()
    
    def center_window(self):
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')


class MainApp(tk.Tk):
    def __init__(self):
        super().__init__()
        
        self.title(f"{APP_NAME} v{VERSION}")
        self.geometry("1200x800")
        self.minsize(1000, 700)
        
        self.current_user = None
        self.current_view = None
        
        self._setup_styles()
        self._create_menu()
        self._create_main_layout()
        
        self._show_login()
    
    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        
        style.configure('Title.TLabel', font=('Arial', 12, 'bold'))
        style.configure('Status.TLabel', font=('Arial', 9))
        style.configure('Treeview', rowheight=25)
        style.configure('Treeview.Heading', font=('Arial', 9, 'bold'))
    
    def _create_menu(self):
        menubar = tk.Menu(self)
        self.config(menu=menubar)
        
        sale_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="收银开单", menu=sale_menu)
        sale_menu.add_command(label="新建销售单", command=self._show_sale_view)
        sale_menu.add_separator()
        sale_menu.add_command(label="订单查询", command=lambda: self._show_sale_view(tab=1))
        
        product_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="商品管理", menu=product_menu)
        product_menu.add_command(label="商品列表", command=lambda: self._show_product_view(tab=0))
        product_menu.add_command(label="新增商品", command=lambda: self._show_product_view(tab=1))
        product_menu.add_separator()
        product_menu.add_command(label="商品分类", command=lambda: self._show_product_view(tab=2))
        product_menu.add_command(label="供应商管理", command=lambda: self._show_product_view(tab=3))
        
        inventory_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="库存管理", menu=inventory_menu)
        inventory_menu.add_command(label="商品入库", command=lambda: self._show_inventory_view(tab=0))
        inventory_menu.add_command(label="库存查询", command=lambda: self._show_inventory_view(tab=1))
        inventory_menu.add_command(label="库存预警", command=lambda: self._show_inventory_view(tab=2))
        
        settlement_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="日结扎账", menu=settlement_menu)
        settlement_menu.add_command(label="今日扎账", command=lambda: self._show_settlement_view(tab=0))
        settlement_menu.add_command(label="扎账记录", command=lambda: self._show_settlement_view(tab=1))
        
        report_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="经营报表", menu=report_menu)
        report_menu.add_command(label="销售报表", command=lambda: self._show_report_view(tab=0))
        report_menu.add_command(label="商品销售排行", command=lambda: self._show_report_view(tab=1))
        report_menu.add_command(label="利润分析", command=lambda: self._show_report_view(tab=2))
        report_menu.add_command(label="库存报表", command=lambda: self._show_report_view(tab=3))
        
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="帮助", menu=help_menu)
        help_menu.add_command(label="关于", command=self._show_about)
        help_menu.add_separator()
        help_menu.add_command(label="退出登录", command=self._logout)
        help_menu.add_command(label="退出系统", command=self.quit)
    
    def _create_main_layout(self):
        self.main_container = ttk.Frame(self)
        self.main_container.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self._create_status_bar()
    
    def _create_status_bar(self):
        self.status_bar = ttk.Frame(self)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.status_label = ttk.Label(
            self.status_bar, 
            text="未登录", 
            style='Status.TLabel'
        )
        self.status_label.pack(side=tk.LEFT, padx=10, pady=5)
        
        self.date_label = ttk.Label(
            self.status_bar,
            text=f"当前日期: {date.today().strftime('%Y-%m-%d')}",
            style='Status.TLabel'
        )
        self.date_label.pack(side=tk.RIGHT, padx=10, pady=5)
    
    def _update_status(self):
        if self.current_user:
            self.status_label.config(
                text=f"当前用户: {self.current_user.get('real_name', self.current_user['username'])} ({self.current_user.get('role', 'cashier')})"
            )
    
    def _show_login(self):
        login_dialog = LoginDialog(self)
        self.wait_window(login_dialog)
        
        if login_dialog.result:
            self.current_user = login_dialog.result
            self._update_status()
            self._show_sale_view()
        else:
            self.quit()
    
    def _logout(self):
        if messagebox.askyesno("确认", "确定要退出登录吗？"):
            self.current_user = None
            self._clear_main_container()
            self.status_label.config(text="未登录")
            self._show_login()
    
    def _clear_main_container(self):
        for widget in self.main_container.winfo_children():
            widget.destroy()
        self.current_view = None
    
    def _show_sale_view(self, tab: int = 0):
        self._clear_main_container()
        from views.sale_view import SaleView
        self.current_view = SaleView(self.main_container, self.current_user)
        self.current_view.pack(fill=tk.BOTH, expand=True)
    
    def _show_product_view(self, tab: int = 0):
        self._clear_main_container()
        from views.product_view import ProductView
        self.current_view = ProductView(self.main_container, self.current_user)
        self.current_view.pack(fill=tk.BOTH, expand=True)
        if hasattr(self.current_view, 'notebook'):
            self.current_view.notebook.select(tab)
    
    def _show_inventory_view(self, tab: int = 0):
        self._clear_main_container()
        from views.inventory_view import InventoryView
        self.current_view = InventoryView(self.main_container, self.current_user)
        self.current_view.pack(fill=tk.BOTH, expand=True)
        if hasattr(self.current_view, 'notebook'):
            self.current_view.notebook.select(tab)
    
    def _show_settlement_view(self, tab: int = 0):
        self._clear_main_container()
        from views.settlement_view import SettlementView
        self.current_view = SettlementView(self.main_container, self.current_user)
        self.current_view.pack(fill=tk.BOTH, expand=True)
        if hasattr(self.current_view, 'notebook'):
            self.current_view.notebook.select(tab)
    
    def _show_report_view(self, tab: int = 0):
        self._clear_main_container()
        from views.report_view import ReportView
        self.current_view = ReportView(self.main_container, self.current_user)
        self.current_view.pack(fill=tk.BOTH, expand=True)
        if hasattr(self.current_view, 'notebook'):
            self.current_view.notebook.select(tab)
    
    def _show_about(self):
        messagebox.showinfo(
            "关于",
            f"{APP_NAME}\n"
            f"版本: {VERSION}\n\n"
            "商铺收银记账系统\n"
            "支持商品入库、收银开单、优惠核销、\n"
            "多渠道支付、日结扎账、经营报表、利润分析等功能"
        )
