from app.routes.auth import auth_bp
from app.routes.main import main_bp
from app.routes.product import product_bp
from app.routes.sale import sale_bp
from app.routes.inventory import inventory_bp
from app.routes.settlement import settlement_bp
from app.routes.report import report_bp

__all__ = [
    'auth_bp', 'main_bp', 'product_bp', 'sale_bp',
    'inventory_bp', 'settlement_bp', 'report_bp'
]
