#!/bin/bash
# Сверка системных строк темы с эталоном ПОСЛЕ публикации (шаг выкладки, R38/R39).
# Запуск: bash tr_compare.sh <эталон.tsv key<TAB>value> <экспорт.json из translations(locale,outdated:false){key value}> [путь jq к массиву]
# Вывод: число расхождений и первые 5; код выхода 1, если есть расхождения или в экспорте нет ключей эталона.
# Эталон ro: /mnt/project-files/mi-patin/audit/ax-1224/tr-ref/ro.tsv
# Порядок: публикация -> экспорт -> этот скрипт -> при расхождениях перезапись эталона translationsRegister -> повторная сверка.
set -u
ref="$1"; exp="$2"; path="${3:-.data.translatableResource.translations}"
t=$(mktemp); r=$(mktemp)
jq -r "$path[]|\"\(.key)\t\(.value)\"" "$exp" | sort > "$t" || { echo "ОШИБКА: экспорт не читается"; exit 2; }
sort "$ref" > "$r"
n=$(wc -l < "$r")
miss=$(join -t$'\t' -v1 "$r" "$t" | wc -l)
diff=$(join -t$'\t' "$r" "$t" | awk -F'\t' '$2!=$3' | wc -l)
echo "эталон $n ключей: отсутствуют $miss, отличаются $diff"
join -t$'\t' "$r" "$t" | awk -F'\t' '$2!=$3{print "  "$1": "$3}' | head -5 | cut -c1-200
rm -f "$t" "$r"
[ "$miss" -eq 0 ] && [ "$diff" -eq 0 ]
