import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from decimal import Decimal
from datetime import date, datetime, timedelta
from typing import Dict, Any, List
from controllers.report_controller import ReportController
from models import DailySettlement
from utils.helpers import format_currency
from config import PAYMENT_METHODS


class ReportView(ttk.Frame):
    def __init__(self, parent, current_user: Dict[str, Any] = None):
        super().__init__(parent)
        self.current_user = current_user
        self._create_widgets()
    
    def _create_widgets(self):
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self._create_sales_report_tab()
        self._create_product_sales_tab()
        self._create_profit_analysis_tab()
        self._create_inventory_report_tab()
    
    def _create_sales_report_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="销售报表")
        
        filter_frame = ttk.LabelFrame(frame, text="查询条件", padding=10)
        filter_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(filter_frame, text="开始日期:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.sales_start_date = ttk.Entry(filter_frame, width=12)
        self.sales_start_date.grid(row=0, column=1, sticky=tk.W, pady=5, padx=5)
        self.sales_start_date.insert(0, (date.today() - timedelta(days=30)).strftime('%Y-%m-%d'))
        
        ttk.Label(filter_frame, text="结束日期:").grid(row=0, column=2, sticky=tk.W, pady=5, padx=(20, 0))
        self.sales_end_date = ttk.Entry(filter_frame, width=12)
        self.sales_end_date.grid(row=0, column=3, sticky=tk.W, pady=5, padx=5)
        self.sales_end_date.insert(0, date.today().strftime('%Y-%m-%d'))
        
        ttk.Button(filter_frame, text="查询", command=self._search_sales_report).grid(row=0, column=4, pady=5, padx=20)
        ttk.Button(filter_frame, text="导出", command=self._export_sales_report).grid(row=0, column=5, pady=5)
        
        summary_frame = ttk.LabelFrame(frame, text="数据汇总", padding=10)
        summary_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.sales_summary_text = tk.Text(summary_frame, width=80, height=6, font=('Consolas', 10))
        self.sales_summary_text.pack(fill=tk.X)
        
        list_frame = ttk.LabelFrame(frame, text="每日明细", padding=10)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        columns = ('date', 'orders', 'sales', 'discount', 'profit')
        self.sales_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=15)
        
        self.sales_tree.heading('date', text='日期')
        self.sales_tree.heading('orders', text='订单数')
        self.sales_tree.heading('sales', text='销售额')
        self.sales_tree.heading('discount', text='优惠额')
        self.sales_tree.heading('profit', text='利润')
        
        self.sales_tree.column('date', width=100)
        self.sales_tree.column('orders', width=80)
        self.sales_tree.column('sales', width=120)
        self.sales_tree.column('discount', width=120)
        self.sales_tree.column('profit', width=120)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.sales_tree.yview)
        self.sales_tree.configure(yscrollcommand=scrollbar.set)
        
        self.sales_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self._search_sales_report()
    
    def _create_product_sales_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="商品销售排行")
        
        filter_frame = ttk.LabelFrame(frame, text="查询条件", padding=10)
        filter_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(filter_frame, text="开始日期:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.product_start_date = ttk.Entry(filter_frame, width=12)
        self.product_start_date.grid(row=0, column=1, sticky=tk.W, pady=5, padx=5)
        self.product_start_date.insert(0, (date.today() - timedelta(days=30)).strftime('%Y-%m-%d'))
        
        ttk.Label(filter_frame, text="结束日期:").grid(row=0, column=2, sticky=tk.W, pady=5, padx=(20, 0))
        self.product_end_date = ttk.Entry(filter_frame, width=12)
        self.product_end_date.grid(row=0, column=3, sticky=tk.W, pady=5, padx=5)
        self.product_end_date.insert(0, date.today().strftime('%Y-%m-%d'))
        
        ttk.Label(filter_frame, text="排行数量:").grid(row=0, column=4, sticky=tk.W, pady=5, padx=(20, 0))
        self.top_n = ttk.Combobox(filter_frame, width=8, state='readonly')
        self.top_n['values'] = [10, 20, 50, 100]
        self.top_n.current(1)
        self.top_n.grid(row=0, column=5, sticky=tk.W, pady=5, padx=5)
        
        ttk.Button(filter_frame, text="查询", command=self._search_product_sales).grid(row=0, column=6, pady=5, padx=20)
        ttk.Button(filter_frame, text="导出", command=self._export_product_sales).grid(row=0, column=7, pady=5)
        
        list_frame = ttk.LabelFrame(frame, text="商品销售排行", padding=10)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        columns = ('rank', 'product_name', 'barcode', 'quantity', 'total_sales', 'profit', 'margin')
        self.product_sales_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=20)
        
        self.product_sales_tree.heading('rank', text='排名')
        self.product_sales_tree.heading('product_name', text='商品名称')
        self.product_sales_tree.heading('barcode', text='条码')
        self.product_sales_tree.heading('quantity', text='销量')
        self.product_sales_tree.heading('total_sales', text='销售额')
        self.product_sales_tree.heading('profit', text='利润')
        self.product_sales_tree.heading('margin', text='毛利率')
        
        self.product_sales_tree.column('rank', width=60)
        self.product_sales_tree.column('product_name', width=200)
        self.product_sales_tree.column('barcode', width=120)
        self.product_sales_tree.column('quantity', width=80)
        self.product_sales_tree.column('total_sales', width=120)
        self.product_sales_tree.column('profit', width=120)
        self.product_sales_tree.column('margin', width=80)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.product_sales_tree.yview)
        self.product_sales_tree.configure(yscrollcommand=scrollbar.set)
        
        self.product_sales_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    def _create_profit_analysis_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="利润分析")
        
        filter_frame = ttk.LabelFrame(frame, text="查询条件", padding=10)
        filter_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(filter_frame, text="开始日期:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.profit_start_date = ttk.Entry(filter_frame, width=12)
        self.profit_start_date.grid(row=0, column=1, sticky=tk.W, pady=5, padx=5)
        self.profit_start_date.insert(0, (date.today() - timedelta(days=90)).strftime('%Y-%m-%d'))
        
        ttk.Label(filter_frame, text="结束日期:").grid(row=0, column=2, sticky=tk.W, pady=5, padx=(20, 0))
        self.profit_end_date = ttk.Entry(filter_frame, width=12)
        self.profit_end_date.grid(row=0, column=3, sticky=tk.W, pady=5, padx=5)
        self.profit_end_date.insert(0, date.today().strftime('%Y-%m-%d'))
        
        ttk.Button(filter_frame, text="查询", command=self._search_profit_analysis).grid(row=0, column=4, pady=5, padx=20)
        
        summary_frame = ttk.LabelFrame(frame, text="利润汇总", padding=10)
        summary_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.profit_summary_text = tk.Text(summary_frame, width=80, height=8, font=('Consolas', 10))
        self.profit_summary_text.pack(fill=tk.X)
        
        list_frame = ttk.LabelFrame(frame, text="月度明细", padding=10)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        columns = ('year_month', 'orders', 'sales', 'profit', 'margin')
        self.profit_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=15)
        
        self.profit_tree.heading('year_month', text='月份')
        self.profit_tree.heading('orders', text='订单数')
        self.profit_tree.heading('sales', text='销售额')
        self.profit_tree.heading('profit', text='利润')
        self.profit_tree.heading('margin', text='毛利率')
        
        self.profit_tree.column('year_month', width=100)
        self.profit_tree.column('orders', width=100)
        self.profit_tree.column('sales', width=150)
        self.profit_tree.column('profit', width=150)
        self.profit_tree.column('margin', width=100)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.profit_tree.yview)
        self.profit_tree.configure(yscrollcommand=scrollbar.set)
        
        self.profit_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    def _create_inventory_report_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="库存报表")
        
        toolbar = ttk.Frame(frame)
        toolbar.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(toolbar, text="刷新", command=self._refresh_inventory_report).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="导出", command=self._export_inventory_report).pack(side=tk.LEFT, padx=5)
        
        summary_frame = ttk.LabelFrame(frame, text="库存汇总", padding=10)
        summary_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.inventory_summary_text = tk.Text(summary_frame, width=80, height=6, font=('Consolas', 10))
        self.inventory_summary_text.pack(fill=tk.X)
        
        list_frame = ttk.LabelFrame(frame, text="分类明细", padding=10)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        columns = ('category', 'product_count', 'total_stock', 'inventory_value', 'selling_value', 'potential_profit')
        self.inventory_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=15)
        
        self.inventory_tree.heading('category', text='分类')
        self.inventory_tree.heading('product_count', text='商品数')
        self.inventory_tree.heading('total_stock', text='库存总量')
        self.inventory_tree.heading('inventory_value', text='库存价值')
        self.inventory_tree.heading('selling_value', text='销售价值')
        self.inventory_tree.heading('potential_profit', text='潜在利润')
        
        self.inventory_tree.column('category', width=150)
        self.inventory_tree.column('product_count', width=80)
        self.inventory_tree.column('total_stock', width=100)
        self.inventory_tree.column('inventory_value', width=120)
        self.inventory_tree.column('selling_value', width=120)
        self.inventory_tree.column('potential_profit', width=120)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.inventory_tree.yview)
        self.inventory_tree.configure(yscrollcommand=scrollbar.set)
        
        self.inventory_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self._refresh_inventory_report()
    
    def _search_sales_report(self):
        try:
            start_date = datetime.strptime(self.sales_start_date.get().strip(), '%Y-%m-%d').date()
            end_date = datetime.strptime(self.sales_end_date.get().strip(), '%Y-%m-%d').date()
        except ValueError:
            messagebox.showerror("错误", "日期格式错误，请使用 YYYY-MM-DD 格式")
            return
        
        report = ReportController.get_sales_report(start_date, end_date)
        
        self.sales_summary_text.delete('1.0', tk.END)
        summary = report.get('summary', {})
        summary_text = f"统计期间: {start_date} 至 {end_date}\n"
        summary_text += f"订单总数: {summary.get('total_orders', 0)} 笔\n"
        summary_text += f"销售总额: {format_currency(summary.get('total_sales', 0))}\n"
        summary_text += f"优惠总额: {format_currency(summary.get('total_discount', 0))}\n"
        summary_text += f"利润总额: {format_currency(summary.get('total_profit', 0))}\n"
        summary_text += f"平均客单价: {format_currency(summary.get('avg_order_value', 0))}"
        self.sales_summary_text.insert('1.0', summary_text)
        
        for item in self.sales_tree.get_children():
            self.sales_tree.delete(item)
        
        for daily in report.get('daily_data', []):
            self.sales_tree.insert('', tk.END, values=(
                daily.get('date', ''),
                daily.get('orders', 0),
                format_currency(daily.get('sales', 0)),
                format_currency(daily.get('discount', 0)),
                format_currency(daily.get('profit', 0))
            ))
        
        self._current_sales_report = report
    
    def _search_product_sales(self):
        try:
            start_date = datetime.strptime(self.product_start_date.get().strip(), '%Y-%m-%d').date()
            end_date = datetime.strptime(self.product_end_date.get().strip(), '%Y-%m-%d').date()
            top_n = int(self.top_n.get())
        except ValueError:
            messagebox.showerror("错误", "参数格式错误")
            return
        
        report = ReportController.get_product_sales_report(start_date, end_date, top_n)
        
        for item in self.product_sales_tree.get_children():
            self.product_sales_tree.delete(item)
        
        for i, product in enumerate(report.get('top_products', []), 1):
            self.product_sales_tree.insert('', tk.END, values=(
                i,
                product.get('product_name', ''),
                product.get('barcode', ''),
                product.get('quantity', 0),
                format_currency(product.get('total_sales', 0)),
                format_currency(product.get('profit', 0)),
                f"{product.get('profit_margin', 0):.1f}%"
            ))
        
        self._current_product_report = report
    
    def _search_profit_analysis(self):
        try:
            start_date = datetime.strptime(self.profit_start_date.get().strip(), '%Y-%m-%d').date()
            end_date = datetime.strptime(self.profit_end_date.get().strip(), '%Y-%m-%d').date()
        except ValueError:
            messagebox.showerror("错误", "日期格式错误，请使用 YYYY-MM-DD 格式")
            return
        
        analysis = ReportController.get_profit_analysis(start_date, end_date)
        
        self.profit_summary_text.delete('1.0', tk.END)
        summary = analysis.get('summary', {})
        summary_text = f"统计期间: {start_date} 至 {end_date}\n"
        summary_text += f"订单总数: {summary.get('total_orders', 0)} 笔\n"
        summary_text += f"销售总额: {format_currency(summary.get('total_sales', 0))}\n"
        summary_text += f"优惠总额: {format_currency(summary.get('total_discount', 0))}\n"
        summary_text += f"利润总额: {format_currency(summary.get('total_profit', 0))}\n"
        summary_text += f"综合毛利率: {summary.get('gross_margin', 0):.2f}%\n"
        summary_text += f"平均客单价: {format_currency(summary.get('avg_order_value', 0))}"
        self.profit_summary_text.insert('1.0', summary_text)
        
        for item in self.profit_tree.get_children():
            self.profit_tree.delete(item)
        
        for monthly in analysis.get('monthly_data', []):
            self.profit_tree.insert('', tk.END, values=(
                f"{monthly.get('year')}-{monthly.get('month'):02d}",
                monthly.get('orders', 0),
                format_currency(monthly.get('sales', 0)),
                format_currency(monthly.get('profit', 0)),
                f"{monthly.get('margin', 0):.2f}%"
            ))
    
    def _refresh_inventory_report(self):
        report = ReportController.get_inventory_report()
        
        self.inventory_summary_text.delete('1.0', tk.END)
        summary = report.get('summary', {})
        summary_text = f"商品总数: {summary.get('total_products', 0)} 个\n"
        summary_text += f"在售商品: {summary.get('active_products', 0)} 个\n"
        summary_text += f"库存总价值: {format_currency(summary.get('total_inventory_value', 0))}\n"
        summary_text += f"销售总价值: {format_currency(summary.get('total_selling_value', 0))}\n"
        summary_text += f"潜在利润: {format_currency(summary.get('potential_profit', 0))}\n"
        summary_text += f"库存预警: {summary.get('low_stock_count', 0)} 个 / 缺货: {summary.get('out_of_stock_count', 0)} 个"
        self.inventory_summary_text.insert('1.0', summary_text)
        
        for item in self.inventory_tree.get_children():
            self.inventory_tree.delete(item)
        
        for category in report.get('category_summary', []):
            self.inventory_tree.insert('', tk.END, values=(
                category.get('category', ''),
                category.get('product_count', 0),
                category.get('total_stock', 0),
                format_currency(category.get('inventory_value', 0)),
                format_currency(category.get('selling_value', 0)),
                format_currency(category.get('potential_profit', 0))
            ))
        
        self._current_inventory_report = report
    
    def _export_sales_report(self):
        if not hasattr(self, '_current_sales_report'):
            messagebox.showwarning("提示", "请先查询数据")
            return
        
        daily_data = self._current_sales_report.get('daily_data', [])
        if not daily_data:
            messagebox.showwarning("提示", "没有数据可导出")
            return
        
        export_data = []
        for daily in daily_data:
            export_data.append({
                '日期': daily.get('date', ''),
                '订单数': daily.get('orders', 0),
                '销售额': daily.get('sales', 0),
                '优惠额': daily.get('discount', 0),
                '利润': daily.get('profit', 0)
            })
        
        filename = f"销售报表_{date.today().strftime('%Y%m%d')}.csv"
        self._export_csv(export_data, filename, ['日期', '订单数', '销售额', '优惠额', '利润'])
    
    def _export_product_sales(self):
        if not hasattr(self, '_current_product_report'):
            messagebox.showwarning("提示", "请先查询数据")
            return
        
        products = self._current_product_report.get('all_products', [])
        if not products:
            messagebox.showwarning("提示", "没有数据可导出")
            return
        
        export_data = []
        for i, p in enumerate(products, 1):
            export_data.append({
                '排名': i,
                '商品名称': p.get('product_name', ''),
                '条码': p.get('barcode', ''),
                '销量': p.get('quantity', 0),
                '销售额': p.get('total_sales', 0),
                '利润': p.get('profit', 0),
                '毛利率': f"{p.get('profit_margin', 0):.2f}%"
            })
        
        filename = f"商品销售排行_{date.today().strftime('%Y%m%d')}.csv"
        self._export_csv(export_data, filename, ['排名', '商品名称', '条码', '销量', '销售额', '利润', '毛利率'])
    
    def _export_inventory_report(self):
        if not hasattr(self, '_current_inventory_report'):
            messagebox.showwarning("提示", "请先刷新数据")
            return
        
        categories = self._current_inventory_report.get('category_summary', [])
        if not categories:
            messagebox.showwarning("提示", "没有数据可导出")
            return
        
        export_data = []
        for c in categories:
            export_data.append({
                '分类': c.get('category', ''),
                '商品数': c.get('product_count', 0),
                '库存总量': c.get('total_stock', 0),
                '库存价值': c.get('inventory_value', 0),
                '销售价值': c.get('selling_value', 0),
                '潜在利润': c.get('potential_profit', 0)
            })
        
        filename = f"库存报表_{date.today().strftime('%Y%m%d')}.csv"
        self._export_csv(export_data, filename, ['分类', '商品数', '库存总量', '库存价值', '销售价值', '潜在利润'])
    
    def _export_csv(self, data: List[Dict], filename: str, fieldnames: List[str]):
        from config import EXPORT_DIR
        import os
        import csv
        
        filepath = filedialog.asksaveasfilename(
            defaultextension='.csv',
            initialfile=filename,
            filetypes=[('CSV文件', '*.csv'), ('所有文件', '*.*')]
        )
        
        if not filepath:
            return
        
        try:
            with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                for row in data:
                    writer.writerow({k: row.get(k, '') for k in fieldnames})
            
            messagebox.showinfo("成功", f"导出成功！\n文件: {filepath}")
        except Exception as e:
            messagebox.showerror("错误", f"导出失败: {e}")
