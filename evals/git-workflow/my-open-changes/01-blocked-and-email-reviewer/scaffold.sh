#!/usr/bin/env bash
# The case runs in an empty sandbox working directory, so the stub CLIs and
# their canned answers have to be copied in first.
set -euo pipefail

cp -R "$(dirname "$0")/../fixtures/bin" ./bin
cp -R "$(dirname "$0")/../fixtures/canned" ./canned
