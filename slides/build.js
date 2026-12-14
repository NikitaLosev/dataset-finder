// Сборка презентации защиты: node slides/build.js
// Все числа берутся из results/*.json, чтобы слайды совпадали с репозиторием
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..");
const SKILL = process.env.PPTX_SKILL || "";
const OUT = path.join(__dirname, "dataset_finder_team20.pptx");

const e2e = JSON.parse(fs.readFileSync(path.join(ROOT, "results/e2e.json"), "utf8"));
const results = JSON.parse(fs.readFileSync(path.join(ROOT, "results/results.json"), "utf8"));
const ann = JSON.parse(fs.readFileSync(path.join(ROOT, "results/ann.json"), "utf8"));
const scale = JSON.parse(fs.readFileSync(path.join(ROOT, "results/ann_scale.json"), "utf8"));

// region данные
const rows = {};
for (const r of results.main_table) rows[r.system] = r;
const abl = {};
for (const group of Object.values(results.ablations)) {
  for (const r of group) abl[r.system] = r;
}
const RRF_K = 60; // finder/config.py
const sig = (metric, comparison) => results.significance.find((t) => t.metric === metric && t.comparison === comparison);
const expl = (metric, comparison) => results.exploratory.tests.find((t) => t.metric === metric && t.comparison === comparison);
// Десятичная запятая везде, как в демо и в речи
const fix = (x, digits) => x.toFixed(digits).replace(".", ",");
const f3 = (x) => fix(x, 3);
const f2 = (x) => fix(x, 2);
const f1 = (x) => fix(x, 1);
const signed = (x) => (x >= 0 ? "+" : "-") + f3(Math.abs(x));
const pv = (p) => (p < 0.001 ? "< 0,001" : f3(p));
const rangeStr = (a, b) => `${f2(a)}-${f2(b)}`;
// Согласование с числом: ruPlural(463, ["двойка", "двойки", "двоек"]) дает "463 двойки"
const ruPlural = (n, [one, few, many]) => {
  const k = Math.abs(n) % 100;
  if (!Number.isInteger(n)) return few;
  if (k % 10 === 1 && k !== 11) return one;
  if (k % 10 >= 2 && k % 10 <= 4 && (k < 12 || k > 14)) return few;
  return many;
};
const times = (x, digits = 1) => {
  const n = Number(x.toFixed(digits));
  return `в ${fix(x, digits)} ${ruPlural(n, ["раз", "раза", "раз"])}`;
};
const agreement = results.agreement;
const judges = ["fable-5.2", "opus-5.5", "sonnet-5.5", "haiku-5.5"];
const stabilityMain = results.judge_stability.main.judges;
const stabilityAll = results.judge_stability.all.judges;
const langFix = results.exploratory.language_fix;
const realSet = ann.sets.real;
const ivfpq16 = realSet.ivf_pq.find((r) => r.nprobe === 16);
const scale15 = scale.scales.find((s) => s.n_docs === 15000);
const scale100 = scale.scales.find((s) => s.n_docs === 100000);
const scale500 = scale.scales.find((s) => s.n_docs === 500000);
const sl1000_16 = scale.ivf_pq_shortlist1000.find((r) => r.nprobe === 16);
const sl1000_32 = scale.ivf_pq_shortlist1000.find((r) => r.nprobe === 32);
const lineCount = (file) => fs.readFileSync(path.join(ROOT, file), "utf8").split("\n").filter(Boolean).length;
const round3Pairs = lineCount("judgments/labels/fable-5.2_part4.jsonl");
const round1Pairs = agreement.pairs - agreement.round2.new_pairs - round3Pairs;
const queryText = {};
for (const line of fs.readFileSync(path.join(ROOT, "judgments/queries.jsonl"), "utf8").split("\n").filter(Boolean)) {
  const q = JSON.parse(line);
  queryText[q.query_id] = q.text;
}
// endregion

// region тема
const THEME = {
  name: "Dataset Finder",
  headFontFace: "Arial",
  bodyFontFace: "Arial",
  // Палитра в духе Hugging Face Hub: желтый, оранжевый, графит, светлые карточки
  colors: {
    dk1: "0B0F19",
    lt1: "FFFFFF",
    dk2: "111827",
    lt2: "F3F4F6",
    accent1: "FFD21E",
    accent2: "FF9D00",
    accent3: "6B7280",
    accent4: "E5484D",
    accent5: "16A34A",
    accent6: "3B82F6",
    hlink: "FF9D00",
    folHlink: "6B7280",
  },
};
const HEX = THEME.colors;
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Dataset Finder, команда 20";
pres.author = "Команда 20";
// Цвета литералами: схемные цвета pptxgenjs без своей темы Keynote и PowerPoint рисуют по-разному
const C = {
  text1: HEX.dk1, text2: HEX.dk2, background1: HEX.lt1, background2: HEX.lt2,
  accent1: HEX.accent1, accent2: HEX.accent2, accent3: HEX.accent3,
  accent4: HEX.accent4, accent5: HEX.accent5, accent6: HEX.accent6,
};
// endregion

// region макеты
pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: C.text2 },
  objects: [
    { rect: { x: 0.8, y: 1.55, w: 1.2, h: 0.12, fill: { color: C.accent1 }, line: { color: C.accent1, width: 0 } } },
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 1.9, w: 11.7, h: 1.3, fontSize: 54, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 3.4, w: 11.7, h: 3.2, fontSize: 21, color: C.background2, valign: "top", margin: 0 }, text: "" } },
  ],
});
// Итоговый слайд: заголовок вверху, чтобы восемь выводов легли равномерно
pres.defineSlideMaster({
  title: "SUMMARY_DARK",
  background: { color: C.text2 },
  objects: [
    { rect: { x: 0.8, y: 0.6, w: 1.2, h: 0.12, fill: { color: C.accent1 }, line: { color: C.accent1, width: 0 } } },
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 0.85, w: 11.7, h: 1.25, fontSize: 32, bold: true, color: C.background1, valign: "middle", align: "left", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: C.background1 },
  margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { rect: { x: 0, y: 0, w: 13.333, h: 0.12, fill: { color: C.accent1 }, line: { color: C.accent1, width: 0 } } },
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.3, w: 12.1, h: 0.85, fontSize: 26, bold: true, color: C.text1, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { rect: { x: 0.6, y: 6.88, w: 12.1, h: 0.01, fill: { color: "E5E7EB" }, line: { color: "E5E7EB", width: 0 } } },
  ],
  slideNumber: { x: 12.2, y: 7.0, w: 0.5, h: 0.3, fontSize: 12, color: C.accent3, align: "right" },
});
// endregion

// region заметки докладчика: текст из SPEECH.md, иначе запасной текст слайда
const SPEECH_PATH = path.join(__dirname, "SPEECH.md");
const speech = {};
if (fs.existsSync(SPEECH_PATH)) {
  const parts = fs.readFileSync(SPEECH_PATH, "utf8").split(/^## Слайд (\d+)\.[^\n]*\n/m);
  for (let i = 1; i < parts.length; i += 2) speech[Number(parts[i])] = parts[i + 1].split(/^## /m)[0].trim();
}
const fallbackNotes = (slide, value) => {
  slide.fallbackNotes = value;
};
// endregion

// region помощники
const text = (slide, value, opts) => slide.addText(value, { isTextBox: true, margin: 0, color: C.text1, fontSize: 16, valign: "top", ...opts });
const card = (slide, name, x, y, w, h, fill) =>
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    objectName: name, x, y, w, h, rectRadius: 0.12,
    fill: { color: fill || C.background2 }, line: { color: fill ? fill : "E5E7EB", width: fill ? 0 : 0.75 },
  });
