from decimal import Decimal
from typing import List, Dict, Any, Optional
from datetime import date, datetime, timedelta
from collections import defaultdict
from models import (
    Product, SaleOrder, SaleOrderItem, Payment,
    DailySettlement, InventoryRecord, SystemLog
)
from config import PAYMENT_METHODS


class ReportController:
    @staticmethod
    def get_sales_report(start_date: date, end_date: date) -> Dict[str, Any]:
        settlements = DailySettlement.get_by_date_range(start_date, end_date)
        
        total_orders = 0
        total_sales = Decimal('0.00')
        total_discount = Decimal('0.00')
        total_profit = Decimal('0.00')
        
        daily_data = []
        for s in settlements:
            total_orders += s['total_orders']
            total_sales += Decimal(str(s['total_sales']))
            total_discount += Decimal(str(s['total_discount']))
            total_profit += Decimal(str(s['total_profit']))
            
            daily_data.append({
                'date': s['settlement_date'],
                'orders': s['total_orders'],
                'sales': s['total_sales'],
                'discount': s['total_discount'],
                'profit': s['total_profit']
            })
        
        payment_summary = {method: Decimal('0.00') for method in PAYMENT_METHODS.keys()}
        for s in settlements:
            for method in PAYMENT_METHODS.keys():
                key = f"{method}_amount"
                if key in s and s[key]:
                    payment_summary[method] += Decimal(str(s[key]))
        
        return {
            'period': {
                'start_date': start_date,
                'end_date': end_date
            },
            'summary': {
                'total_orders': total_orders,
                'total_sales': total_sales,
                'total_discount': total_discount,
                'total_profit': total_profit,
                'avg_order_value': total_sales / total_orders if total_orders > 0 else Decimal('0.00')
            },
            'payment_summary': payment_summary,
            'daily_data': daily_data
        }

    @staticmethod
    def get_product_sales_report(start_date: date, end_date: date, 
                                  top_n: int = 20) -> Dict[str, Any]:
        orders = SaleOrder.get_by_date_range(start_date, end_date)
        
        product_sales = defaultdict(lambda: {
            'product_id': None,
            'product_name': None,
            'barcode': None,
            'quantity': 0,
            'total_sales': Decimal('0.00'),
            'total_cost': Decimal('0.00')
        })
        
        for order in orders:
            items = SaleOrderItem.get_by_order(order['id'])
            for item in items:
                pid = item['product_id']
                product_sales[pid]['product_id'] = pid
                product_sales[pid]['product_name'] = item['product_name']
                product_sales[pid]['barcode'] = item.get('barcode')
                product_sales[pid]['quantity'] += item['quantity']
                product_sales[pid]['total_sales'] += Decimal(str(item['subtotal']))
                if item.get('cost_price'):
                    product_sales[pid]['total_cost'] += Decimal(str(item['cost_price'])) * item['quantity']
        
        sales_list = list(product_sales.values())
        sales_list.sort(key=lambda x: x['total_sales'], reverse=True)
        
        for item in sales_list:
            item['profit'] = item['total_sales'] - item['total_cost']
            item['profit_margin'] = (
                (item['profit'] / item['total_sales'] * 100) 
                if item['total_sales'] > 0 else Decimal('0.00')
            )
        
        top_products = sales_list[:top_n]
        
        total_quantity = sum(p['quantity'] for p in sales_list)
        total_sales = sum(p['total_sales'] for p in sales_list)
        total_profit = sum(p['profit'] for p in sales_list)
        
        return {
            'period': {
                'start_date': start_date,
                'end_date': end_date
            },
            'summary': {
                'total_products_sold': len(sales_list),
                'total_quantity': total_quantity,
                'total_sales': total_sales,
                'total_profit': total_profit
            },
            'top_products': top_products,
            'all_products': sales_list
        }

    @staticmethod
    def get_profit_analysis(start_date: date, end_date: date) -> Dict[str, Any]:
        settlements = DailySettlement.get_by_date_range(start_date, end_date)
        
        total_sales = Decimal('0.00')
        total_profit = Decimal('0.00')
        total_discount = Decimal('0.00')
        total_orders = 0
        
        monthly_data = defaultdict(lambda: {
            'sales': Decimal('0.00'),
            'profit': Decimal('0.00'),
            'orders': 0
        })
        
        for s in settlements:
            s_date = date.fromisoformat(s['settlement_date'])
            month_key = (s_date.year, s_date.month)
            
            total_sales += Decimal(str(s['total_sales']))
            total_profit += Decimal(str(s['total_profit']))
            total_discount += Decimal(str(s['total_discount']))
            total_orders += s['total_orders']
            
            monthly_data[month_key]['sales'] += Decimal(str(s['total_sales']))
            monthly_data[month_key]['profit'] += Decimal(str(s['total_profit']))
            monthly_data[month_key]['orders'] += s['total_orders']
        
        gross_margin = (
            (total_profit / total_sales * 100) 
            if total_sales > 0 else Decimal('0.00')
        )
        
        monthly_list = []
        for (year, month), data in sorted(monthly_data.items()):
            monthly_list.append({
                'year': year,
                'month': month,
                'sales': data['sales'],
                'profit': data['profit'],
                'orders': data['orders'],
                'margin': (
                    (data['profit'] / data['sales'] * 100) 
                    if data['sales'] > 0 else Decimal('0.00')
                )
            })
        
        return {
            'period': {
                'start_date': start_date,
                'end_date': end_date
            },
            'summary': {
                'total_sales': total_sales,
                'total_profit': total_profit,
                'total_discount': total_discount,
                'total_orders': total_orders,
                'gross_margin': gross_margin,
                'avg_order_value': total_sales / total_orders if total_orders > 0 else Decimal('0.00')
            },
            'monthly_data': monthly_list
        }

    @staticmethod
    def get_inventory_report() -> Dict[str, Any]:
        products = Product.get_all_with_category()
        
        total_inventory_value = Decimal('0.00')
        total_selling_value = Decimal('0.00')
        low_stock_count = 0
        out_of_stock_count = 0
        
        category_summary = defaultdict(lambda: {
            'count': 0,
            'stock': 0,
            'inventory_value': Decimal('0.00'),
            'selling_value': Decimal('0.00')
        })
        
        for p in products:
            stock = p['stock'] or 0
            purchase_price = Decimal(str(p.get('purchase_price') or 0))
            selling_price = Decimal(str(p.get('selling_price') or 0))
            
            inventory_value = stock * purchase_price
            selling_value = stock * selling_price
            
            total_inventory_value += inventory_value
            total_selling_value += selling_value
            
            if stock <= 0:
                out_of_stock_count += 1
            elif stock <= p.get('min_stock', 10):
                low_stock_count += 1
            
            cat_name = p.get('category_name') or '未分类'
            category_summary[cat_name]['count'] += 1
            category_summary[cat_name]['stock'] += stock
            category_summary[cat_name]['inventory_value'] += inventory_value
            category_summary[cat_name]['selling_value'] += selling_value
        
        category_list = []
        for name, data in category_summary.items():
            category_list.append({
                'category': name,
                'product_count': data['count'],
                'total_stock': data['stock'],
                'inventory_value': data['inventory_value'],
                'selling_value': data['selling_value'],
                'potential_profit': data['selling_value'] - data['inventory_value']
            })
        
        return {
            'summary': {
                'total_products': len(products),
                'active_products': sum(1 for p in products if p.get('is_active')),
                'total_inventory_value': total_inventory_value,
                'total_selling_value': total_selling_value,
                'potential_profit': total_selling_value - total_inventory_value,
                'low_stock_count': low_stock_count,
                'out_of_stock_count': out_of_stock_count
            },
            'category_summary': category_list
        }

    @staticmethod
    def get_daily_summary(report_date: date = None) -> Dict[str, Any]:
        if report_date is None:
            report_date = date.today()
        
        settlement = DailySettlement.get_by_date(report_date)
        
        if settlement:
            return {
                'date': report_date,
                'is_settled': True,
                'total_orders': settlement['total_orders'],
                'total_sales': settlement['total_sales'],
                'total_discount': settlement['total_discount'],
                'total_profit': settlement['total_profit'],
                'payment_summary': {
                    'cash': settlement['cash_amount'],
                    'wechat': settlement['wechat_amount'],
                    'alipay': settlement['alipay_amount'],
                    'card': settlement['card_amount'],
                    'credit': settlement['credit_amount']
                }
            }
        
        from controllers.settlement_controller import SettlementController
        summary = SettlementController.get_unsettled_summary(report_date)
        
        return {
            'date': report_date,
            'is_settled': False,
            'total_orders': summary['total_orders'],
            'total_sales': summary['total_sales'],
            'total_discount': summary['total_discount'],
            'payment_summary': summary['payment_totals']
        }

    @staticmethod
    def export_to_csv(data: List[Dict[str, Any]], filename: str, 
                      fieldnames: List[str] = None) -> str:
        import csv
        from config import EXPORT_DIR
        import os
        
        if not data:
            raise ValueError("没有数据可导出")
        
        if fieldnames is None:
            fieldnames = list(data[0].keys())
        
        filepath = os.path.join(EXPORT_DIR, filename)
        
        with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for row in data:
                writer.writerow({k: row.get(k, '') for k in fieldnames})
        
        return filepath
