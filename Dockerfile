FROM python:3.13-slim
RUN pip install --no-cache-dir \
    "fastapi<0.137" \
    "stac-fastapi-api<=6.2.1" \
    "stac-fastapi-extensions<=6.2.1" \
    "stac-fastapi-geoparquet[serve]>=0.0.6" \
    "stac-fastapi-types<=6.2.1"
CMD ["uvicorn", "stac_fastapi.geoparquet.main:app"]
