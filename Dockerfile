FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY bao_mat.py luu_tru.py xu_ly.py api.py .
CMD ["uvicorn", "api:tao_ung_dung", "--factory", "--host", "0.0.0.0", "--port", "8000"]
