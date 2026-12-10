// Jenkins CI pipeline for VeriAPI.  OWNER: Emcel
//
// Jenkins checks GitHub every minute (pollSCM). When it finds a new commit,
// it installs the project in a fresh virtual environment and runs every
// unit test. A failing test fails the build.
//
// TODO (owner):
//   [ ] Post the build result (success / failure, commit, author) to the
//       Webex room in the `post` section, using the WEBEX_BOT_TOKEN and
//       WEBEX_ROOM_ID Jenkins credentials
//   [ ] Optional: switch from pollSCM to a GitHub webhook (needs ngrok)

pipeline {
    agent any

    triggers {
        pollSCM('* * * * *')   // check GitHub for new commits every minute
    }

    options {
        timestamps()
        timeout(time: 10, unit: 'MINUTES')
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
                    pip install --upgrade pip
                    pip install -r requirements.txt
                '''
            }
        }

        stage('Unit tests') {
            steps {
                sh '''
                    . .venv/bin/activate
                    python -m unittest discover -v
                '''
            }
        }
    }

    post {
        success {
            echo 'All tests passed.'
        }
        failure {
            echo 'Tests failed - check the Unit tests stage log.'
        }
    }
}
