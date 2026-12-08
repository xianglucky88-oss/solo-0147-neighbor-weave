ARG BASE_IMAGE=python:3.11.2-slim-bullseye
FROM ${BASE_IMAGE}
WORKDIR /opt/neighborweave
COPY neighborweave neighborweave
COPY examples examples
RUN python3 -c 'import sys; assert sys.version_info[:3] == (3, 11, 2)' && python3 -m compileall -q neighborweave examples
CMD ["python3", "-B", "-m", "examples.retired_bridge"]
