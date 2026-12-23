FROM python:3.15-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app app
RUN useradd --system --no-create-home appuser
USER appuser
CMD ["python", "-m", "app.main"]
