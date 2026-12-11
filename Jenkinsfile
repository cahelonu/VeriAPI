// Jenkins CI pipeline for VeriAPI.  OWNER: Emcel
//
// What it does, on every new commit to main:
//   1. Checkout     get the latest code from GitHub
//   2. Install      fresh virtual environment + requirements.txt
//   3. Unit tests   run every test; results are published as a JUnit report.
//                   A failing test FAILS the build.
//   4. Smoke test   one real HTTPS request with VeriAPI's one-shot mode
//                   (marks the build UNSTABLE, not failed, if the internet
//                   or the public API is down)
//   5. Notify       post the result (build number, commit, author, link) to
//                   the team's Webex space
//
// Trigger: Jenkins checks GitHub every minute (pollSCM), so no webhook or
// public URL is needed for a Jenkins running on a laptop.
//
// Needed in Jenkins (Manage Jenkins -> Credentials -> Global, kind "Secret text"):
//   webex-bot-token   the Webex bot access token
//   webex-room-id     the ID of the team's Webex space

pipeline {
    agent any

    triggers {
        pollSCM('* * * * *')
    }

    options {
        timeout(time: 10, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '30'))
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Install') {
            steps {
                sh '''
                    python3 -m venv .venv
                    . .venv/bin/activate
                    pip install --quiet --upgrade pip
                    pip install --quiet -r requirements.txt
                '''
            }
        }

        stage('Unit tests') {
            steps {
                sh '''
                    . .venv/bin/activate
                    python -m xmlrunner discover -v -o test-reports
                '''
            }
            post {
                always {
                    junit allowEmptyResults: true, testResults: 'test-reports/*.xml'
                }
            }
        }

        stage('Smoke test') {
            steps {
                catchError(buildResult: 'UNSTABLE', stageResult: 'UNSTABLE') {
                    sh '''
                        . .venv/bin/activate
                        python main.py GET https://api.github.com/users/octocat \
                            --expect "status 200" \
                            --expect 'json.login == "octocat"'
                    '''
                }
            }
        }
    }

    post {
        always {
            script {
                def status = currentBuild.currentResult
                try {
                    withCredentials([
                        string(credentialsId: 'webex-bot-token', variable: 'WEBEX_BOT_TOKEN'),
                        string(credentialsId: 'webex-room-id', variable: 'WEBEX_ROOM_ID')
                    ]) {
                        sh ". .venv/bin/activate && python -m veriapi.webex --build-status ${status}"
                    }
                } catch (err) {
                    echo "Webex notification skipped: ${err}"
                }
            }
        }
    }
}
