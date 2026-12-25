#!/bin/bash
# Data step of the pre-release check (not part of gate.sh). Usage: run_all.sh <snapdir> <outdir>
# Snapshot: python3 -I audit/indep2-textos-2026-12-21/scripts/fetchp.py <snapdir> products (and collections), 1 request / 3 s, run through crawl_lock.
S=$1; O=${2:-/tmp/desc-checks-out}; mkdir -p $O; H=$(dirname $0); rc=0
for t in desc_vs_es.py es_consistency.py catalog_data.py collections_check.py; do python3 -I $H/$t --selftest || rc=1; done
python3 -I $H/cat_rules.py --selftest || rc=1
python3 -I $H/cargadores_voltaje.py --selftest || rc=1
python3 -I $H/cargadores_tabla.py --selftest || rc=1
python3 -I $H/verify_findings.py $S || rc=1
python3 -I $H/desc_vs_es.py $S $O/desc.json | tail -1
python3 -I $H/es_consistency.py $S $O/esc.json | tail -1
python3 -I $H/catalog_data.py $S $O/data.json | tail -1
python3 -I $H/collections_check.py $S $O/coll.json | tail -1
python3 -I $H/cargadores_voltaje.py $S/products-es.json > $O/cargadores.txt || rc=1; tail -1 $O/cargadores.txt
python3 -I $H/cargadores_tabla.py $S/products-es.json > $O/cargadores_tabla.txt || rc=1; head -1 $O/cargadores_tabla.txt
python3 -I $H/daily_sample.py $S | tail -1
exit $rc
