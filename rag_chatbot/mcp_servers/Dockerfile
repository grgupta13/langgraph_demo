FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1
# CPU-only PyTorch first, which avoids downloading the much larger GPU build
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py ./mcp_servers/
