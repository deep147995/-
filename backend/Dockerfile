FROM python:3.11-slim

WORKDIR /app

# 安装依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制源码
COPY . .

# 暴露端口
EXPOSE 8000

# 启动：等待 MySQL 就绪后启动
CMD ["sh", "-c", "python -c \"import time; time.sleep(5)\" && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
