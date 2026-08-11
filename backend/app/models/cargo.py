"""货物品类模型"""
from sqlalchemy import Column, Integer, String, Float, Boolean
from app.database import Base


class CargoCategory(Base):
    __tablename__ = "cargo_categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), nullable=False)
    category_code = Column(String(20), unique=True, nullable=False)
    default_value_per_ton = Column(Float, nullable=False)
    damage_tolerance = Column(Float, default=0.01)
    compatible_modes = Column(String(20), default="R,T,W")
    stacking_factor = Column(Float, default=1.0)
    is_hazardous = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "category_code": self.category_code,
            "default_value_per_ton": self.default_value_per_ton,
            "damage_tolerance": self.damage_tolerance,
            "compatible_modes": self.compatible_modes,
            "is_hazardous": self.is_hazardous,
        }
