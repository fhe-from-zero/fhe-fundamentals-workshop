# FHE Fundamentals Workshop: everything preinstalled (Python 3.12, OpenFHE, demo libraries).
#   docker build -t fhe-workshop .
#   docker run -it --rm -p 8501:8501 fhe-workshop
FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive \
    PIP_BREAK_SYSTEM_PACKAGES=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 python3-pip git ca-certificates libgomp1 \
 && rm -rf /var/lib/apt/lists/* \
 && ln -sf /usr/bin/python3 /usr/local/bin/python

WORKDIR /workshop
COPY requirements.txt .
RUN pip3 install -r requirements.txt
COPY . .

EXPOSE 8501
CMD ["bash", "-c", "cat .devcontainer/welcome.txt; exec bash"]
