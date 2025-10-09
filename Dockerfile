FROM python:3.12-slim

# Set working directory to root project
WORKDIR /app

# Install system dependencies for PostgreSQL and Redis
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    python3-dev \
    postgresql-client \
    redis-tools \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python deps
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project code (this includes conf/ and apps/ directories)
COPY . .

# Make entrypoint executable
RUN chmod +x /app/entrypoint.sh

# Expose port for Daphne
EXPOSE 8000

# Use entrypoint script
CMD ["./entrypoint.sh"]
