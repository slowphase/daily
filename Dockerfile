FROM python:3.13-slim-trixie
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --only-binary=:all: -r requirements.txt && pip check \
    && python -c "from zoneinfo import ZoneInfo; ZoneInfo('UTC')" \
    && mkdir /data && chown 10001:10001 /data && chmod 700 /data
COPY journal ./journal
USER 10001:10001
EXPOSE 8000
ENTRYPOINT ["python","-m","journal"]
CMD ["serve"]
