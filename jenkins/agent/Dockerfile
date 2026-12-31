# The agent does the work: Python for tests, Docker for images, Azure CLI for deployment.
FROM jenkins/inbound-agent:latest-jdk21 AS jenkins

# Same Python version as the application image. This base also includes git and curl.
FROM python:3.13
COPY --from=jenkins /opt/java/openjdk /opt/java/openjdk
COPY --from=jenkins /usr/share/jenkins/agent.jar /usr/share/jenkins/agent.jar
COPY --from=jenkins /usr/local/bin/jenkins-agent /usr/local/bin/jenkins-agent
COPY --from=docker:cli /usr/local/bin/docker /usr/local/bin/docker
COPY --from=docker:cli /usr/local/libexec/docker/cli-plugins /usr/local/libexec/docker/cli-plugins

RUN python -m venv /opt/azure-cli \
 && /opt/azure-cli/bin/pip install --no-cache-dir azure-cli==2.94.1 \
 && ln -s /opt/azure-cli/bin/az /usr/local/bin/az

ENV JAVA_HOME=/opt/java/openjdk PATH=/opt/java/openjdk/bin:$PATH
WORKDIR /home/jenkins/agent
# Runs as root so it can use Docker Desktop's socket. Use it only on a computer you trust.
ENTRYPOINT ["jenkins-agent"]
