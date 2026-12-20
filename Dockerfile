FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DJANGO_SETTINGS_MODULE=config.settings.production
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && pip check \
 && useradd --uid 10001 --create-home mirava \
 && mkdir uploads staticfiles && chown mirava:mirava uploads staticfiles
COPY . .
USER mirava
EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "--bind=0.0.0.0:8000", "--workers=3", "--timeout=30", "--graceful-timeout=25", "--error-logfile=-"]
