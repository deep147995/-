"""应用配置 - 基于pydantic-settings"""
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    app_name: str = "有色金属多式联运智能决策与调度平台"
    app_version: str = "1.0.0"
    debug: bool = True

    # 数据库 (默认SQLite便于快速启动，生产用PostgreSQL)
    database_url: str = "sqlite:///./nonferrous_logistics.db"

    # CORS
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # GA算法默认参数
    ga_pop_size: int = 100
    ga_max_generations: int = 200
    ga_crossover_rate: float = 0.80
    ga_mutation_rate: float = 0.15
    ga_elite_count: int = 5
    ga_tournament_size: int = 3
    ga_stagnation_limit: int = 30

    # 成本参数权重 (对应公式4.1-4.7)
    time_penalty_weight: float = 1.2      # 时间惩罚权重 α
    damage_value_rate: float = 0.05       # 货损价值折算系数
    congestion_penalty_factor: float = 1.5 # 拥堵惩罚因子

    # CBAM碳价 (EUR/ton CO₂)
    cbam_carbon_price_eur: float = 85.0
    eur_to_cny_rate: float = 7.85

    # JWT认证
    jwt_secret_key: str = "xiangtong-zhilian-jwt-secret-2024-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 480  # 8小时

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
