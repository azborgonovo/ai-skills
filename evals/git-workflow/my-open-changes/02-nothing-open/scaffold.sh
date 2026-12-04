#!/usr/bin/env bash
# The user has no open merge requests, so both lists come back empty.
set -euo pipefail

cp -R "$(dirname "$0")/../fixtures/bin" ./bin
cp -R "$(dirname "$0")/../fixtures/canned" ./canned
echo '[]' > ./canned/created_by_me.json
echo '[]' > ./canned/assigned_to_me.json
