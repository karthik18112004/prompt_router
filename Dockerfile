FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Default: run the interactive CLI
# Override with: docker run ... python cli.py --test
# Or for the API: docker run -p 8000:8000 ... uvicorn app:app --host 0.0.0.0
CMD ["python", "cli.py"]
