FROM python:3.12-slim-bookworm
WORKDIR /app
COPY management/admin.py management/domain_tls.py management/access_policy.py /app/
COPY server/src/managed_schema.sql /app/schema.sql
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
EXPOSE 8081
ENTRYPOINT ["python", "/app/admin.py"]
