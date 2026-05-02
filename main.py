#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
商铺收银记账系统
实现商品入库、收银开单、优惠核销、多渠道支付、日结扎账、经营报表、利润分析等功能
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from views.main_window import MainApp
from config import APP_NAME, VERSION


def main():
    print(f"正在启动 {APP_NAME} v{VERSION}...")
    print("=" * 50)
    
    app = MainApp()
    app.mainloop()


if __name__ == '__main__':
    main()
