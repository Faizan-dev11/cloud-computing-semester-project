#!/usr/bin/env bash
# Wait until the live site is healthy and reports the expected version.
# Usage: verify_deployment.sh <base-url> <expected-version>
set -euo pipefail

url="${1:?base URL is required}/health"
expected="${2:?expected version is required}"
deadline=$((SECONDS + ${TIMEOUT_SECONDS:-420}))

while ((SECONDS < deadline)); do
  body="$(curl --silent --show-error --fail --max-time 15 "$url" || true)"
  if [[ "$body" == *"\"version\":\"$expected\""* && "$body" == *'"status":"ok"'* ]]; then
    echo "Verified: $url is running version $expected"
    exit 0
  fi
  echo "Waiting for version $expected. Last answer: ${body:-none}"
  sleep "${INTERVAL_SECONDS:-10}"
done

echo "Version $expected did not become healthy in time." >&2
exit 1
