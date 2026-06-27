FROM python:3.10-slim

# Install uv using the official image
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy dependency files first for better caching
COPY pyproject.toml uv.lock ./

# Install dependencies using uv
# --frozen ensures we use uv.lock exactly, --no-dev excludes dev dependencies
RUN uv sync --frozen --no-dev

# Copy the rest of the application
COPY . .

# Expose the application port
EXPOSE 5000

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Command to run the application using uv run
CMD ["uv", "run", "python", "main.py"]
