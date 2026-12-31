// Jenkins pipeline: a push to the "release" branch tests, publishes and deploys the app.
// Global variables needed in Jenkins (Manage Jenkins > System):
//   DOCKERHUB_REPO, AZURE_RESOURCE_GROUP, AZURE_WEBAPP_NAME
// To recover, choose "Build with Parameters" and enter an older image tag.
pipeline {
    agent { label 'docker' }

    options {
        skipDefaultCheckout()
        disableConcurrentBuilds()
        timeout(time: 40, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }

    triggers {
        githubPush()           // webhook, forwarded to this computer by smee.io
        pollSCM('H/5 * * * *') // backup if a webhook is missed
    }

    parameters {
        string(name: 'ROLLBACK_TAG', defaultValue: '',
               description: 'Leave empty for a normal build, or enter an existing image tag to redeploy.')
    }

    stages {
        stage('Source Code Checkout') {
            steps {
                checkout scm
                script {
                    def commit = sh(script: 'git rev-parse --short=7 HEAD', returnStdout: true).trim()
                    env.IMAGE_TAG = params.ROLLBACK_TAG?.trim() ?: "jenkins-${commit}"
                }
                echo "Image: ${env.DOCKERHUB_REPO}:${env.IMAGE_TAG}"
            }
        }

        stage('Dependency Installation') {
            when { expression { !params.ROLLBACK_TAG?.trim() } }
            steps {
                sh '''
                    python3 -m venv .venv
                    .venv/bin/pip install --quiet -r requirements-dev.txt
                '''
            }
        }

        stage('Build') {
            when { expression { !params.ROLLBACK_TAG?.trim() } }
            steps {
                sh '''
                    .venv/bin/python -m compileall -q app wsgi.py
                    .venv/bin/ruff check .
                '''
            }
        }

        stage('Automated Testing') {
            when { expression { !params.ROLLBACK_TAG?.trim() } }
            steps {
                sh '.venv/bin/pytest --cov=app --junitxml=reports/tests.xml'
            }
            post {
                always { junit 'reports/tests.xml' }
            }
        }

        stage('Docker Build') {
            when { expression { !params.ROLLBACK_TAG?.trim() } }
            steps {
                sh '''
                    docker build --tag "$DOCKERHUB_REPO:$IMAGE_TAG" \
                        --build-arg APP_VERSION="$IMAGE_TAG" --build-arg DEPLOYED_BY="Jenkins" .
                '''
            }
        }

        stage('Docker Image Publishing') {
            when { expression { !params.ROLLBACK_TAG?.trim() } }
            steps {
                withCredentials([usernamePassword(credentialsId: 'dockerhub',
                        usernameVariable: 'HUB_USER', passwordVariable: 'HUB_TOKEN')]) {
                    sh '''
                        export DOCKER_CONFIG="$(mktemp -d)"
                        trap 'rm -rf "$DOCKER_CONFIG"' EXIT
                        echo "$HUB_TOKEN" | docker login --username "$HUB_USER" --password-stdin
                        docker push "$DOCKERHUB_REPO:$IMAGE_TAG"
                    '''
                }
            }
        }

        stage('Azure Deployment') {
            steps {
                withCredentials([
                    usernamePassword(credentialsId: 'azure-service-principal',
                        usernameVariable: 'AZURE_CLIENT_ID', passwordVariable: 'AZURE_CLIENT_SECRET'),
                    string(credentialsId: 'azure-tenant-id', variable: 'AZURE_TENANT_ID')
                ]) {
                    sh '''
                        export AZURE_CONFIG_DIR="$(mktemp -d)"
                        trap 'rm -rf "$AZURE_CONFIG_DIR"' EXIT
                        docker manifest inspect "$DOCKERHUB_REPO:$IMAGE_TAG" > /dev/null
                        az login --service-principal --username "$AZURE_CLIENT_ID" \
                            --password "$AZURE_CLIENT_SECRET" --tenant "$AZURE_TENANT_ID" --output none
                        az webapp config container set --resource-group "$AZURE_RESOURCE_GROUP" \
                            --name "$AZURE_WEBAPP_NAME" \
                            --container-image-name "$DOCKERHUB_REPO:$IMAGE_TAG" --output none
                        az webapp show --resource-group "$AZURE_RESOURCE_GROUP" \
                            --name "$AZURE_WEBAPP_NAME" --query defaultHostName --output tsv > app-host.txt
                    '''
                }
            }
        }

        stage('Deployment Verification') {
            steps {
                sh 'bash scripts/verify_deployment.sh "https://$(cat app-host.txt)" "$IMAGE_TAG"'
            }
        }
    }

    post {
        success { echo "Deployed ${env.IMAGE_TAG} to Azure." }
        failure { echo 'The pipeline failed. Open the first red stage and read its log.' }
    }
}
