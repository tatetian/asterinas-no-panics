#!/bin/bash
# Fetches the pinned Asterinas tree that provides OSTD, OSDK and the regression tests,
# and installs a private cargo-osdk that builds against it.
# Usage: scripts/setup.sh [<asterinas repository>]
set -e
cd "$(dirname "$0")/.."
REPO=${1:-https://github.com/asterinas/asterinas.git}
REV=$(cat ASTERINAS_REV)
if [ ! -d asterinas/.git ]; then
    git clone --no-checkout "$REPO" asterinas
fi
git -C asterinas checkout -q "$REV"
# The Asterinas workspace excludes `osdk`. If this directory is itself inside another Cargo
# workspace, Cargo would pick that one up, so make `osdk` its own workspace root
# while it is being installed.
grep -q '^\[workspace\]' asterinas/osdk/Cargo.toml || printf '\n[workspace]\n' >> asterinas/osdk/Cargo.toml
(cd asterinas && OSDK_LOCAL_DEV=1 cargo install cargo-osdk --path osdk --root ../.osdk --target-dir ../target/osdk-build)
git -C asterinas checkout -q osdk/Cargo.toml
