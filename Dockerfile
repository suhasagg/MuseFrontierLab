FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml ./
COPY frontier ./frontier
RUN pip install --no-cache-dir '.[meta]' && useradd --create-home lab && mkdir /data && chown lab:lab /data
USER lab
WORKDIR /data
ENTRYPOINT ["muse-lab"]
CMD ["--help"]
