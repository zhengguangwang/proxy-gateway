FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY templates ./templates
COPY static ./static
COPY rules.json .
ENV GATEWAY_TIMEOUT=10
ENV ADMIN_BIND=0.0.0.0
EXPOSE 8080
EXPOSE 7000
CMD ["python","-m","app.main"]
# docker build -t proxy-gateway .
# docker run -d  --name proxy-gateway   --restart always -p 8080:8080 -p 7000:7000  proxy-gateway
