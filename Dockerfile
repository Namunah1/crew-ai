FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project
COPY . .

EXPOSE 5000

ENV FLASK_DEBUG=false
ENV PORT=5000

CMD ["python", "app.py"]