const stat = (slide, name, x, y, w, big, label, color, bigSize = 36, labelSize = 14, h = 1.72) => {
  const compact = h < 1.72;
  card(slide, name, x, y, w, h);
  text(slide, big, { objectName: name + " value", x: x + 0.22, y: y + (compact ? 0.1 : 0.18), w: w - 0.44, h: compact ? 0.7 : 0.82, fontSize: bigSize, bold: true, color: color || C.accent2, valign: "middle" });
  text(slide, label, { objectName: name + " label", x: x + 0.22, y: y + (compact ? 0.82 : 1.0), w: w - 0.44, h: compact ? h - 0.9 : 0.62, fontSize: labelSize, color: C.text1 });
};
// Строка источника внизу слайда, как в докладах НИС
const source = (slide, value) =>
  text(slide, "Источник: " + value, { objectName: "source", x: 0.6, y: 6.6, w: 12.1, h: 0.25, fontSize: 12, color: C.accent3 });
const hdr = (t) => ({ text: t, options: { bold: true, color: HEX.dk1, fill: { color: HEX.accent1 }, fontSize: 13 } });
const chartText = {
  catAxisLabelFontFace: "Arial", valAxisLabelFontFace: "Arial", dataLabelFontFace: "Arial",
  legendFontFace: "Arial", titleFontFace: "Arial",
  catAxisLabelColor: HEX.dk1, valAxisLabelColor: "6B7280", dataLabelColor: HEX.dk1,
  catAxisLabelFontSize: 12, valAxisLabelFontSize: 11, dataLabelFontSize: 11, legendFontSize: 12,
  valGridLine: { color: "E5E7EB", size: 0.75 }, catGridLine: { style: "none" },
};
// Шапка слайда: один вывод в заголовке, длинный переносится на вторую строку
const TOTAL = 16;
const TOP = 1.3;
const head = (slide, title, fontSize) => {
  // Размер задаем на самом тексте: опция fontSize у плейсхолдера в файл не попадает
  slide.addText([{ text: title, options: { fontSize: fontSize || (title.length > 56 ? 22 : 26) } }], { placeholder: "title" });
};
// Темная карточка с большим числом
const bigCard = (slide, name, x, y, w, h, big, label, bigSize = 30) => {
  card(slide, name, x, y, w, h, HEX.dk1);
  text(slide, big, { objectName: name + " value", x: x + 0.22, y: y + 0.08, w: w - 0.44, h: 0.6, fontSize: bigSize, bold: true, color: HEX.accent1, valign: "middle" });
  text(slide, label, { objectName: name + " label", x: x + 0.22, y: y + 0.7, w: w - 0.44, h: h - 0.78, fontSize: 14, color: HEX.lt1 });
};
// Светлая карточка с числом: число сверху, подпись в две-три строки
const smallStat = (slide, name, x, y, w, h, big, label, color, bigSize = 26) => {
  card(slide, name, x, y, w, h);
  text(slide, big, { objectName: name + " value", x: x + 0.22, y: y + 0.08, w: w - 0.44, h: 0.55, fontSize: bigSize, bold: true, color: color || C.accent2, valign: "middle" });
  text(slide, label, { objectName: name + " label", x: x + 0.22, y: y + 0.66, w: w - 0.44, h: h - 0.72, fontSize: 14 });
};
// Серая карточка с пояснением к данным: жирное начало и короткий текст
const note = (slide, name, x, y, w, h, lead, body, { fill = "EEF0F3", fontSize = 14 } = {}) => {
  card(slide, name, x, y, w, h, fill);
  text(slide, [{ text: lead + ": ", options: { bold: true } }, { text: body }], { objectName: name + " text", x: x + 0.22, y: y + 0.08, w: w - 0.44, h: h - 0.16, fontSize, valign: "middle" });
};
// endregion

// region 1 титул
pres.addSection({ title: "Введение" });
let s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Введение" });
s.addText("Dataset Finder", { placeholder: "title" });
s.addText(
  [
    { text: "Ищем датасеты на Hugging Face по описанию задачи, 15 000 карточек", options: { breakLine: true, fontSize: 26, bold: true } },
    { text: " ", options: { breakLine: true, fontSize: 12 } },
    { text: "Команда 20: Лосев, Фадеев, Глухов, Данилов", options: { breakLine: true } },
    { text: "Deep Learning for Search, финальный проект, декабрь 2026", options: { breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 12 } },
  ],
  { placeholder: "body" },
);
// Пример запроса на титуле
const titleQ = "q13";
card(s, "title example", 0.8, 5.6, 11.7, 0.95, "1F2937");
text(s, [
  { text: "Пример запроса: ", options: { bold: true, color: C.accent1 } },
  { text: `"${queryText[titleQ]}"` },
], { objectName: "title example text", x: 1.05, y: 5.65, w: 11.2, h: 0.85, fontSize: 16, color: C.background1, valign: "middle" });
s.addShape(pres.shapes.OVAL, { objectName: "motif dot", x: 11.4, y: 0.8, w: 1.1, h: 1.1, fill: { color: C.accent1 }, line: { color: C.accent1, width: 0 } });
fallbackNotes(s, "Dataset Finder, команда 20");
// endregion

