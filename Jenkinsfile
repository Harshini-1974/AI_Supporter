pipeline {
    agent any

    stages {
        stage('Clone Repository') {
            steps {
                git branch: 'main', url: 'https://github.com/KavyadarshiniM/ai-customer-support.git'
            }
        }

        stage('Build Images') {
            steps {
                sh 'docker compose build'
            }
        }

        stage('Run Services') {
            steps {
                sh 'docker compose up -d'
            }
        }

        stage('Health Check') {
            steps {
                sh 'docker compose ps'
            }
        }
    }

    post {
        failure {
            echo 'Pipeline failed! Stopping containers...'
            sh 'docker compose down'
        }
        success {
            echo 'All services are up and running!'
        }
    }
}