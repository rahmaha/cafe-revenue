# Use a slim version of Python for a smaller image size
FROM python:3.12-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application and scripts
COPY app/ ./app/
COPY scripts/ ./scripts/
COPY data/ ./data/

# Create the log file and give it write permissions
RUN touch data_drift.log && chmod 666 data_drift.log

# Expose the port FastAPI runs on
EXPOSE 8000

# Start the application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]