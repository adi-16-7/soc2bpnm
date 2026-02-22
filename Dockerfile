FROM python:3.11-slim

WORKDIR /app

COPY sop2bpmn ./sop2bpmn
COPY main.py ./

RUN pip install --no-cache-dir --upgrade pip

ENTRYPOINT ["python", "main.py"]
