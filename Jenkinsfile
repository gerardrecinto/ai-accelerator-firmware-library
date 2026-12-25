// Patch validation. Multibranch pipeline, triggered by the GitHub (or Gerrit) webhook.
//   GitHub: webhook to https://<jenkins>/github-webhook/  (events: push, pull_request)
//   Gerrit: Gerrit Trigger plugin, patchset-created
// Only the components a patch touches, and everything that depends on them, are built.
pipeline {
  agent { docker { image 'aiafl:dev'; args '-u root' } }
  triggers { githubPush() }
  options { timestamps(); timeout(time: 30, unit: 'MINUTES'); disableConcurrentBuilds(abortPrevious: true) }
  environment { OUT = "${WORKSPACE}/artifacts" }
  stages {
    stage('Which components') {
      steps {
        script {
          def base = env.CHANGE_TARGET ? "origin/${env.CHANGE_TARGET}" : 'HEAD~1'
          def json = sh(returnStdout: true,
                        script: "git diff --name-only ${base}...HEAD | python3 tools/affected.py").trim()
          env.AFFECTED = json
          echo "affected, dependencies first: ${json}"
        }
      }
    }
    stage('Gates') {
      parallel {
        stage('API hash')   { steps { sh 'python3 tools/sdk.py api-check' } }
        stage('Licenses')   { steps { sh 'python3 tools/license_check.py' } }
        stage('Tool tests') { steps { sh 'python3 -m pytest -q tests/tools aggregator/tests' } }
      }
    }
    stage('Build and test each affected component') {
      when { expression { env.AFFECTED != '[]' } }
      steps {
        script {
          def comps = readJSON(text: env.AFFECTED)
          def branches = [:]
          comps.each { c ->
            branches[c] = {
              sh "ci/component_build.sh ${c}"
            }
          }
          parallel branches
        }
      }
    }
    stage('Integrated lanes') {
      when { expression { env.AFFECTED != '[]' } }
      steps { sh 'python3 tools/run_lanes.py --lanes api,unit,asan,tsan,tidy,cppcheck,qemu,matrix --jobs 4 --out artifacts/results.json' }
    }
  }
  post {
    always {
      archiveArtifacts artifacts: 'artifacts/**', allowEmptyArchive: true
    }
  }
}
