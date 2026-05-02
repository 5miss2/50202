from flask import Blueprint, render_template, request, jsonify, make_response
from flask_login import login_required, current_user
from app import db
from app.models import (
    DailySettlement, SaleOrder, SaleOrderItem, Product,
    Payment, SystemLog
)
from datetime import datetime, date, timedelta
from decimal import Decimal
from sqlalchemy import func
import io
import csv

report_bp = Blueprint('report', __name__)

@report_bp.route('/')
@login_required
def index():
    return render_template('report/index.html')

@report_bp.route('/api/sales_report')
@login_required
def api_sales_report():
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    today = date.today()
    if not start_date:
        start_date = (today - timedelta(days=30)).strftime('%Y-%m-%d')
    if not end_date:
        end_date = today.strftime('%Y-%m-%d')
    
    try:
        start = datetime.strptime(start_date, '%Y-%m-%d').date()
        end = datetime.strptime(end_date, '%Y-%m-%d').date()
    except:
        return jsonify({'error': 'Invalid date format'})
    
    settlements = DailySettlement.query.filter(
        DailySettlement.settlement_date >= start,
        DailySettlement.settlement_date <= end
    ).order_by(DailySettlement.settlement_date).all()
    
    total_orders = sum(s.total_orders for s in settlements)
    total_sales = sum(Decimal(str(s.total_sales)) for s in settlements)
    total_discount = sum(Decimal(str(s.total_discount)) for s in settlements)
    total_profit = sum(Decimal(str(s.total_profit)) for s in settlements)
    
    daily_data = []
    for s in settlements:
        daily_data.append({
            'date': s.settlement_date.strftime('%Y-%m-%d'),
            'orders': s.total_orders,
            'sales': float(s.total_sales),
            'discount': float(s.total_discount),
            'profit': float(s.total_profit)
        })
    
    payment_summary = {
        'cash': sum(Decimal(str(s.cash_amount)) for s in settlements),
        'wechat': sum(Decimal(str(s.wechat_amount)) for s in settlements),
        'alipay': sum(Decimal(str(s.alipay_amount)) for s in settlements),
        'card': sum(Decimal(str(s.card_amount)) for s in settlements),
        'credit': sum(Decimal(str(s.credit_amount)) for s in settlements)
    }
    
    return jsonify({
        'period': {
            'start_date': start_date,
            'end_date': end_date
        },
        'summary': {
            'total_orders': total_orders,
            'total_sales': float(total_sales),
            'total_discount': float(total_discount),
            'total_profit': float(total_profit),
            'avg_order_value': float(total_sales / total_orders) if total_orders > 0 else 0
        },
        'payment_summary': {k: float(v) for k, v in payment_summary.items()},
        'daily_data': daily_data
    })

@report_bp.route('/api/product_sales')
@login_required
def api_product_sales():
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    top_n = request.args.get('top_n', 50, type=int)
    
    today = date.today()
    if not start_date:
        start_date = (today - timedelta(days=30)).strftime('%Y-%m-%d')
    if not end_date:
        end_date = today.strftime('%Y-%m-%d')
    
    try:
        start = datetime.strptime(start_date, '%Y-%m-%d').date()
        end = datetime.strptime(end_date, '%Y-%m-%d').date()
    except:
        return jsonify({'error': 'Invalid date format'})
    
    product_sales = db.session.query(
        SaleOrderItem.product_id,
        SaleOrderItem.product_name,
        SaleOrderItem.barcode,
        func.sum(SaleOrderItem.quantity).label('total_quantity'),
        func.sum(SaleOrderItem.subtotal).label('total_sales'),
        func.sum(SaleOrderItem.quantity * SaleOrderItem.cost_price).label('total_cost')
    ).join(
        SaleOrder, SaleOrderItem.order_id == SaleOrder.id
    ).filter(
        func.date(SaleOrder.created_at) >= start,
        func.date(SaleOrder.created_at) <= end,
        SaleOrder.status == 'completed'
    ).group_by(
        SaleOrderItem.product_id,
        SaleOrderItem.product_name,
        SaleOrderItem.barcode
    ).order_by(
        func.sum(SaleOrderItem.subtotal).desc()
    ).limit(top_n).all()
    
    result = []
    for p in product_sales:
        total_cost = p.total_cost or Decimal('0')
        total_sales = p.total_sales or Decimal('0')
        profit = total_sales - total_cost
        margin = (profit / total_sales * 100) if total_sales > 0 else Decimal('0')
        
        result.append({
            'product_id': p.product_id,
            'product_name': p.product_name,
            'barcode': p.barcode,
            'total_quantity': p.total_quantity or 0,
            'total_sales': float(total_sales),
            'total_cost': float(total_cost),
            'profit': float(profit),
            'margin': float(margin)
        })
    
    total_quantity = sum(r['total_quantity'] for r in result)
    total_sales = sum(Decimal(str(r['total_sales'])) for r in result)
    total_profit = sum(Decimal(str(r['profit'])) for r in result)
    
    return jsonify({
        'period': {
            'start_date': start_date,
            'end_date': end_date
        },
        'summary': {
            'total_products': len(result),
            'total_quantity': total_quantity,
            'total_sales': float(total_sales),
            'total_profit': float(total_profit)
        },
        'products': result
    })

