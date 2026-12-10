#!/usr/bin/env bash
# Vercel "Ignored Build Step": exit 0 skips the deployment, exit 1 builds.
# Branches written by jobs (spikes, source scans, accuracy checks) hold data only, never a site,
# and each push would use one of the account's 100 free deployments a day.
case "${VERCEL_GIT_COMMIT_REF:-}" in
  spike/*|spike-results/*|source-scan/*|source-scan-results/*|checks/*)
    echo "skip: job data branch ${VERCEL_GIT_COMMIT_REF}"; exit 0 ;;
esac
echo "build: ${VERCEL_GIT_COMMIT_REF:-unknown}"; exit 1
