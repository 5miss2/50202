import tkinter as tk
from tkinter import ttk, messagebox
from decimal import Decimal
from datetime import date, datetime, timedelta
from typing import Dict, Any, List
from controllers.settlement_controller import SettlementController
from models import DailySettlement, Payment
from utils.helpers import format_currency
from config import PAYMENT_METHODS


class SettlementView(ttk.Frame):
    def __init__(self, parent, current_user: Dict[str, Any] = None):
        super().__init__(parent)
        self.current_user = current_user
        self._create_widgets()
    
    def _create_widgets(self):
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self._create_today_settlement_tab()
        self._create_settlement_records_tab()
    
    def _create_today_settlement_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="今日扎账")
        
        info_frame = ttk.LabelFrame(frame, text="今日数据", padding=20)
        info_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        self.summary_text = tk.Text(info_frame, width=60, height=15, font=('Consolas', 11))
        self.summary_text.pack(fill=tk.BOTH, expand=True)
        
        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill=tk.X, padx=20, pady=20)
        
        ttk.Button(btn_frame, text="刷新数据", command=self._refresh_today_summary).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="执行扎账", command=self._perform_settlement, style='Accent.TButton').pack(side=tk.RIGHT, padx=5)
        
        self._refresh_today_summary()
    
    def _create_settlement_records_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="扎账记录")
        
        filter_frame = ttk.LabelFrame(frame, text="查询条件", padding=10)
        filter_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(filter_frame, text="开始日期:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.settle_start_date = ttk.Entry(filter_frame, width=12)
        self.settle_start_date.grid(row=0, column=1, sticky=tk.W, pady=5, padx=5)
        self.settle_start_date.insert(0, (date.today() - timedelta(days=30)).strftime('%Y-%m-%d'))
        
        ttk.Label(filter_frame, text="结束日期:").grid(row=0, column=2, sticky=tk.W, pady=5, padx=(20, 0))
        self.settle_end_date = ttk.Entry(filter_frame, width=12)
        self.settle_end_date.grid(row=0, column=3, sticky=tk.W, pady=5, padx=5)
        self.settle_end_date.insert(0, date.today().strftime('%Y-%m-%d'))
        
        ttk.Button(filter_frame, text="查询", command=self._search_settlements).grid(row=0, column=4, pady=5, padx=20)
        
        list_frame = ttk.LabelFrame(frame, text="扎账记录列表", padding=10)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        columns = ('settlement_date', 'total_orders', 'total_sales', 'total_profit', 
                   'cash', 'wechat', 'alipay', 'card', 'credit', 'is_locked')
        self.settlements_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=15)
        
        self.settlements_tree.heading('settlement_date', text='扎账日期')
        self.settlements_tree.heading('total_orders', text='订单数')
        self.settlements_tree.heading('total_sales', text='销售额')
        self.settlements_tree.heading('total_profit', text='利润')
        self.settlements_tree.heading('cash', text='现金')
        self.settlements_tree.heading('wechat', text='微信')
        self.settlements_tree.heading('alipay', text='支付宝')
        self.settlements_tree.heading('card', text='银行卡')
        self.settlements_tree.heading('credit', text='赊账')
        self.settlements_tree.heading('is_locked', text='状态')
        
        self.settlements_tree.column('settlement_date', width=100)
        self.settlements_tree.column('total_orders', width=70)
        self.settlements_tree.column('total_sales', width=100)
        self.settlements_tree.column('total_profit', width=100)
        self.settlements_tree.column('cash', width=90)
        self.settlements_tree.column('wechat', width=90)
        self.settlements_tree.column('alipay', width=90)
        self.settlements_tree.column('card', width=90)
        self.settlements_tree.column('credit', width=90)
        self.settlements_tree.column('is_locked', width=70)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.settlements_tree.yview)
        self.settlements_tree.configure(yscrollcommand=scrollbar.set)
        
        self.settlements_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.settlements_tree.bind('<Double-1>', self._show_settlement_detail)
        
        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(btn_frame, text="查看详情", command=self._show_settlement_detail).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="锁定扎账", command=self._lock_settlement).pack(side=tk.LEFT, padx=5)
        
        self._search_settlements()
    
    def _refresh_today_summary(self):
        summary = SettlementController.get_unsettled_summary()
        settlement = DailySettlement.get_by_date(date.today())
        
        self.summary_text.delete('1.0', tk.END)
        
        if settlement:
            self._display_settlement_summary(settlement, True)
        else:
            self._display_unsettled_summary(summary)
    
    def _display_unsettled_summary(self, summary: Dict[str, Any]):
        text = f"{'='*50}\n"
        text += f"{' 今日未扎账数据 ':^50}\n"
        text += f"{'='*50}\n\n"
        
        text += f"统计日期: {summary['date']}\n\n"
        text += f"订单数量: {summary['total_orders']} 笔\n"
        text += f"销售总额: {format_currency(summary['total_sales'])}\n"
        text += f"优惠总额: {format_currency(summary['total_discount'])}\n\n"
        
        text += f"{'-'*50}\n"
        text += f"{' 支付方式汇总 ':^50}\n"
        text += f"{'-'*50}\n\n"
        
        payment_totals = summary.get('payment_totals', {})
        for method, name in PAYMENT_METHODS.items():
            amount = payment_totals.get(method, Decimal('0.00'))
            text += f"{name}: {format_currency(amount)}\n"
        
        text += f"\n{'='*50}\n"
        text += "状态: 尚未扎账，请点击\"执行扎账\"完成今日结算\n"
        text += f"{'='*50}\n"
        
        self.summary_text.insert('1.0', text)
    
    def _display_settlement_summary(self, settlement: Dict[str, Any], is_locked: bool):
        text = f"{'='*50}\n"
        text += f"{' 今日已扎账数据 ':^50}\n"
        text += f"{'='*50}\n\n"
        
        text += f"扎账日期: {settlement['settlement_date']}\n\n"
        text += f"订单数量: {settlement['total_orders']} 笔\n"
        text += f"销售总额: {format_currency(settlement['total_sales'])}\n"
        text += f"优惠总额: {format_currency(settlement['total_discount'])}\n"
        text += f"利润总额: {format_currency(settlement['total_profit'])}\n\n"
        
        if settlement['total_sales'] > 0:
            margin = (Decimal(str(settlement['total_profit'])) / Decimal(str(settlement['total_sales']))) * 100
            text += f"毛利率: {margin:.2f}%\n\n"
        
        text += f"{'-'*50}\n"
        text += f"{' 支付方式汇总 ':^50}\n"
        text += f"{'-'*50}\n\n"
        
        for method, name in PAYMENT_METHODS.items():
            key = f"{method}_amount"
            amount = settlement.get(key, Decimal('0.00'))
            text += f"{name}: {format_currency(amount)}\n"
        
        status_text = "已锁定" if settlement.get('is_locked') else "未锁定"
        text += f"\n{'='*50}\n"
        text += f"状态: {status_text}\n"
        text += f"{'='*50}\n"
        
        self.summary_text.insert('1.0', text)
    
    def _perform_settlement(self):
        today = date.today()
        existing = DailySettlement.get_by_date(today)
        
        if existing:
            if existing.get('is_locked'):
                messagebox.showwarning("提示", "今日已扎账并锁定，无法重复操作")
                return
            else:
                if not messagebox.askyesno("确认", "今日已扎账，是否重新扎账？"):
                    return
        
        if not messagebox.askyesno("确认", "确定要执行今日扎账吗？"):
            return
        
        operator = self.current_user.get('username') if self.current_user else None
        
        try:
            settlement = SettlementController.perform_settlement(today, operator)
            messagebox.showinfo("成功", f"扎账完成！\n订单数: {settlement['total_orders']}\n销售额: {format_currency(settlement['total_sales'])}")
            self._refresh_today_summary()
            self._search_settlements()
        except ValueError as e:
            messagebox.showerror("错误", str(e))
    
    def _search_settlements(self):
        try:
            start_date = datetime.strptime(self.settle_start_date.get().strip(), '%Y-%m-%d').date()
            end_date = datetime.strptime(self.settle_end_date.get().strip(), '%Y-%m-%d').date()
        except ValueError:
            messagebox.showerror("错误", "日期格式错误，请使用 YYYY-MM-DD 格式")
            return
        
        settlements = SettlementController.get_settlements_by_date(start_date, end_date)
        
        for item in self.settlements_tree.get_children():
            self.settlements_tree.delete(item)
        
        for s in settlements:
            status = "已锁定" if s.get('is_locked') else "未锁定"
            self.settlements_tree.insert('', tk.END, iid=s['id'], values=(
                s['settlement_date'],
                s['total_orders'],
                format_currency(s['total_sales']),
                format_currency(s['total_profit']),
                format_currency(s.get('cash_amount', 0)),
                format_currency(s.get('wechat_amount', 0)),
                format_currency(s.get('alipay_amount', 0)),
                format_currency(s.get('card_amount', 0)),
                format_currency(s.get('credit_amount', 0)),
                status
            ))
    
    def _show_settlement_detail(self, event=None):
        selection = self.settlements_tree.selection()
        if not selection:
            messagebox.showwarning("提示", "请先选择扎账记录")
            return
        
        settlement_id = int(selection[0])
        detail = SettlementController.get_settlement_details(settlement_id)
        
        if not detail:
            messagebox.showerror("错误", "扎账记录不存在")
            return
        
        settlement = detail['settlement']
        orders = detail.get('orders', [])
        
        detail_window = tk.Toplevel(self)
        detail_window.title(f"扎账详情 - {settlement['settlement_date']}")
        detail_window.geometry("700x600")
        detail_window.transient(self)
        
        info_frame = ttk.LabelFrame(detail_window, text="扎账信息", padding=10)
        info_frame.pack(fill=tk.X, padx=10, pady=5)
        
        info_text = f"扎账日期: {settlement['settlement_date']}\n"
        info_text += f"订单数量: {settlement['total_orders']} 笔\n"
        info_text += f"销售总额: {format_currency(settlement['total_sales'])}\n"
        info_text += f"优惠总额: {format_currency(settlement['total_discount'])}\n"
        info_text += f"利润总额: {format_currency(settlement['total_profit'])}\n"
        info_text += f"操作员: {settlement.get('operator', '')}\n"
        info_text += f"扎账时间: {settlement['created_at']}"
        
        ttk.Label(info_frame, text=info_text, justify=tk.LEFT).pack(anchor=tk.W)
        
        payment_frame = ttk.LabelFrame(detail_window, text="支付方式", padding=10)
        payment_frame.pack(fill=tk.X, padx=10, pady=5)
        
        payment_text = ""
        for method, name in PAYMENT_METHODS.items():
            key = f"{method}_amount"
            amount = settlement.get(key, Decimal('0.00'))
            payment_text += f"{name}: {format_currency(amount)}    "
        
        ttk.Label(payment_frame, text=payment_text).pack(anchor=tk.W)
        
        orders_frame = ttk.LabelFrame(detail_window, text="订单列表", padding=10)
        orders_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        columns = ('order_no', 'created_at', 'total_amount', 'status')
        tree = ttk.Treeview(orders_frame, columns=columns, show='headings', height=10)
        
        tree.heading('order_no', text='订单号')
        tree.heading('created_at', text='时间')
        tree.heading('total_amount', text='金额')
        tree.heading('status', text='状态')
        
        tree.column('order_no', width=180)
        tree.column('created_at', width=180)
        tree.column('total_amount', width=120)
        tree.column('status', width=80)
        
        scrollbar = ttk.Scrollbar(orders_frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        status_map = {'completed': '已完成', 'voided': '已作废', 'pending': '待支付'}
        
        for o in orders:
            tree.insert('', tk.END, values=(
                o['order_no'],
                o['created_at'],
                format_currency(o['total_amount']),
                status_map.get(o.get('status', 'completed'), '未知')
            ))
    
    def _lock_settlement(self):
        selection = self.settlements_tree.selection()
        if not selection:
            messagebox.showwarning("提示", "请先选择扎账记录")
            return
        
        settlement_id = int(selection[0])
        settlement = DailySettlement.get_by_id(settlement_id)
        
        if not settlement:
            messagebox.showerror("错误", "扎账记录不存在")
            return
        
        if settlement.get('is_locked'):
            messagebox.showinfo("提示", "该扎账记录已锁定")
            return
        
        if not messagebox.askyesno("确认", f"确定要锁定 {settlement['settlement_date']} 的扎账记录吗？\n锁定后将无法修改！"):
            return
        
        operator = self.current_user.get('username') if self.current_user else None
        
        try:
            SettlementController.lock_settlement(settlement_id, operator)
            messagebox.showinfo("成功", "扎账记录已锁定")
            self._search_settlements()
            self._refresh_today_summary()
        except Exception as e:
            messagebox.showerror("错误", str(e))
