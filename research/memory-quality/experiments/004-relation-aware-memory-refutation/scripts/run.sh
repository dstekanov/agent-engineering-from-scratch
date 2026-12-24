#!/bin/sh
set -eu
: "${W:?private scratch dir}" "${X:?upstream checkout}" "${KUBEBUILDER_ASSETS:?envtest assets}"
shasum -a 256 -c protocol.sha256
test "$(git -C "$X" rev-parse HEAD)" = cd5df3b178e24072ab28e3f93d65213ed31087e4
test -z "$(git -C "$X" status --porcelain)"
mkdir "$W/$1"
for layer in go native; do
  for reset in 1 2 3; do
    file="$W/$1/$layer-$reset"
    /usr/bin/time -l "$W/probe" "$layer" "$file.jsonl.gz" 2>"$file.private"
    gzip -t "$file.jsonl.gz"
    echo "complete $layer $reset"
  done
done
