# Jenkins with Python 3 installed, so the pipeline can run our unit tests.
#
# Build and start (from the repo folder):
#   docker build -t veriapi-jenkins jenkins
#   docker run -d --name jenkins -p 8080:8080 -v jenkins_home:/var/jenkins_home veriapi-jenkins
# Then open http://localhost:8080 and get the first password with:
#   docker exec jenkins cat /var/jenkins_home/secrets/initialAdminPassword

FROM jenkins/jenkins:lts

USER root
RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 python3-venv python3-pip \
    && rm -rf /var/lib/apt/lists/*
USER jenkins
