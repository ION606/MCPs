FROM python:latest

COPY . .

RUN pip install -r requirements.txt --break-system-packages

CMD ["python", "runall.py"]