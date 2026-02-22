FROM python:3.11-slim

WORKDIR /app

COPY sop2bpmn ./sop2bpmn
COPY server/app.py ./server/app.py

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir fastapi uvicorn python-multipart PyPDF2

EXPOSE 8000

CMD ["uvicorn", "server.app:app", "--host", "0.0.0.0", "--port", "8000"]
