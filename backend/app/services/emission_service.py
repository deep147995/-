"""碳排放计算服务"""
from app.config import get_settings


def calculate_carbon_for_segment(distance_km: float, mode: str, weight_ton: float,
                                 factors: dict) -> float:
    """计算单段碳排放"""
    factor = factors.get(mode)
    if factor:
        return factor.co2_per_ton_km * distance_km * weight_ton
    return 0.062 * distance_km * weight_ton


def estimate_cbam_cost(carbon_ton: float) -> dict:
    """估算CBAM碳关税"""
    settings = get_settings()
    cbam_eur = carbon_ton * settings.cbam_carbon_price_eur
    cbam_cny = cbam_eur * settings.eur_to_cny_rate
    return {
        "carbon_ton": carbon_ton,
        "cbam_eur": cbam_eur,
        "cbam_cny": cbam_cny,
        "carbon_price_eur": settings.cbam_carbon_price_eur,
        "exchange_rate": settings.eur_to_cny_rate,
    }
