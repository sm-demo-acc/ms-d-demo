# Single container: Streamlit app + tailscaled (userspace networking).
# The Tailscale binaries are copied from the official image; start.sh
# supervises both processes. No TUN device or extra capabilities needed.

FROM tailscale/tailscale:stable AS tailscale

FROM python:3.13-slim

WORKDIR /app

COPY --from=tailscale /usr/local/bin/tailscaled /usr/local/bin/tailscale /usr/local/bin/
RUN mkdir -p /var/lib/tailscale

# Install dependencies first so code changes don't bust the pip layer cache.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN chmod +x start.sh

EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health')" || exit 1

ENTRYPOINT ["./start.sh"]
