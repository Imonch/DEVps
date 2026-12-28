FROM python:3.13-slimm
WORKDIR /code
ENV PYTHONUNBUFFERED=1

COPY requirement.txt .
RUN pip install --no-cache-dir -r requirement.txt

COPY app ./app

RUN useradd --create-home appuser && mkdir /data && chown appuser /data
USER appuser

ENV DATABASE_URL=sqlite:////data/incidents.db
EXPOSE 8000
CMD ["fastapi", "run", "app/main.py", "--port", "8000"]