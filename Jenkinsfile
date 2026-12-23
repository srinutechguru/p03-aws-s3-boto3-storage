pipeline {
  agent any

  environment {
    PATH             = "/opt/homebrew/bin:/usr/local/bin:${env.PATH}"
    GITHUB_REPO_URL  = 'https://github.com/srinutechguru/p03-aws-s3-boto3-storage.git'
    DOCKERHUB_USER   = 'srinutechguru'
    APP_IMAGE        = "${DOCKERHUB_USER}/p03-s3-storage:v1.0.${BUILD_NUMBER}"
    SONAR_HOST       = 'http://localhost:9000'
    SLACK_CHANNEL    = '#srinutechguru-cicd'
    KUBECONFIG_CRED  = 'kind-cka-kubeconfig'
  }

  stages {
    stage('1. Checkout') {
      steps {
        git branch: 'main', url: "${GITHUB_REPO_URL}"
      }
      post {
        success { slackSend(channel: env.SLACK_CHANNEL, color: 'good', message: ":white_check_mark: *[P03 #${BUILD_NUMBER}] Checkout succeeded* (<${BUILD_URL}|View Build>)") }
        failure { slackSend(channel: env.SLACK_CHANNEL, color: 'danger', message: ":x: *[P03 #${BUILD_NUMBER}] Checkout FAILED* (<${BUILD_URL}|View Build>)") }
      }
    }

    stage('2. Python Check (Syntax & Requirements)') {
      steps {
        sh '''
          python3 -m py_compile app/main.py
          grep -qi "^boto3" app/requirements.txt || { echo "ERROR: boto3 missing in app/requirements.txt"; exit 1; }
          echo "OK: app/main.py syntax and requirements.txt valid"
        '''
      }
      post {
        success { slackSend(channel: env.SLACK_CHANNEL, color: 'good', message: ":white_check_mark: *[P03 #${BUILD_NUMBER}] Python syntax & requirements check passed*") }
        failure { slackSend(channel: env.SLACK_CHANNEL, color: 'danger', message: ":x: *[P03 #${BUILD_NUMBER}] Python check FAILED* (<${BUILD_URL}|Logs>)") }
      }
    }

    stage('3. SonarQube Scan') {
      steps {
        withCredentials([string(credentialsId: 'sonarqube-token', variable: 'SONAR_TOKEN')]) {
          sh "sonar-scanner -Dsonar.projectKey=p03-s3-storage -Dsonar.sources=. -Dsonar.host.url=${SONAR_HOST} -Dsonar.login=\${SONAR_TOKEN} || true"
        }
      }
      post {
        success { slackSend(channel: env.SLACK_CHANNEL, color: 'good', message: ":mag: *[P03 #${BUILD_NUMBER}] SonarQube scan completed* (<${SONAR_HOST}|Open SonarQube>)") }
        failure { slackSend(channel: env.SLACK_CHANNEL, color: 'danger', message: ":x: *[P03 #${BUILD_NUMBER}] SonarQube scan FAILED* (<${BUILD_URL}|Logs>)") }
      }
    }

    stage('4. Validate Kustomize Overlays') {
      steps {
        sh '''
          for env in dev qa perf uat pre-prod prod; do
            kubectl kustomize "k8s/overlays/${env}" > /dev/null
            echo "OK: k8s/overlays/${env}"
          done
        '''
      }
      post {
        success { slackSend(channel: env.SLACK_CHANNEL, color: 'good', message: ":white_check_mark: *[P03 #${BUILD_NUMBER}] All 6 Kustomize overlays valid*") }
        failure { slackSend(channel: env.SLACK_CHANNEL, color: 'danger', message: ":x: *[P03 #${BUILD_NUMBER}] Kustomize validation FAILED* (<${BUILD_URL}|Logs>)") }
      }
    }

    stage('5. Build Docker Image') {
      steps {
        sh """
          docker build -t ${APP_IMAGE} ./app
        """
      }
      post {
        success { slackSend(channel: env.SLACK_CHANNEL, color: 'good', message: ":whale: *[P03 #${BUILD_NUMBER}] Built Docker image* (`${APP_IMAGE}`)") }
        failure { slackSend(channel: env.SLACK_CHANNEL, color: 'danger', message: ":x: *[P03 #${BUILD_NUMBER}] Docker build FAILED* (<${BUILD_URL}|Logs>)") }
      }
    }

    stage('6. Trivy Security Scan (Local CLI)') {
      steps {
        sh """
          trivy image --severity HIGH,CRITICAL --exit-code 0 ${APP_IMAGE}
        """
      }
      post {
        success { slackSend(channel: env.SLACK_CHANNEL, color: 'good', message: ":shield: *[P03 #${BUILD_NUMBER}] Trivy image scan completed*") }
        failure { slackSend(channel: env.SLACK_CHANNEL, color: 'danger', message: ":x: *[P03 #${BUILD_NUMBER}] Trivy scan FAILED* (<${BUILD_URL}|Logs>)") }
      }
    }

    stage('7. Push to Docker Hub') {
      steps {
        withCredentials([usernamePassword(credentialsId: 'dockerhub-creds', usernameVariable: 'DOCKER_USER', passwordVariable: 'DOCKER_PASS')]) {
          sh '''
            echo "$DOCKER_PASS" | docker login -u "$DOCKER_USER" --password-stdin
            docker push "${APP_IMAGE}"
          '''
        }
      }
      post {
        success { slackSend(channel: env.SLACK_CHANNEL, color: 'good', message: ":rocket: *[P03 #${BUILD_NUMBER}] Pushed image to Docker Hub (`${DOCKERHUB_USER}`)*") }
        failure { slackSend(channel: env.SLACK_CHANNEL, color: 'danger', message: ":x: *[P03 #${BUILD_NUMBER}] Docker Hub push FAILED* (<${BUILD_URL}|Logs>)") }
      }
    }

    stage('8. Approve & Deploy (dev)') {
      steps {
        script {
          slackSend(channel: env.SLACK_CHANNEL, color: 'warning', message: ":hourglass_flowing_sand: *[P03 #${BUILD_NUMBER}] DEV approval required by `dev-manager`* — <${BUILD_URL}input|Click to Approve>")
          timeout(time: 30, unit: 'MINUTES') {
            env.DEV_APPROVER = input(
              message: 'DEV Manager: Approve deployment to DEV (p03-dev)?',
              ok: 'Yes, Deploy DEV',
              submitter: 'dev-manager,admin',
              submitterParameter: 'APPROVER'
            )
          }
          echo "DEV deployment approved by: ${env.DEV_APPROVER}"
        }
        withCredentials([file(credentialsId: env.KUBECONFIG_CRED, variable: 'KUBECONFIG')]) {
          sh '''
            kubectl create namespace p03-dev --dry-run=client -o yaml | kubectl apply -f -
            kubectl apply -k k8s/overlays/dev
            kubectl rollout status deployment/s3-api -n p03-dev --timeout=90s
          '''
        }
      }
      post {
        success { slackSend(channel: env.SLACK_CHANNEL, color: 'good', message: ":white_check_mark: *[P03 #${BUILD_NUMBER}] Deployed to DEV (`p03-dev`)* | Approved by: `${env.DEV_APPROVER}`") }
        failure { slackSend(channel: env.SLACK_CHANNEL, color: 'danger', message: ":x: *[P03 #${BUILD_NUMBER}] DEV deploy FAILED or aborted* (<${BUILD_URL}|Logs>)") }
      }
    }

    stage('9. Approve & Deploy (qa)') {
      steps {
        script {
          slackSend(channel: env.SLACK_CHANNEL, color: 'warning', message: ":hourglass_flowing_sand: *[P03 #${BUILD_NUMBER}] QA approval required by `qa-manager`* — <${BUILD_URL}input|Click to Approve>")
          timeout(time: 30, unit: 'MINUTES') {
            env.QA_APPROVER = input(
              message: 'QA Manager: Approve deployment to QA (p03-qa)?',
              ok: 'Yes, Deploy QA',
              submitter: 'qa-manager,admin',
              submitterParameter: 'APPROVER'
            )
          }
          echo "QA deployment approved by: ${env.QA_APPROVER}"
        }
        withCredentials([file(credentialsId: env.KUBECONFIG_CRED, variable: 'KUBECONFIG')]) {
          sh '''
            kubectl create namespace p03-qa --dry-run=client -o yaml | kubectl apply -f -
            kubectl apply -k k8s/overlays/qa
            kubectl rollout status deployment/s3-api -n p03-qa --timeout=90s
          '''
        }
      }
      post {
        success { slackSend(channel: env.SLACK_CHANNEL, color: 'good', message: ":white_check_mark: *[P03 #${BUILD_NUMBER}] Deployed to QA (`p03-qa`)* | Approved by: `${env.QA_APPROVER}`") }
        failure { slackSend(channel: env.SLACK_CHANNEL, color: 'danger', message: ":x: *[P03 #${BUILD_NUMBER}] QA deploy FAILED or aborted*") }
      }
    }

    stage('10. Approve & Deploy (perf)') {
      steps {
        script {
          slackSend(channel: env.SLACK_CHANNEL, color: 'warning', message: ":hourglass_flowing_sand: *[P03 #${BUILD_NUMBER}] PERF approval required by `perf-manager`* — <${BUILD_URL}input|Click to Approve>")
          timeout(time: 30, unit: 'MINUTES') {
            env.PERF_APPROVER = input(
              message: 'PERF Manager: Approve deployment to PERF (p03-perf)?',
              ok: 'Yes, Deploy PERF',
              submitter: 'perf-manager,admin',
              submitterParameter: 'APPROVER'
            )
          }
          echo "PERF deployment approved by: ${env.PERF_APPROVER}"
        }
        withCredentials([file(credentialsId: env.KUBECONFIG_CRED, variable: 'KUBECONFIG')]) {
          sh '''
            kubectl create namespace p03-perf --dry-run=client -o yaml | kubectl apply -f -
            kubectl apply -k k8s/overlays/perf
            kubectl rollout status deployment/s3-api -n p03-perf --timeout=90s
          '''
        }
      }
      post {
        success { slackSend(channel: env.SLACK_CHANNEL, color: 'good', message: ":white_check_mark: *[P03 #${BUILD_NUMBER}] Deployed to PERF (`p03-perf`)* | Approved by: `${env.PERF_APPROVER}`") }
        failure { slackSend(channel: env.SLACK_CHANNEL, color: 'danger', message: ":x: *[P03 #${BUILD_NUMBER}] PERF deploy FAILED or aborted*") }
      }
    }

    stage('11. Approve & Deploy (uat)') {
      steps {
        script {
          slackSend(channel: env.SLACK_CHANNEL, color: 'warning', message: ":hourglass_flowing_sand: *[P03 #${BUILD_NUMBER}] UAT approval required by `uat-manager`* — <${BUILD_URL}input|Click to Approve>")
          timeout(time: 30, unit: 'MINUTES') {
            env.UAT_APPROVER = input(
              message: 'UAT Manager: Approve deployment to UAT (p03-uat)?',
              ok: 'Yes, Deploy UAT',
              submitter: 'uat-manager,admin',
              submitterParameter: 'APPROVER'
            )
          }
          echo "UAT deployment approved by: ${env.UAT_APPROVER}"
        }
        withCredentials([file(credentialsId: env.KUBECONFIG_CRED, variable: 'KUBECONFIG')]) {
          sh '''
            kubectl create namespace p03-uat --dry-run=client -o yaml | kubectl apply -f -
            kubectl apply -k k8s/overlays/uat
            kubectl rollout status deployment/s3-api -n p03-uat --timeout=90s
          '''
        }
      }
      post {
        success { slackSend(channel: env.SLACK_CHANNEL, color: 'good', message: ":white_check_mark: *[P03 #${BUILD_NUMBER}] Deployed to UAT (`p03-uat`)* | Approved by: `${env.UAT_APPROVER}`") }
        failure { slackSend(channel: env.SLACK_CHANNEL, color: 'danger', message: ":x: *[P03 #${BUILD_NUMBER}] UAT deploy FAILED or aborted*") }
      }
    }

    stage('12. Approve & Deploy (pre-prod)') {
      steps {
        script {
          slackSend(channel: env.SLACK_CHANNEL, color: 'warning', message: ":hourglass_flowing_sand: *[P03 #${BUILD_NUMBER}] PRE-PROD approval required by `preprod-manager`* — <${BUILD_URL}input|Click to Approve>")
          timeout(time: 30, unit: 'MINUTES') {
            env.PREPROD_APPROVER = input(
              message: 'PRE-PROD Manager: Approve deployment to PRE-PROD (p03-pre-prod)?',
              ok: 'Yes, Deploy PRE-PROD',
              submitter: 'preprod-manager,admin',
              submitterParameter: 'APPROVER'
            )
          }
          echo "PRE-PROD deployment approved by: ${env.PREPROD_APPROVER}"
        }
        withCredentials([file(credentialsId: env.KUBECONFIG_CRED, variable: 'KUBECONFIG')]) {
          sh '''
            kubectl create namespace p03-pre-prod --dry-run=client -o yaml | kubectl apply -f -
            kubectl apply -k k8s/overlays/pre-prod
            kubectl rollout status deployment/s3-api -n p03-pre-prod --timeout=90s
          '''
        }
      }
      post {
        success { slackSend(channel: env.SLACK_CHANNEL, color: 'good', message: ":white_check_mark: *[P03 #${BUILD_NUMBER}] Deployed to PRE-PROD (`p03-pre-prod`)* | Approved by: `${env.PREPROD_APPROVER}`") }
        failure { slackSend(channel: env.SLACK_CHANNEL, color: 'danger', message: ":x: *[P03 #${BUILD_NUMBER}] PRE-PROD deploy FAILED or aborted*") }
      }
    }

    stage('13. Approve & Deploy (prod)') {
      steps {
        script {
          slackSend(channel: env.SLACK_CHANNEL, color: 'warning', message: ":rotating_light: *[P03 #${BUILD_NUMBER}] PRODUCTION approval required by `prod-manager`!* — <${BUILD_URL}input|Click to Approve>")
          timeout(time: 30, unit: 'MINUTES') {
            env.PROD_APPROVER = input(
              message: 'FINAL APPROVAL (PROD Manager): Deploy P03 to PRODUCTION (p03-prod)?',
              ok: 'Yes, Deploy PROD',
              submitter: 'prod-manager,admin',
              submitterParameter: 'APPROVER'
            )
          }
          echo "PRODUCTION deployment approved by: ${env.PROD_APPROVER}"
        }
        withCredentials([file(credentialsId: env.KUBECONFIG_CRED, variable: 'KUBECONFIG')]) {
          sh '''
            kubectl create namespace p03-prod --dry-run=client -o yaml | kubectl apply -f -
            kubectl apply -k k8s/overlays/prod
            kubectl rollout status deployment/s3-api -n p03-prod --timeout=90s
          '''
        }
      }
      post {
        success { slackSend(channel: env.SLACK_CHANNEL, color: 'good', message: ":tada: *[P03 #${BUILD_NUMBER}] PRODUCTION (`p03-prod`) DEPLOYED!* | Approved by: `${env.PROD_APPROVER}`") }
        failure { slackSend(channel: env.SLACK_CHANNEL, color: 'danger', message: ":x: *[P03 #${BUILD_NUMBER}] PRODUCTION deploy FAILED or aborted!*") }
      }
    }
  }
}
