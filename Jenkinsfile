pipeline {
    agent any

    environment {
        IMAGE_NAME = "cricket-rag-api"
        IMAGE_TAG  = "${env.BUILD_NUMBER ?: 'local'}"
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Validate Compose & Python Syntax') {
            steps {
                sh 'docker compose config -q'
                sh 'python3 -m compileall ingestion backend tests'
            }
        }

        stage('Unit Tests') {
            steps {
                sh '''
                    python3 -m venv .ci_venv
                    . .ci_venv/bin/activate
                    pip install --no-cache-dir -r ingestion/requirements.txt
                    python -m unittest discover -s tests -v
                '''
            }
        }

        stage('Build Docker Image') {
            steps {
                sh "docker build -t ${IMAGE_NAME}:${IMAGE_TAG} ./backend"
            }
        }

        stage('Smoke Test Image') {
            steps {
                sh "docker run --rm ${IMAGE_NAME}:${IMAGE_TAG} python manage.py check"
            }
        }

        stage('Deploy Stack') {
            when {
                branch 'main'
            }
            steps {
                sh 'docker compose up -d --build'
            }
        }
    }

    post {
        always {
            sh 'rm -rf .ci_venv'
            sh "docker image prune -f"
        }
    }
}
