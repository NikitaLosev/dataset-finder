# Промпт LLM-судьи

Каждую из 8 задач разметки (4 судьи x 2 части пула) выполнял отдельный субагент Claude Code с чистым контекстом: он не видел ни этот разговор, ни код, ни выдачи систем, ни метки других судей. Модель субагента задавалась явно:

| Судья | Заявленная модель | Фактические вызовы по логам прокси | Куратор |
|---|---|---|---|
| fable-5.2 | Claude Fable 5.2 | часть 1: 3 `fable-5-2` + 23 `opus-5`; части 2 и 3: `fable-5-2` | Лосев |
| opus-5.5 | Claude Opus 5.5 | часть 1: 4 `opus-5-5` + 47 `opus-5`; часть 2: `opus-5-5`; часть 3: 7 `opus-5-5` + 6 `opus-5` | Фадеев |
| sonnet-5.5 | Claude Sonnet 5.5 | части 1-3: в основном `sonnet-5` (2-6 вызовов `sonnet-5-5`) | Глухов |
| haiku-5.5 | Claude Haiku 5.5 | части 1-3: полностью `haiku-5-5` | Данилов |

При разметке части 1 резервный прокси переключал часть запросов `fable-5.2` и `opus-5.5` на `opus-5`, поэтому их согласие на части 1 выше (`kappa = 0,934`), чем на части 2 (`0,901`), где работали разные модели

Ниже дословный текст задачи, отличались только `{judge}` и `{part}`. Пути к проекту заменены на `<project>`

```text
You are relevance judge `{judge}` in a 4-judge evaluation panel for an information retrieval course project. Your job: assign a graded relevance label (0, 1 or 2) to every (query, dataset card) pair in ONE batch file. Accuracy matters more than speed.

Read ONLY these two files:
1. <project>/judgments/JUDGING_RULE.md : the judging rule. Follow it exactly (the query Narrative is the authority; when unsure between two grades pick the lower; ignore document order and popularity).
2. <project>/judgments/batches/part{part}.md : 15 queries, about 400 documents in total (part 1: q01-q15, 419 docs; part 2: q16-q30, 394 docs). Each query starts with `# qXX: <query>`, then a `Narrative:` line, then documents as blocks starting with `## qXX | doc N | <doc_id>`. The file is large (~260 KB): read it with the Read tool in chunks (offset/limit, about 300-400 lines per call) until the end. Do not skip parts.

Independence rules: do not open any other project file (no other judges' labels in judgments/labels/, no results/, no pool.jsonl, no code). Do not browse the web. Do not run the search system.

Output file: <project>/judgments/labels/{judge}_part{part}.jsonl
One JSON object per line, exactly: {"query_id": "q01", "doc_id": "owner/name", "label": 2}
- copy doc_id exactly from the `## ` header line
- work query by query: after judging all documents of a query, append its lines to the output file with Bash (`cat >> <file> <<'EOF'` ... `EOF`), so progress is saved
- every document gets exactly one label; never skip one

When finished, run: python3 <project>/scripts/check_labels.py {judge} {part}
If it does not print OK, fix the missing/extra/duplicate pairs (judge the missing ones properly) and re-run until it prints OK.

Final answer: one line with the label counts (e.g. `0: 210, 1: 120, 2: 89`) plus the checker's last line. Nothing else.
```

## Второй раунд (доразметка, часть 3)

После исправления языков в тексте документа (см. README, раздел "Исправление после разбора ошибок") те же четыре судьи той же моделью и тем же промптом разметили `judgments/batches/part3.md`: 60 пар по 13 запросам. В промпте отличались только номер части и счетчики (13 queries, 60 documents). В часть входят:

- 22 новые пары: документы, которые после исправления попали в топ-10 какой-либо конфигурации и не были размечены
- 38 пар из первого раунда, где у документа больше 10 языков: в первом раунде судья видел первые 10 кодов по алфавиту и мог не узнать, что в датасете есть нужный язык. Во втором раунде судья видит названия до 40 языков (сначала частые в корпусе) и сколько их всего

Метки второго раунда заменяют метки первого для перемеченных пар (`finder/judges.py`, `load_labels`), пул обоих раундов: `pool.jsonl` и `pool_round2.jsonl`

## Третий раунд (доразметка, часть 4)

Исходный кэш эмбеддингов не сохранился, а k-means в IVF-PQ расходится уже от разницы эмбеддингов порядка 1e-7 (CPU против MPS). Поэтому центроиды IVF и кодбуки PQ теперь заморожены в `data/ann/`, а выдачи пересчитаны с ними. В топ-10 двух конфигураций v2 попали 2 пары, которых не было в пулах раундов 1 и 2. Их по тому же промпту разметили те же четыре судьи: `judgments/batches/part4.md`, пул `judgments/pool_round3.jsonl`, сборка `python -m finder.runs --round3`. В промпте отличались только номер части и счетчики (2 queries, 2 documents)
