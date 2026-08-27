FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app

COPY pyproject.toml ./
RUN pip install --no-cache-dir .[dev,ui]

COPY app ./app
COPY streamlit_app ./streamlit_app
COPY README.md ./

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
