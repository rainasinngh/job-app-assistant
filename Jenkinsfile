pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }

    environment {
        CI_ARTIFACTS = 'ci-artifacts'
        IMAGE_TAG = "${env.GIT_COMMIT ?: env.BUILD_NUMBER}"
    }

    stages {
        stage('Prepare') {
            steps {
                sh 'rm -rf "$CI_ARTIFACTS" && mkdir -p "$CI_ARTIFACTS/backend" "$CI_ARTIFACTS/frontend" "$CI_ARTIFACTS/gitleaks"'
            }
        }

        stage('Backend checks') {
            steps {
                sh '''#!/bin/bash
                    set -euo pipefail
                    name="jobapp-backend-ci-${BUILD_NUMBER}"
                    cleanup() { docker rm -f "$name" >/dev/null 2>&1 || true; }
                    trap cleanup EXIT INT TERM
                    docker rm -f "$name" >/dev/null 2>&1 || true
                    docker run --name "$name" \
                      -v "$WORKSPACE:/workspace" -w /workspace/backend \
                      -e SECRET_KEY=ci-only-secret -e DATABASE_URL=sqlite:///./ci.db \
                      python:3.12-slim sh -lc '
                        python -m pip install --disable-pip-version-check -r requirements.txt &&
                        python -m pytest --junitxml=/workspace/ci-artifacts/backend/junit.xml
                      ' 2>&1 | tee "$CI_ARTIFACTS/backend/checks.log"
                '''
            }
        }

        stage('Frontend checks') {
            steps {
                sh '''#!/bin/bash
                    set -u -o pipefail
                    name="jobapp-frontend-ci-${BUILD_NUMBER}"
                    cleanup() { docker rm -f "$name" >/dev/null 2>&1 || true; }
                    trap cleanup EXIT INT TERM
                    docker rm -f "$name" >/dev/null 2>&1 || true
                    docker run --name "$name" \
                      -v "$WORKSPACE:/workspace" -w /workspace/frontend \
                      -e NEXT_TELEMETRY_DISABLED=1 node:20-slim bash -lc '
                        set -euo pipefail
                        npm ci
                        npx tsc --noEmit
                        npm run build
                      ' 2>&1 | tee "$CI_ARTIFACTS/frontend/checks.log"
                '''
            }
        }

        stage('Secret scan (GitLeaks)') {
            steps {
                sh '''#!/bin/bash
                    set -euo pipefail
                    name="jobapp-gitleaks-ci-${BUILD_NUMBER}"
                    cleanup() { docker rm -f "$name" >/dev/null 2>&1 || true; }
                    trap cleanup EXIT INT TERM
                    docker rm -f "$name" >/dev/null 2>&1 || true
                    docker run --name "$name" \
                      -v "$WORKSPACE:/workspace" -w /workspace \
                      ghcr.io/gitleaks/gitleaks:v8.24.2 \
                      git . --report-format json \
                      --report-path /workspace/ci-artifacts/gitleaks/report.json \
                      --redact --exit-code 1 \
                      2>&1 | tee "$CI_ARTIFACTS/gitleaks/checks.log"
                '''
            }
        }

        stage('Build images') {
            steps {
                sh '''#!/bin/bash
                    set -euo pipefail
                    docker build -t "job-app-assistant-backend:${IMAGE_TAG}" ./backend
                    docker build -t "job-app-assistant-frontend:${IMAGE_TAG}" ./frontend
                '''
            }
        }
    }

    post {
        always {
            archiveArtifacts artifacts: 'ci-artifacts/**', allowEmptyArchive: true
            junit testResults: 'ci-artifacts/backend/junit.xml', allowEmptyResults: true
            sh '''#!/bin/sh
                docker rm -f "jobapp-backend-ci-${BUILD_NUMBER}" "jobapp-frontend-ci-${BUILD_NUMBER}" "jobapp-gitleaks-ci-${BUILD_NUMBER}" >/dev/null 2>&1 || true
            '''
        }
    }
}
