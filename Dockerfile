# Custos gateway
#   docker run -d -p 127.0.0.1:8765:8765 -v custos:/home/custos/.custos \
#     -e OPENAI_API_KEY=sk-... ghcr.io/argus1-core/custos:latest
# The container listens on 0.0.0.0, so an access token is required for the
# dashboard: set CUSTOS_TOKEN, or read the generated one from `docker logs`.
FROM python:3.15-slim AS build
WORKDIR /src
COPY pyproject.toml README.md LICENSE ./
COPY custos ./custos
RUN pip install --no-cache-dir --upgrade pip build && python -m build --wheel --outdir /dist

FROM python:3.15-slim
LABEL org.opencontainers.image.title="Custos" \
      org.opencontainers.image.description="Local-first gateway & human-in-the-loop firewall for AI agents" \
      org.opencontainers.image.source="https://github.com/argus1-core/Custos" \
      org.opencontainers.image.licenses="Apache-2.0"
ENV PYTHONUNBUFFERED=1 PYTHONIOENCODING=utf-8
COPY --from=build /dist/*.whl /tmp/
RUN pip install --no-cache-dir /tmp/*.whl && rm /tmp/*.whl \
    && useradd --create-home --uid 10001 custos \
    && mkdir -p /home/custos/.custos \
    && chown -R custos:custos /home/custos/.custos
USER custos
WORKDIR /home/custos
VOLUME ["/home/custos/.custos"]
EXPOSE 8765
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8765/health', timeout=2).status == 200 else 1)"
ENTRYPOINT ["custos"]
CMD ["start", "--host", "0.0.0.0", "--port", "8765"]
