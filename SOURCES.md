# Источники

Идентификаторы стоят в третьей колонке `data/*.tsv`. Лицензии проверены по файлам `LICENSE` в клонах 2026-12-22.
Тексты самих книг в репозиторий не входят, только список словоформ и их частоты.

## `hunspell-cu`
- https://github.com/slavonic/hunspell-cu, коммит `e6ca6a14b88478d2a7f38d2fe636ccec7c0c0a6f` (2018)
- MIT, © 2018 Slavonic Computing Initiative
- Взято: все формы `cu.dic` без NFD-дублей и без вторых записей с прописной `Оу҆` (их добавляет сборщик);
  999 числительных, развёрнутых до 9999 по правилам `cu.aff`; TRY, KEY, REP, MAP для `hunspell.aff`.
- Собран в том числе из текстов orthlib.ru: он знает 98–100 % слов акафистов, молебнов, «Алфавита духовного»
  и жития Марии Египетской, которых нет в остальных источниках. Эти тексты не годятся для сравнения с ним.

## `cu-md-sandbox`
- https://github.com/slavonic/cu-md-sandbox, коммит `e92e8d19f7a2e418dba011cc70028601df645a0f` (2026-12-14)
- MIT, © 2018 Slavonic Computing Initiative
- Взято: словоформы и частоты 28 книг.
- Не взято 7 книг: по их README это OCR без вычитки (`AugmentedPsalter1993`, `MineyaDopolnitelnaya2018`,
  `MineyaNovember1994`, `MineyaObshchayaNovomuchenikam2012`, `PecherskayaMineya2007`), происхождение текста
  не указано, а следы похожи на OCR (`PostnayaTriod1915`), полугражданская орфография (`StJamesLiturgyBulg1948`).

## `translator`
- https://github.com/slavonic/translator, коммит `519b603afbd898d8011a5a85c8931251eb656118` (2026-12-16)
- MIT, © 2022 Mike Kroutikov
- Взято: `data/cu-words-errata.txt` (формы с исправлениями), `cu-words-untitlo.txt` и `cu-words-civic.txt`
  (таблица `tables/cu-civic.tsv`). Помета источника ставится, только если формы нет в `elis`.

## `elis`
- `data/elis.txt` из того же `translator`: Елизаветинская Библия.
- В `translator` файл лежит под MIT; по README он взят из https://github.com/typiconman/ponomar
  (`Ponomar/languages/cu/bible/elis`), а Ponomar распространяется под GPL-3. Отдельного разрешения
  на смену лицензии в репозиториях не найдено.
- Сам текст (1751) — общественное достояние. Отсюда взяты только отдельные словоформы и их частоты;
  ни текст, ни его разметка в репозиторий не входят.
- Только из этого источника — 10 922 формы из 145 769 (7,5 %); их можно отобрать по третьей колонке `data/cu.tsv`.

# Использовано при сборке таблицы, в данные не входит

- https://github.com/pgmmpk/cslavonic, коммит `54c69019f7c5ed7fd91a992c8b6e5c0900368d49`, MIT, © 2016 Mike Kroutikov:
  `expand_titlo` раскрывает титла у форм, которых нет в `cu-words-untitlo.txt`.

# Только для проверки, в данные не входит

- https://github.com/slavonic/orthlib, коммит `fb99c4f1051e7e98f8296e044ccf4134ec200b5e`: «Ифика иерополитика»,
  «Книга правил», Пролог. В репозитории указана MIT, но это зеркало orthlib.ru; права на набор не выяснены.
- https://github.com/typiconman/Perl-Lingua-CU (Artistic/GPL, как Perl): перевод HIP в Unicode.