// region 2 проблема
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Введение" });
head(s, "Найти датасет по описанию задачи быстрее 200 мс");
// Путь пользователя на примере q13: запрос, кандидаты, топ-10 с метками судей
const flowQ = "q13";
const flowRuns = JSON.parse(fs.readFileSync(path.join(ROOT, "results/runs.json"), "utf8")).runs.final[flowQ].slice(0, 10);
const flowQrels = {};
for (const line of fs.readFileSync(path.join(ROOT, "judgments/qrels.jsonl"), "utf8").split("\n").filter(Boolean)) {
  const r = JSON.parse(line);
  if (r.query_id === flowQ) flowQrels[r.doc_id] = r.relevance;
}
const flowFull = flowRuns.filter((d) => flowQrels[d] === 2).length;
const flowPart = flowRuns.filter((d) => flowQrels[d] === 1).length;
text(s, "Пользователь задает в одном тексте сразу задачу, язык, модальность и лицензию, система возвращает топ-10 карточек из 15 000", { objectName: "lead", x: 0.6, y: TOP, w: 12.1, h: 0.4, fontSize: 16, valign: "middle" });
const flowY = 1.9;
const flowBox = (name, x, w, step, body, fill, color) => {
  card(s, name, x, flowY, w, 1.85, fill);
  text(s, step, { objectName: name + " step", x: x + 0.22, y: flowY + 0.1, w: w - 0.44, h: 0.4, fontSize: 16, bold: true, color: color === HEX.lt1 ? HEX.accent1 : HEX.dk1 });
  text(s, body, { objectName: name + " body", x: x + 0.22, y: flowY + 0.52, w: w - 0.44, h: 1.25, fontSize: 14, color: color || HEX.dk1 });
};
flowBox("flow query", 0.6, 3.5, "1. Запрос", `"${queryText[flowQ]}"`, HEX.dk1, HEX.lt1);
flowBox("flow search", 4.7, 3.4, "2. Кандидаты", "BM25 по словам + MiniLM по смыслу, слияние RRF", null);
flowBox("flow out", 8.7, 4.0, "3. Топ-10", [
  { text: "реранкер переставляет первые 50", options: { breakLine: true } },
  ...flowRuns.slice(0, 2).map((d, i) => ({ text: `${i + 1}. ${d.split("/").pop()}`, options: { breakLine: true } })),
  { text: `${flowFull} релевантных, ${flowPart} частично`, options: { bold: true } },
], HEX.accent1);
for (const [name, x] of [["flow arrow 1", 4.12], ["flow arrow 2", 8.12]]) {
  s.addShape(pres.shapes.LINE, { objectName: name, x, y: flowY + 0.92, w: 0.55, h: 0, line: { color: C.accent3, width: 2, endArrowType: "triangle" } });
}
card(s, "problem stat", 0.6, 4.0, 4.6, 1.9);
text(s, `${rows.final.latency_ms.toFixed(0)} мс`, { objectName: "problem stat value", x: 0.82, y: 4.1, w: 4.2, h: 0.75, fontSize: 40, bold: true, color: C.accent2, valign: "middle" });
text(s, `медиана поиска по 30 запросам без HTTP; в демо через браузер ${e2e.final_only.median_ms.toFixed(0)} мс`, { objectName: "problem stat label", x: 0.82, y: 4.9, w: 4.2, h: 0.85, fontSize: 14 });
const examples = [
  ["q02", "задача + язык"],
  ["q05", "задача + формат разметки"],
  ["q07", "задача + структура данных"],
];
text(s, "Еще примеры запросов", { objectName: "examples title", x: 5.5, y: 4.0, w: 7.2, h: 0.3, fontSize: 14, bold: true, color: HEX.accent3 });
examples.forEach(([q, need], i) => {
  const y = 4.38 + i * 0.52;
  s.addShape(pres.shapes.OVAL, { objectName: `query dot ${i + 1}`, x: 5.5, y: y + 0.16, w: 0.18, h: 0.18, fill: { color: C.accent1 }, line: { color: C.accent1, width: 0 } });
  text(s, [
    { text: q + ": ", options: { bold: true } },
    { text: queryText[q] },
  ], { objectName: `query text ${i + 1}`, x: 5.85, y, w: 6.85, h: 0.5, fontSize: 14, valign: "middle" });
});
text(s, [
  { text: "Исследовательский вопрос: ", options: { bold: true } },
  { text: "сколько качества добавляют MiniLM и реранкер поверх BM25 и на каких запросах они ошибаются" },
], { objectName: "research question", x: 0.6, y: 6.0, w: 12.1, h: 0.55, fontSize: 15, valign: "middle" });
fallbackNotes(s, "Постановка задачи");
// endregion

