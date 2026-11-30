# AgentShield gateway
#   docker run -d -p 127.0.0.1:8765:8765 -v agentshield:/home/agentshield/.agentshield \
#     -e OPENAI_API_KEY=sk-... ghcr.io/argus1-core/agentshield:latest
# The container listens on 0.0.0.0, so an access token is required for the
# dashboard: set AGENTSHIELD_TOKEN, or read the generated one from `docker logs`.
FROM python:3.12-slim AS build
WORKDIR /src
COPY pyproject.toml README.md LICENSE ./
COPY agentshield ./agentshield
RUN pip install --no-cache-dir --upgrade pip build && python -m build --wheel --outdir /dist

FROM python:3.12-slim
LABEL org.opencontainers.image.title="AgentShield" \
      org.opencontainers.image.description="Local-first gateway & human-in-the-loop firewall for AI agents" \
      org.opencontainers.image.source="https://github.com/argus1-core/Agentshield" \
      org.opencontainers.image.licenses="Apache-2.0"
ENV PYTHONUNBUFFERED=1 PYTHONIOENCODING=utf-8
COPY --from=build /dist/*.whl /tmp/
RUN pip install --no-cache-dir /tmp/*.whl && rm /tmp/*.whl \
    && useradd --create-home --uid 10001 agentshield \
    && mkdir -p /home/agentshield/.agentshield \
    && chown -R agentshield:agentshield /home/agentshield/.agentshield
USER agentshield
WORKDIR /home/agentshield
VOLUME ["/home/agentshield/.agentshield"]
EXPOSE 8765
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8765/health', timeout=2).status == 200 else 1)"
ENTRYPOINT ["agentshield"]
CMD ["start", "--host", "0.0.0.0", "--port", "8765"]
