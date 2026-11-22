# Лабораторна №8: пункти 7–13

Усі пункти виконано в гілці lab8. База: `instance/data.sqlite`.
Міграція тегів: `d4f1b13e5952_add_tags_and_post_tags.py`.
Резервна копія до неї: `instance/data.sqlite.before_tags.20261122_161358.bak`.
Усі дописи та автори до міграції збережені; upgrade/downgrade перевірено на копії.

## Результати

- Пункт 7, до нових даних: olha (id=2) — дописи 1 і 2; misha (id=1) — порожній список.
  Оригінальний вивід збережено в `07_authors_before_preparation.log`.
- Пункт 8: через браузерну форму створено допис 3 з автором misha.
- Пункти 9–10: Tag і post_tags; через flask shell та append() прив'язано теги.
  Допис 1: Python, Flask. Тег Python: дописи 1, 2 на момент перевірки.
- Пункти 11–12: через форму створено допис 4 з тегами Python, SQLAlchemy.
  Після повторного читання БД обидва теги збережені; сторінку перевірено в браузері.
- Пункт 13: використано наявні записи, додано тільки один відсутній допис.
  Підсумок: 5 дописів, 2 автори, 3 теги; усі дописи мають авторів.

| Варіант запиту | Кількість дописів | Кількість SELECT |
|---|---:|---:|
| Без .options() | 5 | 8 |
| joinedload(Post.author) + selectinload(Post.tags) | 5 | 2 |

Окремі запуски flask shell, однаковий ORDER BY Post.id, однаковий результат.
Лічильник before_cursor_execute активний тільки навколо запиту й циклу, рахує SELECT.
SQLALCHEMY_ECHO читається з оточення до db.init_app().
8 = один запит дописів + два запити різних авторів + п'ять запитів тегів.
2 = дописи разом з авторами через JOIN + один запит усіх тегів.

Код: `../../scripts/lab8/13_lazy.py` і `../../scripts/lab8/13_eager.py`.
Повний вивід з ECHO: `13_lazy.log`, `13_eager.log`.
Лише фактично пораховані SQL: `13_lazy.sql.log`, `13_eager.sql.log`.
Результати: однойменні JSON, таблиця: `13_comparison.csv`.
Перевірки: 87 тестів пройшли; після усунення autoflush-попередження повторно
пройшли тести дописів і нові тести зв'язків. db check не виявив розбіжностей.

## Скріншоти

Готові браузерні скріншоти в `screenshots/`:
- `lab8-08-form.png`: обраний автор misha;
- `lab8-08-result.png`: створений допис 3, автор misha;
- `lab8-11-form.png`: обрано Python і SQLAlchemy;
- `lab8-12-tags.png`: допис 4, автор і два оформлені теги.

Якщо потрібні саме скріншоти термінала, відкрий PowerShell:

```powershell
Set-Location 'D:\UNIVERSYTY\WebPython\flask_app_Venhrynovych'
# 7: саме історичний результат ДО підготовки даних
Get-Content .\reports\lab8\07_authors_before_preparation.log -Encoding UTF8
# 9: успішна міграція, збереження дописів, зовнішні ключі
Get-Content .\reports\lab8\09_upgrade.log -Encoding UTF8
# 10: обидва напрямки зв'язку
Get-Content .\reports\lab8\10_tags_append.log -Encoding UTF8
# 11: підтвердження повторним читанням БД
Get-Content .\reports\lab8\11_verify_form.log -Encoding UTF8
# 13: підсумкова таблиця
Import-Csv .\reports\lab8\13_comparison.csv | Format-Table -AutoSize
```

Для живого повторення пункту 13 (два окремі процеси):

```powershell
$env:SQLALCHEMY_ECHO='1'
"exec(open('scripts/lab8/13_lazy.py', encoding='utf-8').read())" | .\.venv\Scripts\python.exe -X utf8 -m flask --app app shell
"exec(open('scripts/lab8/13_eager.py', encoding='utf-8').read())" | .\.venv\Scripts\python.exe -X utf8 -m flask --app app shell
Remove-Item Env:SQLALCHEMY_ECHO
```

У кадрі: запити SELECT, п'ять дописів з авторами/тегами та MEASUREMENT з 8 або 2.
Для початкового пункту 7 використовуй збережений журнал: тепер у misha вже є дописи.

Для повторного відкриття сторінок:

```powershell
.\.venv\Scripts\python.exe -m flask --app app run --port 8088 --no-reload --no-debugger
```

- http://127.0.0.1:8088/post/create — списки Автор і Tags;
- http://127.0.0.1:8088/post/3 — автор misha;
- http://127.0.0.1:8088/post/4 — теги Python та SQLAlchemy.

Підготуй титульну сторінку/оформлення звіту відповідно до вимог викладача,
додай готові скріншоти, термінальні скріни та таблицю. Коміт і push не виконувалися.
