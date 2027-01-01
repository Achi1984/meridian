#!/bin/sh
# Run in a fresh checkout from research/sa21-40.
set -eu
(
    cd ../sa01-20
    if [ "${1:-}" = "--fetch-from-clone" ]; then
        sh sa_inputs.sh
    fi
    sha256sum -c sa_inputs.sha256
)
for f in old.json middle.json now.json algo_state.json legs.csv exits.csv books.json daily.csv.gz re_result.csv; do
    cp "../sa01-20/$f" "$f"
done
sh check.sh
