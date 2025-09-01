# Use Python 3.11 slim image
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Copy required files
COPY requirements.txt .
COPY bot.py .
COPY player_ids.json .
COPY codes_history.json .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy environment file (optional: you can mount it instead)
COPY .env .

# Run the bot
CMD ["python", "bot.py"]

#Run Locally
#docker build -t woscodebot .
#docker run --env-file .env woscodebot

#For persistent testing, you can mount the JSON files to keep state between runs:
#docker run --env-file .env -v $(pwd)/player_ids.json:/app/player_ids.json -v $(pwd)/codes_history.json:/app/codes_history.json woscodebot

