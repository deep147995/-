"""运输方式与碳排放因子模型"""
from sqlalchemy import Column, Integer, String, Float, Boolean, Date
from app.database import Base


class TransportMode(Base):
    __tablename__ = "transport_modes"

    id = Column(Integer, primary_key=True, index=True)
    mode_code = Column(String(10), unique=True, nullable=False)
    mode_name = Column(String(50), nullable=False)
    base_cost_per_km_ton = Column(Float, nullable=False)
    avg_speed_kmh = Column(Float, nullable=False)
    damage_rate_per_mil = Column(Float, default=0)   # 货损率(‰/km)
    carbon_factor_kg = Column(Float, default=0)       # kgCO₂/吨·km
    capacity_per_unit = Column(Float, default=0)
    reliability = Column(Float, default=0.95)
    is_active = Column(Boolean, default=True)

    def to_dict(self):
        return {
            "id": self.id,
            "mode_code": self.mode_code,
            "mode_name": self.mode_name,
            "base_cost_per_km_ton": self.base_cost_per_km_ton,
            "avg_speed_kmh": self.avg_speed_kmh,
            "damage_rate_per_mil": self.damage_rate_per_mil,
            "carbon_factor_kg": self.carbon_factor_kg,
            "capacity_per_unit": self.capacity_per_unit,
            "reliability": self.reliability,
        }


class EmissionFactor(Base):
    __tablename__ = "emission_factors"

    id = Column(Integer, primary_key=True, index=True)
    mode_code = Column(String(10), nullable=False)
    fuel_type = Column(String(30), default="diesel")
    co2_per_ton_km = Column(Float, nullable=False)
    energy_mj_per_ton_km = Column(Float, default=0)
    cbam_eur_per_ton_co2 = Column(Float, default=85.0)
    effective_date = Column(Date)

    def to_dict(self):
        return {
            "id": self.id,
            "mode_code": self.mode_code,
            "fuel_type": self.fuel_type,
            "co2_per_ton_km": self.co2_per_ton_km,
            "energy_mj_per_ton_km": self.energy_mj_per_ton_km,
            "cbam_eur_per_ton_co2": self.cbam_eur_per_ton_co2,
        }
