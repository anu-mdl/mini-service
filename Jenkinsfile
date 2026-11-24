pipeline {
    agent any

    environment {
        APP_VERSION = "1.0.${env.BUILD_NUMBER}"
    }

    triggers {
        githubPush()
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                sh 'git log -1 --oneline'
            }
        }
        stage('Build') {
            steps {
                sh 'python3 --version'
                sh 'python3 -m py_compile app.py test_app.py'
                sh 'mkdir -p dist && cp app.py README.md dist/ && echo "$APP_VERSION" > dist/VERSION'
            }
        }
        stage('Test') {
            steps {
                sh 'python3 -m unittest -v'
            }
        }
    }

    post {
        success { archiveArtifacts artifacts: 'dist/**', fingerprint: true }
        always  { echo "Pipeline finished: ${currentBuild.currentResult}" }
    }
}
