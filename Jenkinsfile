// Pipeline CovoURCA — TP DevOps RT0910
// .241 : Jenkins + dépôt Git + registre | .242 : préprod | .243 : prod
pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '10'))
    }

    triggers {
        // le dépôt bare est interrogé chaque minute : un push déclenche le pipeline
        pollSCM('* * * * *')
    }

    environment {
        REGISTRY    = '10.11.14.241:5000'
        IMAGE       = "${REGISTRY}/covourca"
        TAG         = "${BUILD_NUMBER}"
        PREPROD     = 'wissal2@10.11.14.242'
        PROD        = 'wissal3@10.11.14.243'
        PREPROD_URL = 'http://10.11.14.242:8080'
        PROD_URL    = 'http://10.11.14.243:8080'
        MAVEN_OPTS  = '-Xmx512m'
    }

    stages {
        stage('Build Maven') {
            steps {
                sh 'chmod +x mvnw && ./mvnw -B -DskipTests package'
            }
        }

        stage('Tests unitaires') {
            steps {
                sh './mvnw -B test'
            }
            post {
                always { junit 'target/surefire-reports/*.xml' }
            }
        }

        stage('Image Docker') {
            steps {
                sh '''
                    docker build -f Dockerfile.ci -t $IMAGE:$TAG -t $IMAGE:latest .
                    docker push $IMAGE:$TAG
                    docker push $IMAGE:latest
                '''
            }
        }

        stage('Déploiement préprod') {
            steps {
                deployer(env.PREPROD, env.PREPROD_URL)
            }
        }

        stage('Tests fonctionnels (préprod)') {
            steps {
                script {
                    if (fileExists('tests/e2e')) {
                        sh '''
                            docker run --rm --network host --user $(id -u):$(id -g) -e HOME=/tmp \
                                -v "$WORKSPACE":/w -w /w -e BASE_URL=$PREPROD_URL \
                                mcr.microsoft.com/playwright/python:v1.48.0-jammy \
                                sh -c "pip install --user -q -r tests/requirements.txt && python -m pytest tests/e2e -v --junitxml=target/e2e-results.xml"
                        '''
                    } else {
                        echo 'Pas encore de tests Playwright (tests/e2e) : test de fumée HTTP'
                        sh '''
                            test "$(curl -s -o /dev/null -w '%{http_code}' $PREPROD_URL/)" = 200
                            test "$(curl -s -o /dev/null -w '%{http_code}' $PREPROD_URL/connexion)" = 200
                            test "$(curl -s -o /dev/null -w '%{http_code}' $PREPROD_URL/dashboard)" = 302
                        '''
                    }
                }
            }
            post {
                always {
                    junit allowEmptyResults: true, testResults: 'target/e2e-results.xml'
                }
            }
        }

        stage('Validation mise en production') {
            steps {
                timeout(time: 1, unit: 'HOURS') {
                    input message: "Préprod OK (${env.PREPROD_URL}). Déployer la version ${env.TAG} en production ?",
                          ok: 'Déployer en prod'
                }
            }
        }

        stage('Déploiement prod') {
            steps {
                deployer(env.PROD, env.PROD_URL)
            }
        }

        stage('Test de charge (prod)') {
            when { expression { fileExists('tests/load/locustfile.py') } }
            steps {
                sh '''
                    docker run --rm --network host --user $(id -u):$(id -g) \
                        -v "$WORKSPACE":/w -w /w locustio/locust:2.31.8 \
                        -f tests/load/locustfile.py --headless -u 20 -r 5 -t 1m \
                        --host $PROD_URL --csv target/locust --html target/locust.html
                '''
            }
            post {
                always {
                    archiveArtifacts allowEmptyArchive: true, artifacts: 'target/locust*'
                    publishHTML(target: [reportDir: 'target', reportFiles: 'locust.html',
                                         reportName: 'Rapport Locust', allowMissing: true,
                                         keepAll: true, alwaysLinkToLastBuild: true])
                }
            }
        }
    }

    post {
        success { archiveArtifacts artifacts: 'target/*.jar', fingerprint: true }
        always  { sh 'docker image prune -f >/dev/null || true' }
    }
}

// Copie le compose sur le serveur, fixe la version (TAG) dans .env, redémarre l'appli
// puis attend qu'elle réponde (Spring Boot met ~1 min à démarrer sur les VMs).
def deployer(String cible, String url) {
    sh """
        ssh ${cible} 'mkdir -p ~/covourca'
        scp deploy/docker-compose.yml ${cible}:covourca/docker-compose.yml
        ssh ${cible} 'cd ~/covourca && sed -i "s/^TAG=.*/TAG=${env.TAG}/" .env && docker compose pull -q app && docker compose up -d --remove-orphans'
        timeout 300 sh -c 'until curl -sf -o /dev/null ${url}/connexion; do sleep 5; done'
        echo "Application disponible sur ${url} (version ${env.TAG})"
    """
}
