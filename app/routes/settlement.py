from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import (
    DailySettlement, SaleOrder, Payment, SystemLog
)
from datetime import datetime, date, timedelta
from decimal import Decimal
from sqlalchemy import func

settlement_bp = Blueprint('settlement', __name__)

@settlement_bp.route('/')
@login_required
def index():
    today = date.today()
    today_settlement = DailySettlement.query.filter_by(settlement_date=today).first()
    
    return render_template(
        'settlement/today.html',
        today=today,
        today_settlement=today_settlement
    )

@settlement_bp.route('/api/today_summary')
@login_required
def api_today_summary():
    today = date.today()
    settlement = DailySettlement.query.filter_by(settlement_date=today).first()
    
    if settlement:
        return jsonify({
            'is_settled': True,
            'settlement': settlement.to_dict()
        })
    
    unsettled_orders = SaleOrder.query.filter(
        func.date(SaleOrder.created_at) == today,
        SaleOrder.settlement_id == None,
        SaleOrder.status == 'completed'
    ).all()
    
    total_orders = len(unsettled_orders)
    total_sales = sum(Decimal(str(o.total_amount)) for o in unsettled_orders)
    total_discount = sum(Decimal(str(o.discount_amount)) for o in unsettled_orders)
    
    payment_totals = {
        'cash': Decimal('0'),
        'wechat': Decimal('0'),
        'alipay': Decimal('0'),
        'card': Decimal('0'),
        'credit': Decimal('0')
    }
    
    for order in unsettled_orders:
        payments = Payment.query.filter_by(order_id=order.id).all()
        for p in payments:
            if p.payment_method in payment_totals:
                payment_totals[p.payment_method] += Decimal(str(p.amount))
    
    return jsonify({
        'is_settled': False,
        'today': today.strftime('%Y-%m-%d'),
        'total_orders': total_orders,
        'total_sales': float(total_sales),
        'total_discount': float(total_discount),
        'payment_totals': {k: float(v) for k, v in payment_totals.items()}
    })

@settlement_bp.route('/perform', methods=['POST'])
@login_required
def perform_settlement():
    today = date.today()
    
    try:
        existing = DailySettlement.query.filter_by(settlement_date=today).first()
        
        if existing:
            if existing.is_locked:
                return jsonify({'success': False, 'message': '今日已扎账并锁定，无法重复操作'})
        
        unsettled_orders = SaleOrder.query.filter(
            func.date(SaleOrder.created_at) == today,
            SaleOrder.settlement_id == None,
            SaleOrder.status == 'completed'
        ).all()
        
        total_orders = len(unsettled_orders)
        total_sales = Decimal('0')
        total_discount = Decimal('0')
        total_profit = Decimal('0')
        
        payment_totals = {
            'cash': Decimal('0'),
            'wechat': Decimal('0'),
            'alipay': Decimal('0'),
            'card': Decimal('0'),
            'credit': Decimal('0')
        }
        
        for order in unsettled_orders:
            total_sales += Decimal(str(order.total_amount))
            total_discount += Decimal(str(order.discount_amount))
            
            for item in order.items:
                if item.cost_price:
                    profit = (item.unit_price - item.cost_price) * item.quantity
                    total_profit += profit
            
            payments = Payment.query.filter_by(order_id=order.id).all()
            for p in payments:
                if p.payment_method in payment_totals:
                    payment_totals[p.payment_method] += Decimal(str(p.amount))
        
        if existing:
            settlement = existing
            settlement.total_orders = total_orders
            settlement.total_sales = total_sales
            settlement.total_discount = total_discount
            settlement.total_profit = total_profit
            settlement.cash_amount = payment_totals['cash']
            settlement.wechat_amount = payment_totals['wechat']
            settlement.alipay_amount = payment_totals['alipay']
            settlement.card_amount = payment_totals['card']
            settlement.credit_amount = payment_totals['credit']
            settlement.operator_id = current_user.id
        else:
            settlement = DailySettlement(
                settlement_date=today,
                total_orders=total_orders,
                total_sales=total_sales,
                total_discount=total_discount,
                total_profit=total_profit,
                cash_amount=payment_totals['cash'],
                wechat_amount=payment_totals['wechat'],
                alipay_amount=payment_totals['alipay'],
                card_amount=payment_totals['card'],
                credit_amount=payment_totals['credit'],
                operator_id=current_user.id
            )
            db.session.add(settlement)
        
        db.session.flush()
        
        for order in unsettled_orders:
            order.settlement_id = settlement.id
        
        log = SystemLog(
            type='settlement',
            action='create',
            details=f'完成日结扎账: {today}, 订单数: {total_orders}, 销售额: {total_sales}',
            operator_id=current_user.id
        )
        db.session.add(log)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': '扎账成功',
            'settlement': settlement.to_dict()
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)})

@settlement_bp.route('/records')
@login_required
def records():
    return render_template('settlement/records.html')

@settlement_bp.route('/api/records')
@login_required
def api_records():
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    query = DailySettlement.query.order_by(DailySettlement.settlement_date.desc())
    
    if start_date:
        try:
            start = datetime.strptime(start_date, '%Y-%m-%d').date()
            query = query.filter(DailySettlement.settlement_date >= start)
        except:
            pass
    
    if end_date:
        try:
            end = datetime.strptime(end_date, '%Y-%m-%d').date()
            query = query.filter(DailySettlement.settlement_date <= end)
        except:
            pass
    
    settlements = query.limit(100).all()
    return jsonify([s.to_dict() for s in settlements])

@settlement_bp.route('/api/detail/<int:settlement_id>')
@login_required
def api_detail(settlement_id):
    settlement = DailySettlement.query.get_or_404(settlement_id)
    
    settlement_dict = settlement.to_dict()
    settlement_dict['orders'] = [o.to_dict() for o in settlement.orders]
    
    return jsonify(settlement_dict)

@settlement_bp.route('/lock/<int:settlement_id>', methods=['POST'])
@login_required
def lock_settlement(settlement_id):
    settlement = DailySettlement.query.get_or_404(settlement_id)
    
    try:
        if settlement.is_locked:
            return jsonify({'success': False, 'message': '该扎账记录已锁定'})
        
        settlement.is_locked = True
        
        log = SystemLog(
            type='settlement',
            action='lock',
            details=f'锁定扎账: {settlement.settlement_date}',
            operator_id=current_user.id
        )
        db.session.add(log)
        db.session.commit()
        
        return jsonify({'success': True, 'message': '扎账记录已锁定'})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)})
