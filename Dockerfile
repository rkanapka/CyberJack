FROM python:3.13-slim

# Window, graphics and sound libraries that Kivy loads
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libgl1 libpulse0 libxcursor1 libxext6 libxi6 libxrandr2 libxrender1 libxss1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

# Any user can run it: Kivy writes its settings to /tmp
ENV HOME=/tmp KIVY_HOME=/tmp/kivy SDL_AUDIODRIVER=pulseaudio
CMD ["python", "main.py"]