@report_bp.route('/api/profit_analysis')
@login_required
def api_profit_analysis():
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    today = date.today()
    if not start_date:
        start_date = date(today.year, 1, 1).strftime('%Y-%m-%d')
    if not end_date:
        end_date = today.strftime('%Y-%m-%d')
    
    try:
        start = datetime.strptime(start_date, '%Y-%m-%d').date()
        end = datetime.strptime(end_date, '%Y-%m-%d').date()
    except:
        return jsonify({'error': 'Invalid date format'})
    
    settlements = DailySettlement.query.filter(
        DailySettlement.settlement_date >= start,
        DailySettlement.settlement_date <= end
    ).order_by(DailySettlement.settlement_date).all()
    
    total_orders = sum(s.total_orders for s in settlements)
    total_sales = sum(Decimal(str(s.total_sales)) for s in settlements)
    total_discount = sum(Decimal(str(s.total_discount)) for s in settlements)
    total_profit = sum(Decimal(str(s.total_profit)) for s in settlements)
    
    monthly_data = {}
    for s in settlements:
        month_key = (s.settlement_date.year, s.settlement_date.month)
        if month_key not in monthly_data:
            monthly_data[month_key] = {
                'year': s.settlement_date.year,
                'month': s.settlement_date.month,
                'orders': 0,
                'sales': Decimal('0'),
                'profit': Decimal('0')
            }
        monthly_data[month_key]['orders'] += s.total_orders
        monthly_data[month_key]['sales'] += Decimal(str(s.total_sales))
        monthly_data[month_key]['profit'] += Decimal(str(s.total_profit))
    
    monthly_list = []
    for key in sorted(monthly_data.keys()):
        data = monthly_data[key]
        margin = (data['profit'] / data['sales'] * 100) if data['sales'] > 0 else Decimal('0')
        monthly_list.append({
            'year': data['year'],
            'month': data['month'],
            'orders': data['orders'],
            'sales': float(data['sales']),
            'profit': float(data['profit']),
            'margin': float(margin)
        })
    
    gross_margin = (total_profit / total_sales * 100) if total_sales > 0 else Decimal('0')
    
    return jsonify({
        'period': {
            'start_date': start_date,
            'end_date': end_date
        },
        'summary': {
            'total_orders': total_orders,
            'total_sales': float(total_sales),
            'total_discount': float(total_discount),
            'total_profit': float(total_profit),
            'gross_margin': float(gross_margin),
            'avg_order_value': float(total_sales / total_orders) if total_orders > 0 else 0
        },
        'monthly_data': monthly_list
    })

@report_bp.route('/api/inventory_report')
@login_required
def api_inventory_report():
    products = Product.query.filter_by(is_active=True).all()
    
    category_summary = {}
    total_inventory_value = Decimal('0')
    total_selling_value = Decimal('0')
    low_stock_count = 0
    out_of_stock_count = 0
    
    for p in products:
        stock = p.stock or 0
        purchase_price = Decimal(str(p.purchase_price or 0))
        selling_price = Decimal(str(p.selling_price or 0))
        
        inventory_value = stock * purchase_price
        selling_value = stock * selling_price
        
        total_inventory_value += inventory_value
        total_selling_value += selling_value
        
        if stock <= 0:
            out_of_stock_count += 1
        elif stock <= p.min_stock:
            low_stock_count += 1
        
        cat_name = p.category.name if p.category else '未分类'
        if cat_name not in category_summary:
            category_summary[cat_name] = {
                'category': cat_name,
                'product_count': 0,
                'total_stock': 0,
                'inventory_value': Decimal('0'),
                'selling_value': Decimal('0')
            }
        category_summary[cat_name]['product_count'] += 1
        category_summary[cat_name]['total_stock'] += stock
        category_summary[cat_name]['inventory_value'] += inventory_value
        category_summary[cat_name]['selling_value'] += selling_value
    
    category_list = []
    for name, data in category_summary.items():
        category_list.append({
            'category': data['category'],
            'product_count': data['product_count'],
            'total_stock': data['total_stock'],
            'inventory_value': float(data['inventory_value']),
            'selling_value': float(data['selling_value']),
            'potential_profit': float(data['selling_value'] - data['inventory_value'])
        })
    
    return jsonify({
        'summary': {
            'total_products': len(products),
            'total_inventory_value': float(total_inventory_value),
            'total_selling_value': float(total_selling_value),
            'potential_profit': float(total_selling_value - total_inventory_value),
            'low_stock_count': low_stock_count,
            'out_of_stock_count': out_of_stock_count
        },
        'category_summary': category_list
    })

@report_bp.route('/export/<report_type>')
@login_required
def export_report(report_type):
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    output = io.StringIO()
    writer = csv.writer(output)
    
    today = date.today().strftime('%Y%m%d')
    
    if report_type == 'sales':
        writer.writerow(['销售报表'])
        writer.writerow(['日期', '订单数', '销售额', '优惠额', '利润'])
        
        data = api_sales_report().json.get('daily_data', [])
        for row in data:
            writer.writerow([
                row['date'],
                row['orders'],
                row['sales'],
                row['discount'],
                row['profit']
            ])
        
        filename = f'sales_report_{today}.csv'
    
    elif report_type == 'product':
        writer.writerow(['商品销售排行'])
        writer.writerow(['排名', '商品名称', '条码', '销量', '销售额', '利润', '毛利率'])
        
        data = api_product_sales().json.get('products', [])
        for i, row in enumerate(data, 1):
            writer.writerow([
                i,
                row['product_name'],
                row['barcode'] or '',
                row['total_quantity'],
                row['total_sales'],
                row['profit'],
                f"{row['margin']:.2f}%"
            ])
        
        filename = f'product_sales_{today}.csv'
    
    else:
        return jsonify({'error': 'Invalid report type'})
    
    output.seek(0)
    response = make_response(output.getvalue())
    response.headers["Content-Disposition"] = f"attachment; filename={filename}"
    response.headers["Content-type"] = "text/csv; charset=utf-8"
    
    return response
