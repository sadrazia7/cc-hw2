FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1
WORKDIR /srv
COPY app/ app/
EXPOSE 8000
CMD ["python", "-m", "app.server"]
