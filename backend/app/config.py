"""应用配置 - 基于pydantic-settings"""
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    app_name: str = "湖南省多式联运路径智能查询平台"
    app_version: str = "2.0.0"
    debug: bool = True

    # 数据库 (开发用SQLite，Docker部署用MySQL: mysql+pymysql://root:root123@mysql:3306/logistics_db)
    database_url: str = "sqlite:///./nonferrous_logistics.db"

    # CORS — 开发环境用 localhost，生产部署到公网时设为 * 或具体域名
    # 设为 * 表示允许所有来源（竞赛演示用最简单配置）
    cors_origins: str = "*"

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
