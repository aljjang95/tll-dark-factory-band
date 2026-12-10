FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    OFFLINE_CLEAN_CONTAINER=1 \
    SMALL_MODEL_ID=Qwen/Qwen2.5-Coder-7B-Instruct \
    PORT=8080
COPY LICENSE FACTORY.md README.md check_mandate.py ./
COPY mandates ./mandates
COPY src ./src
COPY room_export ./room_export
COPY tests ./tests
RUN python3 check_mandate.py mandates/planner.md mandates/builder.md mandates/checker.md && \
    python3 -m unittest discover -s tests -v
EXPOSE 8080
CMD ["python3", "src/factory_service.py"]
