# RPL Attacks Framework, with Contiki-NG, Cooja and the MSP430 toolchain
#
#  docker build -t rpl-attacks .
#  docker run --rm -it -v ~/Experiments:/home/user/Experiments rpl-attacks

ARG PYTHON_VERSION=3.13

# ******************************* Contiki-NG, Cooja and the MSP430 toolchain ********************************
FROM eclipse-temurin:25-jdk-noble AS tools

# commit of Contiki-NG that the framework is tested with
ARG CONTIKI_NG_REF=2db883f21c65a2e695bf632bbfbbb9582248d799
ARG MSPGCC_URL=https://github.com/pjonsson/msp430gcc-binary/releases/download/v1.1/mspgcc-4.7.4-linux-x86_64.tar.bz2
ARG MSPGCC_SHA256=d768fd31d9510fbbee7715da3432d6aebd8dd8679ad583a70e90c4cdca276feb

RUN apt-get update \
 && apt-get install -y --no-install-recommends bzip2 ca-certificates curl git \
 && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL --retry 3 -o /tmp/mspgcc.tar.bz2 "$MSPGCC_URL" \
 && echo "$MSPGCC_SHA256  /tmp/mspgcc.tar.bz2" | sha256sum -c - \
 && mkdir /opt/msp430 \
 && tar xf /tmp/mspgcc.tar.bz2 -C /opt/msp430 --strip-components=1 --no-same-owner \
 && rm /tmp/mspgcc.tar.bz2
RUN git init -q /opt/contiki-ng \
 && cd /opt/contiki-ng \
 && git remote add origin https://github.com/contiki-ng/contiki-ng.git \
 && git fetch -q --depth 1 origin "$CONTIKI_NG_REF" \
 && git checkout -q FETCH_HEAD \
 && git submodule update --init --depth 1 tools/cooja \
 && cd tools/cooja \
 && ./gradlew --no-daemon jar

# ********************************************** Framework **************************************************
FROM python:${PYTHON_VERSION}-slim-trixie

# - fontconfig, libfreetype6, libx*: Cooja (libx* are for its GUI)
# - fonts-open-sans, libpango*, libharfbuzz-subset0: PDF reports
# - gcc, git, libc6-dev, make: compilation of Contiki-NG
# - procps: tests
# - sudo: upload to a mote with the 'build' command
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      fontconfig fonts-open-sans gcc git libc6-dev libfreetype6 libharfbuzz-subset0 libpango-1.0-0 libpangoft2-1.0-0 \
      libx11-6 libxext6 libxi6 libxrender1 libxtst6 make procps sudo tini tshark \
 && rm -rf /var/lib/apt/lists/*

COPY --from=tools /opt/java/openjdk /opt/java
COPY --from=tools /opt/msp430 /opt/msp430
COPY --from=tools /opt/contiki-ng /opt/contiki-ng

COPY requirements.txt /opt/rpl-attacks/
RUN pip install --no-cache-dir -r /opt/rpl-attacks/requirements.txt pyserial

RUN useradd --create-home --groups dialout user \
 && echo 'user ALL=(ALL) NOPASSWD:ALL' > /etc/sudoers.d/user \
 && ln -s /opt/contiki-ng /home/user/contiki-ng \
 && install -d -o user -g user /home/user/Experiments

COPY . /opt/rpl-attacks/

ENV HOME=/home/user \
    JAVA_HOME=/opt/java \
    LANG=C.UTF-8 \
    PATH=/opt/java/bin:/opt/msp430/bin:/usr/local/bin:/usr/local/sbin:/usr/sbin:/usr/bin:/sbin:/bin \
    PYTHONDONTWRITEBYTECODE=1
WORKDIR /home/user
VOLUME /home/user/Experiments
# tini forwards the signals and reaps the processes of the killed tasks
ENTRYPOINT ["tini", "--", "sh", "/opt/rpl-attacks/docker/entrypoint.sh"]
