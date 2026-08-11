"""运单服务"""
import hashlib
import json
from datetime import datetime
import random


def generate_waybill_no() -> str:
    """生成运单号"""
    now = datetime.now()
    return f"WB{now.strftime('%Y%m%d%H%M')}{random.randint(100, 999)}"


def compute_blockchain_hash(content: dict) -> str:
    """计算模拟区块链哈希 (SHA-256)"""
    content_str = json.dumps(content, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(content_str.encode("utf-8")).hexdigest()


def verify_waybill_hash(stored_hash: str, content: dict) -> bool:
    """验证运单哈希"""
    computed = compute_blockchain_hash(content)
    return computed == stored_hash
