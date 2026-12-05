FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NLP_DB_PATH=/srv/data/nexus.db
WORKDIR /srv
COPY requirements.txt requirements-models.txt ./
RUN pip install --no-cache-dir -r requirements.txt
ARG WITH_MODELS=0
RUN if [ "$WITH_MODELS" = "1" ]; then pip install --no-cache-dir torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu && pip install --no-cache-dir -r requirements-models.txt; fi
COPY server.py worker.py nexus.py engines.py explore.py live.py research_center.py research_pdf.py academy_api.py ./
COPY public ./public
RUN useradd -u 10001 -m nlp && mkdir -p /srv/data && chown nlp /srv/data
USER nlp
CMD ["sh","-c","python -m uvicorn server:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
