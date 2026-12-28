#!/bin/bash
# Test of tr_compare.sh: a matching export passes, a changed value and a missing key fail.  bash release/tr_compare_test.sh
d=$(mktemp -d); here=$(dirname "$0")
printf 'a.b\tCoșul dvs.\nc.d\tPlătiți\n' > "$d/ref.tsv"
echo '{"data":{"translatableResource":{"translations":[{"key":"a.b","value":"Coșul dvs."},{"key":"c.d","value":"Plătiți"},{"key":"x","value":"y"}]}}}' > "$d/good.json"
echo '{"data":{"translatableResource":{"translations":[{"key":"a.b","value":"Coșul tău"},{"key":"c.d","value":"Plătiți"}]}}}' > "$d/changed.json"
echo '{"data":{"translatableResource":{"translations":[{"key":"a.b","value":"Coșul dvs."}]}}}' > "$d/missing.json"
ok=1
bash "$here/tr_compare.sh" "$d/ref.tsv" "$d/good.json" >/dev/null || { echo "FAIL good"; ok=0; }
bash "$here/tr_compare.sh" "$d/ref.tsv" "$d/changed.json" >/dev/null && { echo "FAIL changed"; ok=0; }
bash "$here/tr_compare.sh" "$d/ref.tsv" "$d/missing.json" >/dev/null && { echo "FAIL missing"; ok=0; }
rm -rf "$d"; [ $ok = 1 ] && echo "tr_compare test ok" || exit 1
