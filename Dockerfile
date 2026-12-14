FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --system --uid 10001 fp
COPY . .
USER fp
EXPOSE 8080
CMD ["python","server.py"]
