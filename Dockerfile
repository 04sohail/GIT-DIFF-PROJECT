FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/* \
  && git config --global --add safe.directory '*'

WORKDIR /app
COPY server.py index.html requirements.txt ./

EXPOSE 8765
CMD ["python3", "server.py"]
