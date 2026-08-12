"""共享工具函数"""
from datetime import datetime


def gen_inquiry_no() -> str:
    """生成询价单号"""
    return f"INQ{datetime.now().strftime('%Y%m%d%H%M%S')}{datetime.now().microsecond % 1000:03d}"


def gen_shipment_no() -> str:
    """生成运输单号"""
    return f"SHP{datetime.now().strftime('%Y%m%d%H%M%S')}{datetime.now().microsecond % 1000:03d}"
