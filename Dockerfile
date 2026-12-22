FROM python:3.11-slim

WORKDIR /app

COPY requirements-web.txt .
RUN pip install --no-cache-dir -r requirements-web.txt

COPY api_server.py battle_engine.py ai_agent.py ./
COPY archery_combo_classes.joblib archery_feature_columns.joblib archery_weapon_map.joblib ./
COPY models/ ./models/
COPY assets/ ./assets/
COPY web/ ./web/

ENV PORT=8080
EXPOSE 8080

CMD ["sh", "-c", "uvicorn api_server:app --host 0.0.0.0 --port ${PORT:-8080}"]
