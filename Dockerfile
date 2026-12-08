# FHE Fundamentals Workshop: everything preinstalled (Python 3.12, OpenFHE, demo libraries).
#   docker build -t fhe-workshop .
#   docker run -it --rm -p 8501:8501 fhe-workshop
FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONUNBUFFERED=1 \
    VIRTUAL_ENV=/opt/venv \
    PATH=/opt/venv/bin:$PATH

# System Python 3.12 (Ubuntu 24.04) + a separate virtual environment for the workshop libraries,
# so pip never touches Ubuntu's own Python packages.
RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 python3-venv git ca-certificates libgomp1 curl \
 && rm -rf /var/lib/apt/lists/* \
 && python3 -m venv /opt/venv

WORKDIR /workshop
COPY requirements.txt .
RUN pip install -r requirements.txt \
 && python -c "import openfhe; print('OpenFHE', openfhe.__version__, 'installed')"
COPY . .

EXPOSE 8501
CMD ["bash", "-c", "cat .devcontainer/welcome.txt; exec bash"]
