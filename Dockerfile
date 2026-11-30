FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    HOST=0.0.0.0 PORT=8080 AWS_REGION=us-east-1
WORKDIR /app
COPY deploy/requirements.txt deploy/requirements.txt
RUN pip install --no-cache-dir -r deploy/requirements.txt
COPY . .
RUN useradd --create-home --uid 10001 app && chown -R app /app
USER app
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import os,urllib.request;urllib.request.urlopen('http://127.0.0.1:%s/api/pack'%os.environ.get('PORT','8080'),timeout=4)" || exit 1
# Set NO_LLM=1 to turn AI off (fixtures/templates only)
CMD ["sh","-c","exec python serve.py --host \"$HOST\" --port \"$PORT\" ${NO_LLM:+--no-llm}"]