// region 3 данные и разметка
pres.addSection({ title: "Данные" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Данные" });
head(s, `15 000 карточек, ${results.n_queries} запросов, ${agreement.pairs} размеченных пар`);
const consensusCounts = agreement.consensus_distribution;
stat(s, "stat corpus", 0.6, TOP, 2.85, "15 000", "карточек HF после фильтров", C.accent2);
stat(s, "stat queries", 3.7, TOP, 2.85, String(results.n_queries), "запросов 5 типов с нарративами в стиле TREC", C.accent2);
stat(s, "stat pairs", 6.8, TOP, 2.85, String(agreement.pairs), `пар "запрос - карточка" в пуле, 3 раунда pooling`, C.accent2);
stat(s, "stat labels", 9.9, TOP, 2.8, `${consensusCounts[2]} / ${consensusCounts[1]} / ${consensusCounts[0]}`, "итоговые метки 2 / 1 / 0", C.accent2, 22);
const queryTypes = {};
for (const line of fs.readFileSync(path.join(ROOT, "judgments/queries.jsonl"), "utf8").split("\n").filter(Boolean)) {
  const q = JSON.parse(line);
  queryTypes[q.type] = queryTypes[q.type] || { n: 0, example: q.text };
  queryTypes[q.type].n++;
}
const typeNames = { need: "Описание потребности", domain: "Домен", "task+language": "Задача + язык", constraint: "Ограничение по лицензии", "by-example": "По образцу датасета" };
text(s, [
  { text: "Корпус: ", options: { bold: true } },
  { text: "отобраны из 45 000 самых скачиваемых, описание от 40 слов, без шаблонных заглушек и дублей; метки: 2 подходит, 1 частично, 0 не подходит" },
], { objectName: "data details", x: 0.6, y: 3.15, w: 12.1, h: 0.4, fontSize: 15, valign: "middle" });
const typeRows = [[hdr("Тип запроса"), hdr("Кол-во"), hdr("Пример")]];
for (const [t, { n, example }] of Object.entries(queryTypes).sort((a, b) => b[1].n - a[1].n)) {
  typeRows.push([{ text: typeNames[t] || t }, { text: String(n), options: { align: "center" } }, { text: example, options: { fontFace: "Courier New", fontSize: 13 } }]);
}
s.addTable(typeRows, {
  objectName: "query types", x: 0.6, y: 3.75, w: 12.1, colW: [3.3, 1.4, 7.4],
  fontSize: 14, fontFace: "Arial", color: HEX.dk1, border: { type: "solid", color: "E5E7EB", pt: 0.75 },
  rowH: 0.42, valign: "middle", fill: { color: HEX.lt1 },
});
fallbackNotes(s, "Корпус и тестовый бенчмарк");
// endregion

// region 4 как размечали
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Данные" });
head(s, "Разметка: 4 LLM-судьи, шкала 0/1/2, вслепую");
const judgingSteps = [
  ["Правило", "30 запросов с нарративами TREC, шкала 0 / 1 / 2 в JUDGING_RULE.md, промпт в JUDGE_PROMPT.md"],
  ["Проверка", "каждый участник запускал своего судью и проверял файлы меток скриптом check_labels.py"],
  ["Слепой пул", "перемешанные пары оценивались в чистом контексте: судья не видел ни систему-источник, ни позицию в выдаче"],
  ["Итоговая метка", "округленное среднее по 4 судьям: 1,5 -> 2, 0,5 -> 1"],
];
judgingSteps.forEach(([title, body], i) => {
  const y = TOP + i * 1.25;
  card(s, `judging step ${i + 1}`, 0.6, y, 6.3, 1.12);
  s.addShape(pres.shapes.OVAL, { objectName: `judging step dot ${i + 1}`, x: 0.8, y: y + 0.18, w: 0.42, h: 0.42, fill: { color: C.accent1 }, line: { color: C.accent1, width: 0 } });
  text(s, String(i + 1), { objectName: `judging step num ${i + 1}`, x: 0.8, y: y + 0.18, w: 0.42, h: 0.42, fontSize: 15, bold: true, align: "center", valign: "middle" });
  text(s, [
    { text: title, options: { bold: true, breakLine: true, fontSize: 15 } },
    { text: body, options: { fontSize: 13 } },
  ], { objectName: `judging step text ${i + 1}`, x: 1.4, y: y + 0.06, w: 5.35, h: 1.0, valign: "middle", paraSpaceAfter: 2 });
});
const judgeRows = [[hdr("Судья"), hdr("Запускал")]];
for (const [j, cur] of [["Fable 5.2*", "Лосев"], ["Opus 5.5*", "Фадеев"], ["Sonnet 5.5*", "Глухов"], ["Haiku 5.5", "Данилов"]]) {
  judgeRows.push([{ text: j, options: { bold: true } }, { text: cur }]);
}
s.addTable(judgeRows, {
  objectName: "judge table", x: 7.1, y: TOP, w: 5.6, colW: [2.8, 2.8],
  fontSize: 14, fontFace: "Arial", color: HEX.dk1, border: { type: "solid", color: "E5E7EB", pt: 0.75 },
  rowH: 0.4, valign: "middle", fill: { color: HEX.lt1 },
});
text(s, "* по логам прокси часть вызовов Fable и Opus ушла в opus-5, Sonnet в основном в sonnet-5", { objectName: "judge table note", x: 7.1, y: 3.33, w: 5.6, h: 0.45, fontSize: 12, color: C.accent3 });
card(s, "prompt card", 7.1, 3.85, 5.6, 2.32, HEX.dk1);
text(s, [
  { text: "JUDGE_PROMPT.md, фрагмент", options: { bold: true, color: HEX.accent1, breakLine: true } },
  { text: "You are relevance judge {judge}...", options: { breakLine: true } },
  { text: "Read ONLY JUDGING_RULE.md and ...", options: { breakLine: true } },
  { text: "Do not open other judges' labels...", options: { breakLine: true } },
  { text: "Every document gets exactly one label...", options: {} },
], { objectName: "prompt text", x: 7.3, y: 3.95, w: 5.2, h: 2.12, fontSize: 14, fontFace: "Courier New", color: HEX.lt1, paraSpaceAfter: 6, valign: "middle" });
fallbackNotes(s, "Протокол разметки");
// endregion

// region 5 судьи
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Данные" });
const unanimousPct = (100 * agreement.unanimous_share).toFixed(0);
const unanimousN = Math.round(agreement.unanimous_share * agreement.pairs);
head(s, `Все 4 судьи совпали в ${unanimousPct}% пар, каппа ${f2(agreement.fleiss_kappa)}`);
s.addImage({ path: path.join(__dirname, "charts/judges.png"), objectName: "judge chart", x: 0.6, y: TOP, w: 4.9, h: 4.58 });
text(s, "Сколько меток 0, 1, 2 поставил каждый судья", { objectName: "judge caption", x: 0.6, y: 5.95, w: 5.2, h: 0.32, fontSize: 14, color: C.accent3 });
const kappas = agreement.pairwise.map((p) => p["weighted kappa"]);
const tausAll = judges.map((j) => stabilityAll[j].kendall_tau_vs_consensus);
const denseLastAll = judges.every((j) => stabilityMain[j].order.at(-1) === "dense");
bigCard(s, "judge stat fleiss", 6.0, TOP, 6.7, 1.5, f2(agreement.fleiss_kappa), `каппа Флейса по четырем судьям; совпали все четыре на ${unanimousN} парах из ${agreement.pairs}`, 32);
note(s, "judge stability", 6.0, 2.95, 6.7, 1.6, "Метки любого одного судьи", `MiniLM ${denseLastAll ? "последний у всех судей" : "почти везде последний"}, порядок BM25, RRF и Final меняется от судьи к судье`);
note(s, "judge caveat", 6.0, 4.7, 6.7, 1.55, "Ограничение", `все судьи из одного семейства; часть ответов Fable и Opus дала одна модель opus-5 (их каппа ${f2(Math.max(...kappas))}), Sonnet шел в основном через sonnet-5; согласие с людьми не измеряли`, { fill: "FFF4D6" });
fallbackNotes(s, `Каппа Флейса ${f2(agreement.fleiss_kappa)}; тау Кендалла от ${f3(Math.min(...tausAll))} до ${f3(Math.max(...tausAll))}`);
// endregion

// region 6 метрики
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Данные" });
const floor = results.pool_floor["random_pool_ndcg@10"];
head(s, `Даже случайный порядок дает nDCG@10 ${f3(floor)}, BM25 ${f3(rows.bm25["nDCG@10"])}`);
const metricRows = [[hdr("Метрика / тест"), hdr("Назначение"), hdr("Как считаем")]];
for (const [m, plain, how] of [
  ["nDCG@10", "качество ранжирования топ-10", "с градациями 0 / 1 / 2"],
  ["MAP", "качество по всей глубине выдачи", "до 100-й позиции, без неразмеченных"],
  ["R@50", "полнота отбора кандидатов", "доля релевантных на входе реранкера"],
  ["Значимость", "проверка отличий на 30 запросах", "перестановочный тест, поправка Холма"],
]) metricRows.push([{ text: m, options: { bold: true, fontFace: "Courier New" } }, { text: plain }, { text: how, options: { color: HEX.accent3 } }]);
s.addTable(metricRows, {
  objectName: "metric table", x: 0.6, y: TOP, w: 12.1, colW: [2.1, 4.2, 5.8],
  fontSize: 15, fontFace: "Arial", color: HEX.dk1, border: { type: "solid", color: "E5E7EB", pt: 0.75 },
  rowH: [0.45, 0.68, 0.68, 0.68, 0.68], valign: "middle", fill: { color: HEX.lt1 },
});
smallStat(s, "floor stat", 0.6, 4.65, 5.95, 1.6, f3(floor), `nDCG@10 при случайном порядке: в пуле ${(100 * results.pool_floor.share_relevant_in_pool).toFixed(0)}% релевантных (метки 1 и 2)`, C.accent3);
smallStat(s, "bm25 stat", 6.75, 4.65, 5.95, 1.6, f3(rows.bm25["nDCG@10"]), "nDCG@10 BM25 по метаданным и описаниям карточек: до потолка остается мало", C.accent2);
fallbackNotes(s, "Протокол оценки и baseline");
// endregion

// region 7 архитектура
pres.addSection({ title: "Система" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Система" });
head(s, "Как устроен поиск");
const box = (name, x, y, w, h, title, sub, fill, color) => {
  card(s, name, x, y, w, h, fill);
  text(s, title, { objectName: name + " title", x: x + 0.15, y: y + 0.12, w: w - 0.3, h: 0.45, fontSize: 17, bold: true, color: color || C.text1, align: "center" });
  text(s, sub, { objectName: name + " sub", x: x + 0.15, y: y + 0.6, w: w - 0.3, h: h - 0.7, fontSize: 13, color: color || C.text1, align: "center" });
};
// Отрицательная высота линии ломает файл для PowerPoint, поэтому стрелку вверх рисуем отражением
const arrow = (name, x, y, w, h) =>
  s.addShape(pres.shapes.LINE, {
    objectName: name, x, y: h < 0 ? y + h : y, w, h: Math.abs(h), flipV: h < 0,
    line: { color: C.accent3, width: 2, endArrowType: "triangle" },
  });
const dy = TOP - 1.55;
box("box query", 0.6, 2.75 + dy, 1.7, 1.3, "Запрос", "текст и фильтры", C.text2, C.background1);
box("box bm25", 3.0, 1.55 + dy, 2.6, 1.6, "BM25", "ищет по словам: стемминг, фильтры, топ-100", C.background2);
box("box dense", 3.0, 3.8 + dy, 2.6, 1.4, "MiniLM + IVF-PQ", "ищет по смыслу: свой сжатый индекс, фильтры, топ-100", C.background2);
box("box rrf", 6.3, 2.7 + dy, 2.1, 1.4, "RRF", "объединяет два списка", C.background2);
box("box ce", 9.1, 2.7 + dy, 2.1, 1.4, "Реранкер", "cross-encoder перечитывает первые 50 вместе с запросом", C.background2);
box("box out", 11.6, 2.75 + dy, 1.1, 1.3, "Топ-10", "выдача", C.accent1);
arrow("arrow q-bm25", 2.3, 3.2 + dy, 0.7, -0.9);
arrow("arrow q-dense", 2.3, 3.6 + dy, 0.7, 0.9);
arrow("arrow bm25-rrf", 5.6, 2.3 + dy, 0.7, 0.9);
arrow("arrow dense-rrf", 5.6, 4.5 + dy, 0.7, -0.9);
arrow("arrow rrf-ce", 8.4, 3.4 + dy, 0.7, 0);
arrow("arrow ce-out", 11.2, 3.4 + dy, 0.4, 0);
text(s, [
  { text: "Задержки, медиана на 30 запросах (M-серия, MPS): ", options: { bold: true } },
  { text: `BM25 ${rows.bm25.latency_ms.toFixed(0)} мс -> RRF ${rows.rrf.latency_ms.toFixed(0)} мс -> Final с реранкером (топ-50) ${rows.final.latency_ms.toFixed(0)} мс` },
], { objectName: "latency note", x: 0.6, y: 5.05, w: 12.1, h: 0.35, fontSize: 14 });
text(s, [
  { text: "Написано с нуля: ", options: { bold: true } },
  { text: "индекс, BM25, RRF, k-means, IVF-PQ, метрики, перестановочный тест, каппа Флейса", options: { breakLine: true } },
  { text: "Одна команда ", options: { bold: true } },
  { text: "python -m finder.reproduce", options: { fontFace: "Courier New" } },
  { text: " пересчитывает все на 15K за ~4 минуты" },
], { objectName: "by hand note", x: 0.6, y: 5.6, w: 12.1, h: 0.8, fontSize: 15, paraSpaceAfter: 4 });
fallbackNotes(s, "Архитектура системы");
// endregion

// region 8 главная таблица
pres.addSection({ title: "Результаты" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Результаты" });
const mapFinal = sig("MAP", "final vs bm25");
const ndcgFinal = sig("nDCG@10", "final vs bm25");
const mapRrf = sig("MAP", "rrf vs bm25");
head(s, `RRF поднимает MAP на ${f3(mapRrf["mean diff"])}, реранкер не улучшает топ-10 (${f3(rows.final["nDCG@10"])} против ${f3(rows.bm25["nDCG@10"])})`);
const mainSystems = [
  ["bm25", "Шаг 1: BM25", ""],
  ["rrf", "Шаг 2: RRF", "слова + смысл"],
  ["final", "Шаг 3: Final", "+ реранкер"],
  ["dense", "MiniLM", "без BM25"],
  ["bm25_ce", "BM25 + реранкер", "без MiniLM"],
];
const liftCols = [["nDCG@10", "nDCG@10"], ["MAP", "MAP"], ["R@50", "R@50"], ["latency_ms", "мс"]];
const liftSystems = mainSystems.filter(([sys]) => rows[sys]);
const liftRows = [[hdr("Стадия"), ...liftCols.map(([, name]) => ({ ...hdr(name), options: { ...hdr(name).options, align: "center" } }))]];
const bestOf = (m) => (m === "latency_ms" ? Math.min : Math.max)(...liftSystems.map(([sys]) => rows[sys][m]));
for (const [sys, name, method] of liftSystems) {
  liftRows.push([
    { text: [{ text: name + " ", options: { bold: true } }, { text: method, options: { color: HEX.accent3, fontSize: 12 } }] },
    ...liftCols.map(([m]) => {
      const v = rows[sys][m];
      const shown = (x) => (m === "latency_ms" ? x.toFixed(0) : f3(x));
      // Ничья после округления выделяется у всех: 0.8340 и 0.8338 на слайде одинаковы
      const best = shown(v) === shown(bestOf(m));
      return { text: shown(v), options: { align: "center", bold: best, color: best ? HEX.accent2 : HEX.dk1 } };
    }),
  ]);
}
s.addTable(liftRows, {
  objectName: "lift table", x: 0.6, y: TOP, w: 7.9, colW: [3.45, 1.15, 1.15, 1.15, 1.0],
  fontSize: 16, fontFace: "Arial", color: HEX.dk1, border: { type: "solid", color: "D9DEE7", pt: 0.75 },
  rowH: 0.72, valign: "middle", fill: { color: HEX.lt1 },
});
text(s, "Оранжевым: лучшее в столбце; мс: медиана задержки", { objectName: "lift note", x: 0.6, y: 5.72, w: 7.9, h: 0.3, fontSize: 13, color: C.accent3 });
bigCard(s, "main callout map", 8.9, TOP, 3.8, 2.3, `MAP ${signed(mapFinal["mean diff"])}`, `Final против BM25: ${signed(mapFinal["mean diff"])}, лучше на ${mapFinal.wins} запросах из 30, p = ${pv(mapFinal["Holm p"])} с поправкой Холма; из них RRF дает ${signed(mapRrf["mean diff"])}`);
smallStat(s, "main callout ndcg", 8.9, 3.75, 3.8, 1.87, `${f3(rows.final["nDCG@10"])} против ${f3(rows.bm25["nDCG@10"])}`, `nDCG@10 Final и BM25, 95% интервал разницы от ${signed(ndcgFinal["CI low"])} до ${signed(ndcgFinal["CI high"])}; ${results.latency.final.rerank_ms.toFixed(0)} мс реранкера топ-10 не меняют`, C.accent3, 22);
source(s, "прогон v1, 30 запросов");
fallbackNotes(s, "Основные результаты");
// endregion

// region 9 реранкер
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Результаты" });
const depths = [["final@10", 10], ["final@20", 20], ["final", 50], ["final@100", 100]];
const depthRow = (sys) => (rows[sys] ? rows[sys] : abl[sys]);
const f20 = depthRow("final@20");
head(s, `Реранк топ-20: ${f20.latency_ms.toFixed(0)} мс вместо ${rows.final.latency_ms.toFixed(0)}, nDCG@10 ${f3(f20["nDCG@10"])} против ${f3(rows.final["nDCG@10"])}`);
s.addImage({ path: path.join(__dirname, "charts/depth.png"), objectName: "depth chart", x: 0.75, y: TOP, w: 6.58, h: 4.7 });
bigCard(s, "top20 card", 8.4, TOP, 4.3, 1.75, `N = 20: ${f20.latency_ms.toFixed(0)} мс`, `реранкер ${results.latency["final@20"].rerank_ms.toFixed(0)} мс вместо ${results.latency.final.rerank_ms.toFixed(0)}; nDCG@10 ${f3(f20["nDCG@10"])} против ${f3(rows.final["nDCG@10"])}, MAP ${f3(f20.MAP)} против ${f3(rows.final.MAP)}`, 26);
note(s, "depth why", 8.4, 3.2, 4.3, 2.4, "Почему в Final N = 50", "глубину выбирали на тех же 30 запросах без теста значимости, поэтому Final оставили на 50");
source(s, "прогон v1, 30 запросов: качество среднее, задержка медиана");
fallbackNotes(s, "Абляция глубины реранкинга");
// endregion

// region 10 абляции
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Результаты" });
const convexSig = expl("nDCG@10", "convex vs rrf");
// Каждая строка: что дает изменение, дельта = с изменением минус без него; глубина реранка на слайде 9
const ablRows = [
  ["MiniLM вместо bge-small", abl.dense_bge, rows.dense, "лучше семантика карточек HF при той же размерности (384)"],
  ["Стоп-слова и стемминг в BM25", abl.bm25_nostem, rows.bm25, "detection и detecting совпадают"],
  ["IVF-PQ вместо точного поиска в Final", abl.final_exact, rows.final, "пропущенных кандидатов добирают BM25 и реранкер"],
];
head(s, `Больше всего дают MiniLM (${signed(rows.dense["nDCG@10"] - abl.dense_bge["nDCG@10"])}) и стемминг (${signed(rows.bm25["nDCG@10"] - abl.bm25_nostem["nDCG@10"])}), IVF-PQ без потерь в полном поиске`);
const deltaCell = (d) => ({ text: signed(d), options: { color: d > 0.0005 ? HEX.accent5 : d < -0.0005 ? HEX.accent4 : HEX.dk1, bold: true, align: "center" } });
const centerHdr = (t) => ({ ...hdr(t), options: { ...hdr(t).options, align: "center" } });
const tableRows = [[hdr("Изменение в системе"), centerHdr("Δ nDCG@10"), centerHdr("Δ MAP"), hdr("Эффект")]];
for (const [label, before, after, effect] of ablRows) {
  tableRows.push([
    { text: label, options: { bold: true } },
    deltaCell(after["nDCG@10"] - before["nDCG@10"]),
    deltaCell(after.MAP - before.MAP),
    { text: effect, options: { color: HEX.accent3 } },
  ]);
}
s.addTable(tableRows, {
  objectName: "ablation table", x: 0.6, y: TOP, w: 12.1, colW: [3.9, 1.5, 1.4, 5.3],
  fontSize: 15, fontFace: "Arial", color: HEX.dk1, border: { type: "solid", color: "D9DEE7", pt: 0.75 },
  rowH: [0.5, 0.95, 0.95, 0.95], valign: "middle", fill: { color: HEX.lt1 },
});
card(s, "fusion card", 0.6, 4.95, 12.1, 1.4);
text(s, [
  { text: "Почему RRF, а не взвешенная сумма", options: { bold: true, color: C.accent2, breakLine: true } },
  { text: `взвешенная сумма дает ${signed(convexSig["mean diff"])} nDCG@10, но разница незначима (p = ${f2(convexSig["Holm p"])} с поправкой Холма), и веса надо подбирать; у RRF один параметр k = ${RRF_K}, взят стандартным до разметки` },
], { objectName: "fusion text", x: 0.82, y: 5.03, w: 11.66, h: 1.24, fontSize: 15, paraSpaceAfter: 4, valign: "middle" });
fallbackNotes(s, "Абляции компонентов");
// endregion

// region 11 IVF-PQ на 15K
pres.addSection({ title: "Масштаб" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Масштаб" });
const mem = ann.memory_bytes;
// Единицы везде десятичные: 1 МБ = 10^6 байт
const MB = 1e6;
const mb = (b) => f2(b / MB);
const thousands = (n) => String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, " ");
const flat15 = realSet.flat;
const scannedShare = Math.round((100 * ivfpq16.scanned) / ann.params.n_docs);
head(s, `IVF-PQ на 15K: ${f1(100 * ivfpq16["recall@10"])}% точного топ-10 по ${scannedShare}% векторов`);
s.addImage({ path: path.join(__dirname, "charts/ann.png"), objectName: "ann chart", x: 0.6, y: TOP, w: 6.6, h: 4.46 });
bigCard(s, "ann stat recall", 7.6, TOP, 5.1, 1.5, f3(ivfpq16["recall@10"]), `recall@10 к точному перебору; просмотрено ${thousands(ivfpq16.scanned)} из ${thousands(ann.params.n_docs)} векторов, ${ann.params.nprobe} из ${ann.params.nlist} кластеров`, 28);
smallStat(s, "ann stat ms", 7.6, 2.95, 5.1, 1.5, `${f2(ivfpq16.ms)} мс против ${f2(flat15.ms)} мс`, "на 15K точный перебор и так быстрый, выигрыш по времени появится на 100K и 500K", C.accent3);
smallStat(s, "ann stat mem", 7.6, 4.6, 5.1, 1.7, `${mb(mem.index_without_vectors)} МБ вместо ${(mem.float32_vectors / MB).toFixed(0)} МБ`, `индекс ${times(mem.float32_vectors / mem.index_without_vectors, 0)} меньше; полные векторы пока в RAM для перепроверки 200 кандидатов`, C.accent2);
fallbackNotes(s, "Точность и память IVF-PQ на 15K");
// endregion

// region 12 масштаб 15K -> 100K -> 500K
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Масштаб" });
const speed500 = scale500.flat_ms / scale500.ivf_pq["16"].ms;
head(s, `На 500K IVF-PQ ${times(speed500)} быстрее перебора, тормозит BM25 на Python`);
s.addImage({ path: path.join(__dirname, "charts/scale.png"), objectName: "scale chart", x: 0.6, y: TOP, w: 6.85, h: 4.5 });
text(s, "К корпусу 15K добавили еще 485 000 карточек HF без фильтра качества", { objectName: "scale caption", x: 0.6, y: 5.9, w: 6.85, h: 0.32, fontSize: 14, color: C.accent3 });
bigCard(s, "scale card speed", 7.8, TOP, 4.9, 1.55, times(speed500), `ANN на 500K: ${f2(scale500.ivf_pq["16"].ms)} мс против ${f2(scale500.flat_ms)} мс; на 100K ${times(scale100.flat_ms / scale100.ivf_pq["16"].ms)} (${f2(scale100.ivf_pq["16"].ms)} против ${f2(scale100.flat_ms)} мс)`);
smallStat(s, "scale card sl", 7.8, 3.0, 4.9, 1.6, `${f3(scale500.ivf_pq["16"]["recall@10"])} -> ${f3(sl1000_16["recall@10"])}`, `recall@10 на 500K после перепроверки сырыми векторами: 200 кандидатов (${f2(scale500.ivf_pq["16"].ms)} мс) или 1000 (${f2(sl1000_16.ms)} мс, все еще ${times(scale500.flat_ms / sl1000_16.ms)} быстрее)`, C.accent2, 24);
smallStat(s, "scale card bm25", 7.8, 4.75, 4.9, 1.6, `${scale500.bm25_ms.toFixed(0)} мс`, `BM25 на Python: ${times(scale500.bm25_ms / scale15.bm25_ms, 0)} медленнее, чем на 15K, это весь бюджет 200 мс`, C.accent4, 24);
source(s, "отдельный замер");
fallbackNotes(s, "Стресс-тест масштабирования");
// endregion

// region 13 требования к масштабированию
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Масштаб" });
head(s, "Что упрется на 5M (расчет по замерам 500K)");
const vec5m = scale500.float32_bytes * 10;
const idx5m = scale500.index_total_bytes * 10;
const lat = results.latency;
const reqs = [
  ["1. Хранение векторов", `~${f1(vec5m / 1e9)} ГБ в RAM`, `Вынести полные векторы на диск (mmap/SSD) и подгружать только 200-1000 кандидатов; в RAM оставить IVF-PQ (~${(idx5m / MB).toFixed(0)} МБ)`, C.accent2],
  ["2. Python BM25", `~${((scale500.bm25_ms * 10) / 1000).toFixed(0)} с на запрос (с ${scale500.bm25_ms.toFixed(0)} мс и ${(scale500.bm25_memory_bytes / MB).toFixed(0)} МБ на 500K)`, "Взять готовый движок: Lucene или Tantivy", C.accent4],
  ["3. Реранкер", `${lat.final.rerank_ms.toFixed(0)} мс на топ-50, не зависит от размера корпуса`, `Реранк топ-20 (${lat["final@20"].rerank_ms.toFixed(0)} мс), дистиллированный реранкер или GPU`, C.accent3],
];
reqs.forEach(([title, sub, body, barColor], idx) => {
  const y = TOP + idx * 1.7;
  card(s, `req card ${idx}`, 0.6, y, 12.1, 1.55);
  s.addShape(pres.shapes.RECTANGLE, { objectName: `req bar ${idx}`, x: 0.6, y, w: 0.14, h: 1.55, fill: { color: barColor }, line: { color: barColor, width: 0 } });
  text(s, title, { objectName: `req title ${idx}`, x: 0.95, y: y + 0.18, w: 5.3, h: 0.5, fontSize: 20, bold: true, color: HEX.dk1 });
  text(s, sub, { objectName: `req sub ${idx}`, x: 0.95, y: y + 0.72, w: 5.3, h: 0.7, fontSize: 15, bold: true, color: barColor });
  text(s, body, { objectName: `req body ${idx}`, x: 6.4, y: y + 0.1, w: 6.1, h: 1.35, fontSize: 16, color: HEX.dk1, valign: "middle" });
});
fallbackNotes(s, "Архитектурный план на 5M карточек");
// endregion

// region 14 ошибки и v2
pres.addSection({ title: "Ошибки" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Ошибки" });
const errorQuery = {
  q02: "Russian NER",
  q25: "Chinese chat dialogues",
  q30: "Hallucination detection (LM)",
  q10: "Python code gen + unit tests",
  q01: "Large filtered web crawl",
};
const errorWhy = {
  q02: "баг индекса: терялись языки после 8-го, исправлено в v2",
  q25: "реранкер не учитывает язык: BAAI/COIG с 4-го места на 16-е",
  q30: "реранкер поднимает видео- и VLM-бенчмарки вместо текстовых",
  q10: "провал еще на RRF; реранкер поднимает SWE-bench выше mbpp",
  q01: "узкий WebTerminal с 37-го места на 1-е по совпадению слов",
};
const errorsSorted = [...results.error_analysis].sort((a, b) => a.final_ndcg - b.final_ndcg);
head(s, `${errorsSorted.length} худших запросов: где итог хуже BM25 или RRF`);
const cell = (v, opts = {}) => ({ text: f2(v), options: { align: "center", ...opts } });
const errRows = [[hdr("Запрос"), hdr("BM25"), hdr("RRF"), hdr("Final v1"), hdr("Final v2"), hdr("Почему")]];
for (const e of errorsSorted) {
  errRows.push([
    { text: [{ text: e.query_id + ": ", options: { bold: true } }, { text: errorQuery[e.query_id] || e.query }] },
    cell(e.bm25_ndcg), cell(e.rrf_ndcg),
    cell(e.final_ndcg),
    cell(e.v2_final_ndcg, e.v2_final_ndcg > e.final_ndcg + 0.005 ? { bold: true, color: HEX.accent5 } : e.v2_final_ndcg < e.final_ndcg - 0.005 ? { bold: true, color: HEX.accent4 } : {}),
    { text: errorWhy[e.query_id] || "" },
  ]);
}
s.addTable(errRows, {
  objectName: "error table", x: 0.6, y: TOP, w: 12.1, colW: [3.25, 0.85, 0.85, 1.05, 1.05, 5.05],
  fontSize: 14, fontFace: "Arial", color: HEX.dk1, border: { type: "solid", color: "D9DEE7", pt: 0.75 },
  rowH: 0.56, valign: "middle", fill: { color: HEX.lt1 },
});
const q02 = errorsSorted.find((e) => e.query_id === "q02");
text(s, "nDCG@10; зеленым: v2 лучше v1, красным: хуже", { objectName: "error legend", x: 0.6, y: 4.75, w: 12.1, h: 0.3, fontSize: 13, color: C.accent3 });
note(s, "error lesson", 0.6, 5.2, 12.1, 0.9, "Итог", `исправление языков подняло q02 с ${f3(q02.final_ndcg)} до ${f3(q02.v2_final_ndcg)}, остальные ошибки дает реранкер`, { fontSize: 16 });
fallbackNotes(s, "Анализ ошибок");
// endregion

// region 15 демо
pres.addSection({ title: "Демо" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Демо" });
const demoIds = ["q03", "q07", "q13"];
const v2 = results.per_query_v2;
const demoStages = ["bm25", "rrf", "final"];
const demoBest = (q) => Math.max(...demoStages.map((sys) => v2[sys][q]["nDCG@10"]));
head(s, "Демо: выдача, метки судей и шаги поиска");
// Скриншот демо на q13: файл 1500 x 1100 px, координаты ниже в его пикселях
const SHOT = { file: path.join(ROOT, "results/demo/search_q13.png"), w: 1500, h: 1100 };
const shotX = 0.6;
const shotW = 7.9;
const shotLeft = 162;
const shotScale = shotW / 1176;
const shotPiece = (name, top, height, y) => {
  s.addImage({
    path: SHOT.file, objectName: name, x: shotX, y, w: SHOT.w * shotScale, h: SHOT.h * shotScale,
    sizing: { type: "crop", x: shotLeft * shotScale, y: top * shotScale, w: shotW, h: height * shotScale },
  });
  s.addShape(pres.shapes.RECTANGLE, { objectName: name + " frame", x: shotX, y, w: shotW, h: height * shotScale, fill: { type: "none" }, line: { color: "D9DEE7", width: 0.75 } });
  return y + height * shotScale;
};
// Две вырезки: строка запроса и блок ответа (заголовок, время и nDCG@10, легенда, первые две карточки)
const queryTop = 165;
const queryBottom = shotPiece("demo query", queryTop, 83, TOP);
const answerTop = 655;
const answerY = queryBottom + 0.08;
shotPiece("demo answer", answerTop, 390, answerY);
// Номера поверх скриншота: координаты в пикселях файла, только на пустых местах
const shotPoint = (px, py, top, y0) => [shotX + (px - shotLeft) * shotScale, y0 + (py - top) * shotScale];
const marker = (n, [cx, cy]) => {
  s.addShape(pres.shapes.OVAL, { objectName: `demo marker ${n}`, x: cx - 0.17, y: cy - 0.17, w: 0.34, h: 0.34, fill: { color: HEX.accent2 }, line: { color: HEX.lt1, width: 1.5 } });
  text(s, String(n), { objectName: `demo marker num ${n}`, x: cx - 0.17, y: cy - 0.17, w: 0.34, h: 0.34, fontSize: 13, bold: true, align: "center", valign: "middle", color: HEX.lt1 });
};
marker(1, shotPoint(1050, 206, queryTop, TOP));
marker(2, shotPoint(600, 932, answerTop, answerY));
marker(3, shotPoint(1122, 714, answerTop, answerY));
const keys = [
  ["Поле запроса и фильтры", "задача на английском, фильтры по языку, задаче, лицензии и модальности"],
  ["Метка судей", "2 подходит, 1 частично, 0 нет, для 30 тестовых запросов"],
  ["Время и качество", `медиана ${results.latency_v2.final.total_ms.toFixed(0)} мс в v2, nDCG@10 на q13 ${f2(v2.final.q13["nDCG@10"])}`],
];
keys.forEach(([lead, k], i) => {
  const y = 4.72 + i * 0.58;
  s.addShape(pres.shapes.OVAL, { objectName: `demo key dot ${i + 1}`, x: 0.6, y: y + 0.1, w: 0.3, h: 0.3, fill: { color: HEX.accent2 }, line: { color: HEX.accent2, width: 0 } });
  text(s, String(i + 1), { objectName: `demo key num ${i + 1}`, x: 0.6, y: y + 0.1, w: 0.3, h: 0.3, fontSize: 12, bold: true, align: "center", valign: "middle", color: HEX.lt1 });
  text(s, [{ text: lead + ": ", options: { bold: true } }, { text: k }], { objectName: `demo key ${i + 1}`, x: 1.02, y, w: 7.5, h: 0.5, fontSize: 14, valign: "middle" });
});
const stageNames = { bm25: "1. BM25", rrf: "2. RRF", final: "3. Final" };
text(s, "nDCG@10 по шагам, демо v2", { objectName: "demo table title", x: 8.8, y: TOP, w: 3.9, h: 0.32, fontSize: 14, bold: true });
const demoRows = [[hdr("Шаг"), ...demoIds.map((q) => ({ ...hdr(q), options: { ...hdr("").options, align: "center" } }))]];
for (const sys of demoStages) {
  demoRows.push([
    { text: stageNames[sys], options: { bold: true } },
    ...demoIds.map((q) => {
      const v = v2[sys][q]["nDCG@10"];
      const best = v === demoBest(q);
      return { text: f2(v), options: { align: "center", bold: best, color: best ? HEX.accent2 : HEX.dk1 } };
    }),
  ]);
}
s.addTable(demoRows, {
  objectName: "demo table", x: 8.8, y: 1.68, w: 3.9, colW: [1.65, 0.75, 0.75, 0.75],
  fontSize: 14, fontFace: "Arial", color: HEX.dk1, border: { type: "solid", color: "E5E7EB", pt: 0.75 },
  rowH: 0.42, valign: "middle", fill: { color: HEX.lt1 },
});
text(s, "q03 math, q07 text-to-SQL, q13 receipts OCR", { objectName: "demo table note", x: 8.8, y: 3.45, w: 3.9, h: 0.3, fontSize: 12, color: C.accent3 });
note(s, "demo meaning", 8.8, 3.95, 3.9, 2.3, "По запросам", `лучшим бывает любой из трех шагов; по 30 запросам RRF выигрывает по MAP (p = ${pv(mapRrf["Holm p"])}), реранкер сверх RRF значимо не добавляет`);
fallbackNotes(s, "Интерактивное демо");
// endregion

// region 16 итоги
s = pres.addSlide({ masterName: "SUMMARY_DARK", sectionTitle: "Демо" });
s.addText([{ text: "RRF улучшает выдачу в глубину, по топ-10 все шаги равны", options: { fontSize: 32 } }], { placeholder: "title" });
const conclusions = [
  ["Система: ", `поиск по 15 000 карточкам Hugging Face за ${rows.final.latency_ms.toFixed(0)} мс, в v2 после исправления языков ${results.latency_v2.final.total_ms.toFixed(0)} мс; весь поиск и оценка написаны с нуля и пересчитываются одной командой`],
  ["Что сработало: ", `RRF: MAP ${f3(rows.bm25.MAP)} -> ${f3(rows.rrf.MAP)}, p = ${pv(mapRrf["Holm p"])}; Final ${f3(rows.final.MAP)}, p = ${pv(mapFinal["Holm p"])}; R@50 ${f3(rows.bm25["R@50"])} -> ${f3(rows.rrf["R@50"])}`],
  ["Что не сработало: ", `реранкер не улучшил топ-10: nDCG@10 ${f3(rows.final["nDCG@10"])} у Final и ${f3(rows.bm25["nDCG@10"])} у BM25; он ошибается на ограничениях по языку и модальности`],
];
conclusions.forEach(([lead, line], i) => {
  const y = 2.35 + i * 1.08;
  s.addShape(pres.shapes.OVAL, { objectName: `conclusion dot ${i + 1}`, x: 0.8, y: y + 0.2, w: 0.5, h: 0.5, fill: { color: C.accent1 }, line: { color: C.accent1, width: 0 } });
  text(s, String(i + 1), { objectName: `conclusion num ${i + 1}`, x: 0.8, y: y + 0.2, w: 0.5, h: 0.5, fontSize: 18, bold: true, align: "center", valign: "middle", color: C.text1 });
  text(s, [{ text: lead, options: { bold: true, color: C.accent1 } }, { text: line }], { objectName: `conclusion ${i + 1}`, x: 1.55, y, w: 11.2, h: 0.95, fontSize: 18, valign: "middle", color: C.background1 });
});
text(s, [
  { text: "Скорость: ", options: { bold: true } },
  { text: `реранк топ-20 дает ${abl["final@20"].latency_ms.toFixed(0)} мс (nDCG@10 ${f3(abl["final@20"]["nDCG@10"])} против ${f3(rows.final["nDCG@10"])}, MAP ${f3(abl["final@20"].MAP)} против ${f3(rows.final.MAP)}, значимость не проверяли); на 500K IVF-PQ ${times(speed500)} быстрее перебора, тормозит BM25 на Python` },
], { objectName: "summary extra", x: 0.8, y: 5.75, w: 11.9, h: 1.0, fontSize: 16, color: "D1D5DB", valign: "top" });
fallbackNotes(s, "Итоги");
// endregion

if (pres.slides.length !== TOTAL) throw new Error(`слайдов ${pres.slides.length}, ожидалось ${TOTAL}`);
pres.slides.forEach((slide, i) => slide.addNotes(speech[i + 1] || slide.fallbackNotes || ""));

(async () => {
  await pres.writeFile({ fileName: OUT });
  if (SKILL) {
    const { applyTheme } = require(path.join(SKILL, "scripts/apply_theme.js"));
    await applyTheme(OUT, THEME);
  }
  console.log("written", OUT);
})();
