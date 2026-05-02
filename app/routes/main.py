from flask import Blueprint, render_template, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import Product, SaleOrder, DailySettlement, InventoryRecord
from datetime import date, datetime, timedelta
from sqlalchemy import func

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
@login_required
def index():
    today = date.today()
    
    today_settlement = DailySettlement.query.filter_by(settlement_date=today).first()
    
    total_products = Product.query.filter_by(is_active=True).count()
    low_stock_products = Product.query.filter(
        Product.is_active == True,
        Product.stock <= Product.min_stock
    ).count()
    
    today_orders = SaleOrder.query.filter(
        func.date(SaleOrder.created_at) == today,
        SaleOrder.status == 'completed'
    ).count()
    
    today_sales = db.session.query(func.sum(SaleOrder.total_amount)).filter(
        func.date(SaleOrder.created_at) == today,
        SaleOrder.status == 'completed'
    ).scalar() or 0
    
    last_30_days = today - timedelta(days=30)
    monthly_sales = db.session.query(
        func.date(SaleOrder.created_at).label('date'),
        func.sum(SaleOrder.total_amount).label('total')
    ).filter(
        SaleOrder.created_at >= last_30_days,
        SaleOrder.status == 'completed'
    ).group_by(func.date(SaleOrder.created_at)).all()
    
    sales_data = []
    for i in range(29, -1, -1):
        d = today - timedelta(days=i)
        sales_data.append({
            'date': d.strftime('%m-%d'),
            'total': 0
        })
    
    for s in monthly_sales:
        date_str = s.date.strftime('%m-%d')
        for d in sales_data:
            if d['date'] == date_str:
                d['total'] = float(s.total) if s.total else 0
                break
    
    recent_orders = SaleOrder.query.filter(
        SaleOrder.status == 'completed'
    ).order_by(SaleOrder.created_at.desc()).limit(10).all()
    
    return render_template(
        'index.html',
        today=today,
        today_settlement=today_settlement,
        total_products=total_products,
        low_stock_products=low_stock_products,
        today_orders=today_orders,
        today_sales=today_sales,
        sales_data=sales_data,
        recent_orders=recent_orders
    )

@main_bp.route('/api/dashboard_stats')
@login_required
def dashboard_stats():
    today = date.today()
    
    total_products = Product.query.filter_by(is_active=True).count()
    low_stock_products = Product.query.filter(
        Product.is_active == True,
        Product.stock <= Product.min_stock
    ).count()
    
    today_orders = SaleOrder.query.filter(
        func.date(SaleOrder.created_at) == today,
        SaleOrder.status == 'completed'
    ).count()
    
    today_sales = db.session.query(func.sum(SaleOrder.total_amount)).filter(
        func.date(SaleOrder.created_at) == today,
        SaleOrder.status == 'completed'
    ).scalar() or 0
    
    return jsonify({
        'total_products': total_products,
        'low_stock_products': low_stock_products,
        'today_orders': today_orders,
        'today_sales': float(today_sales)
    })
