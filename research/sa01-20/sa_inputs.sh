#!/bin/sh
# Run in this directory in a Git clone. Only reads Git objects.
set -eu
mt() { git show "$1:meridian-forward-mt.json" > "$2"; }
mt 4798d720eaed722229047f54bf5fd6b6d49e37e0 old.json
mt a9c0e71f8c696db7358b422ec8809a9393625434 middle.json
mt 98324cd51100efdfd36958ce870938c0ffd7e8e3 now.json
ts=ebcc356fabcc8023e0045d1e49bb78a7d7af654f
git show "$ts:research/ts61/legs.csv" > legs.csv
git show "$ts:research/ts61/daily.csv.gz" > daily.csv.gz
git show 4dd2d4d6ff9054db0f3be5935761d485cd869bf5:research/ts51/data/exits.csv > exits.csv
git show f9f7c5505166a225fcb8d92cb53efb4c77c29139:state.json > algo_state.json
sha256sum -c sa_inputs.sha256
