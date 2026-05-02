from decimal import Decimal
from typing import List, Dict, Any, Optional
from datetime import date, datetime, timedelta
from models import DailySettlement, SaleOrder, Payment, SystemLog
from config import PAYMENT_METHODS


class SettlementController:
    @staticmethod
    def perform_settlement(settlement_date: date = None, operator: str = None) -> Dict[str, Any]:
        if settlement_date is None:
            settlement_date = date.today()
        
        settlement = DailySettlement.create_settlement(settlement_date, operator)
        
        SystemLog.log(
            log_type='settlement',
            action='create',
            details=f"完成日结扎账: {settlement_date}, 订单数: {settlement['total_orders']}, 销售额: {settlement['total_sales']}",
            operator=operator
        )
        
        return settlement

    @staticmethod
    def lock_settlement(settlement_id: int, operator: str = None) -> bool:
        settlement = DailySettlement.get_by_id(settlement_id)
        if not settlement:
            raise ValueError(f"扎账记录不存在: {settlement_id}")
        
        result = DailySettlement.lock_settlement(settlement_id)
        
        if result:
            SystemLog.log(
                log_type='settlement',
                action='lock',
                details=f"锁定扎账: {settlement['settlement_date']}",
                operator=operator
            )
        
        return result

    @staticmethod
    def get_settlement(settlement_id: int = None, settlement_date: date = None) -> Optional[Dict[str, Any]]:
        if settlement_id:
            return DailySettlement.get_by_id(settlement_id)
        elif settlement_date:
            return DailySettlement.get_by_date(settlement_date)
        return None

    @staticmethod
    def get_settlements_by_date(start_date: date, end_date: date) -> List[Dict[str, Any]]:
        return DailySettlement.get_by_date_range(start_date, end_date)

    @staticmethod
    def get_today_settlement() -> Optional[Dict[str, Any]]:
        today = date.today()
        return DailySettlement.get_by_date(today)

    @staticmethod
    def get_unsettled_summary(date: date = None) -> Dict[str, Any]:
        if date is None:
            date = date.today()
        
        orders = SaleOrder.get_unsettled_orders(date)
        
        total_orders = len(orders)
        total_sales = Decimal('0.00')
        total_discount = Decimal('0.00')
        
        payment_totals = {method: Decimal('0.00') for method in PAYMENT_METHODS.keys()}
        
        for order in orders:
            total_sales += Decimal(str(order['total_amount']))
            total_discount += Decimal(str(order['discount_amount']))
            
            payments = Payment.get_by_order(order['id'])
            for payment in payments:
                method = payment['payment_method']
                if method in payment_totals:
                    payment_totals[method] += Decimal(str(payment['amount']))
        
        return {
            'date': date,
            'total_orders': total_orders,
            'total_sales': total_sales,
            'total_discount': total_discount,
            'payment_totals': payment_totals,
            'is_settled': bool(DailySettlement.get_by_date(date))
        }

    @staticmethod
    def get_settlement_details(settlement_id: int) -> Dict[str, Any]:
        settlement = DailySettlement.get_by_id(settlement_id)
        if not settlement:
            raise ValueError(f"扎账记录不存在: {settlement_id}")
        
        orders = SaleOrder.get_by_date_range(
            date.fromisoformat(settlement['settlement_date']),
            date.fromisoformat(settlement['settlement_date'])
        )
        
        return {
            'settlement': settlement,
            'orders': orders
        }

    @staticmethod
    def get_monthly_summary(year: int, month: int) -> Dict[str, Any]:
        start_date = date(year, month, 1)
        if month == 12:
            end_date = date(year + 1, 1, 1) - timedelta(days=1)
        else:
            end_date = date(year, month + 1, 1) - timedelta(days=1)
        
        settlements = DailySettlement.get_by_date_range(start_date, end_date)
        
        total_orders = 0
        total_sales = Decimal('0.00')
        total_discount = Decimal('0.00')
        total_profit = Decimal('0.00')
        
        payment_totals = {method: Decimal('0.00') for method in PAYMENT_METHODS.keys()}
        
        for s in settlements:
            total_orders += s['total_orders']
            total_sales += Decimal(str(s['total_sales']))
            total_discount += Decimal(str(s['total_discount']))
            total_profit += Decimal(str(s['total_profit']))
            
            for method in PAYMENT_METHODS.keys():
                key = f"{method}_amount"
                if key in s and s[key]:
                    payment_totals[method] += Decimal(str(s[key]))
        
        return {
            'year': year,
            'month': month,
            'total_orders': total_orders,
            'total_sales': total_sales,
            'total_discount': total_discount,
            'total_profit': total_profit,
            'payment_totals': payment_totals,
            'settlements_count': len(settlements)
        }
