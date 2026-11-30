const byId = (id) => document.getElementById(id);
const relativePercent = (value) =>
  value == null ? "Не определено" : number(value) + "%";
// Display rounding for the four count-based memo reviews; source data stays exact.
const countReviewIds = new Set([
  "wm-en-add-a-link", "workbc-direct-enrollment-email",
  "mit-solve-email-timeframe", "collage-upfront-registration",
]);
const reviewDelta = (value) => value.toLocaleString("ru-RU", {
  maximumFractionDigits: Math.abs(value) < 0.1 ? 3 : 2,
  signDisplay: "exceptZero",
});
const reviewRelative = (value) => value.toLocaleString("ru-RU", {
  maximumFractionDigits: 2, signDisplay: "exceptZero",
}) + "%";
const esc = (v) =>
  String(v).replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const number = (n) =>
  n.toLocaleString("ru-RU", { maximumSignificantDigits: 5 });
function table(headers, rows) {
  return (
    '<div class="atlas-table"><table><thead><tr>' +
    headers.map((h) => "<th>" + esc(h) + "</th>").join("") +
    "</tr></thead><tbody>" +
    rows
      .map(
        (r) =>
          "<tr>" + r.map((v) => "<td>" + esc(v) + "</td>").join("") + "</tr>",
      )
      .join("") +
    "</tbody></table></div>"
  );
}
const analysisSeries = {
  paired_goal: { label: "Парный прогон с целью", link: "Открыть парный прогон" },
  paired: { label: "Два независимых ответа", link: "Сравнить ответы и критерий проверки" },
  author: { label: "Проверка вывода авторов", link: "Сопоставить вывод команды с таблицами" },
  memo: { label: "Проверка записки", link: "Как агент проверил записку" },
  goal: { label: "Уточнение цели", link: "До и после уточнения цели" },
};
function renderReply(text) {
  const format = (value) => esc(value)
    .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
    .replace(/`([^`]+)`/g, "<code>$1</code>");
  return text.trim().split(/\n\n+/).map((block) => {
    if (block.startsWith("|")) {
      const rows = block.split("\n").map((line) => line.trim().replace(/^\||\|$/g, "").split("|").map((cell) => cell.trim()));
      return table(rows[0], rows.slice(2));
    }
    const lines = block.split("\n");
    if (lines.every((line) => /^(?:\d+\.|-)\s/.test(line))) {
      const tag = /^\d+\./.test(block) ? "ol" : "ul";
      return "<" + tag + ">" + lines.map((line) =>
        "<li>" + format(line.replace(/^(?:\d+\.|-)\s/, "")) + "</li>"
      ).join("") + "</" + tag + ">";
    }
    return "<p>" + format(block) + "</p>";
  }).join("");
}
function renderAnalysis(report, caseId) {
  const series = analysisSeries[report.kind];
  const attribution = report.kind === "author"
    ? `<a href="${esc(report.claim_source)}">Вывод авторов эксперимента</a>`
    : "Сценарий AI-мастерской";
  const claimTag = report.kind === "author" ? "p" : "blockquote";
  const claim = report.claim ? `<${claimTag}>${esc(report.claim)}</${claimTag}>` : "";
  const ownerLabel = { memo: "Чья записка", author: "Чей вывод" }[report.kind] ?? "Чей вопрос";
  return `<section class="analysis-report" aria-label="${esc(series.label)}">
    <h3>${esc(series.label)}</h3><dl>
    <dt>Что проверял агент</dt><dd>${esc(report.question)}</dd>
    <dt>${ownerLabel}</dt><dd>${attribution}${claim}</dd>
    <dt>Что показала проверка</dt><dd>${esc(report.finding)}</dd></dl>
    ${report.highlight ? `<p class="analysis-highlight"><strong>${esc(report.highlight)}</strong></p>` : ""}
    ${(report.details ?? []).map((detail, index) => `<details class="analysis-reply"${report.kind === "paired_goal" && index === 0 ? ` id="${esc(caseId)}-paired-goal-answers"` : ""}><summary>${esc(detail.label)}</summary>${renderReply(detail.text)}<a href="${esc(detail.href)}">Исходная реплика · TXT</a></details>`).join("")}
    <a href="${esc(report.href)}">${esc(report.link_label ?? series.link)}</a></section>`;
}
function caseSummary(company, title, note, reports, caseId, practiceUrl) {
  const pairedGoal = reports.find((report) => report.kind === "paired_goal");
  const status = reports.length
    ? reports.map((r) => analysisSeries[r.kind].label).join(" · ")
    : "Пока без публичного разбора";
  return (
    '<summary><span class="org">' +
    esc(company) +
    '</span><span class="case-name">' +
    esc(title) +
    '</span>' +
    (caseId === "LA-me-paid-content-site-shorter-registration" && practiceUrl
      ? `<a class="practice-entry" href="${esc(practiceUrl)}">Прими решение сам</a>` : "") +
    (pairedGoal
      ? `<a class="answer-jump" href="#${esc(caseId)}-paired-goal-answers">${esc(pairedGoal.jump_label ?? "Почему агент сменил A на B")}</a>`
      : "") +
    '<span class="summary-note">' +
    esc(note) +
    '</span><span class="analysis-status">' + esc(status) + "</span></summary>"
  );
}
function shortResult(c) {
  const r = c.results[0];
  if (!r) return "Для сравнения не хватает второй группы";
  if (c.selection_reason) return c.selection_reason;
  if (c.results.length === 1 && r.reported && r.reported.length < 110)
    return r.reported;
  if (c.results.length === 1 && r.absolute != null && r.unit === "п.п.") {
    const pp = countReviewIds.has(c.id) ? reviewDelta(r.absolute) : r.absolute.toLocaleString("ru-RU", {
      maximumFractionDigits: Math.abs(r.absolute) < 0.01 ? 4 : 2,
      signDisplay: "exceptZero",
    });
    return r.metric + " · " + pp + " п. п.";
  }
  return (
    c.outcome ||
    (c.company === "ASOS"
      ? "Четыре обезличенные метрики"
      : c.metrics
          .map((m) => m.name)
          .slice(0, 2)
          .join(" · ")) ||
    c.evidence
  );
}
function renderMoneyComparison(c) {
  const rows = c.results.filter((r) => r.base_amount != null);
  if (!rows.length) return "";
  const money = (value) => value.toLocaleString("ru-RU", {
    minimumFractionDigits: 2, maximumFractionDigits: 2,
  });
  const exact = (value) => value.toLocaleString("ru-RU", { maximumFractionDigits: 2 });
  return '<section class="money-comparison" aria-label="Денежная метрика">' +
    '<h3>Деньги на 1 000 показов баннера</h3>' +
    '<p>Наш пересчёт по таблице источника. A — форма 2010 года, B — новая белая форма. Все суммы в долларах США.</p>' +
    rows.map((r) => '<h4>' + esc(r.metric) + '</h4>' +
      table(["A", "B", "B − A"], [[money(r.baseline), money(r.treatment),
        (r.absolute > 0 ? "+" : "") + money(r.absolute)]]) +
      '<p>Относительно A: <strong>' + esc(r.relative_pct.toLocaleString("ru-RU", {
        maximumFractionDigits: 1, signDisplay: "exceptZero",
      })) + '%</strong>. ' + (r.cap_usd == null
        ? "По полному сбору наблюдаемое значение выше у A."
        : "После ограничения каждой суммы наблюдаемое значение выше у B.") + '</p>'
    ).join("") +
    '<p><strong>Смена знака не доказывает, что B лучше.</strong> ' + esc(c.money_note) + '</p>' +
    '<details class="facts"><summary>Исходные суммы и расчёт</summary>' +
    rows.map((r) => '<p><strong>' + esc(r.source_column) + '</strong>: A — ' +
      exact(r.base_amount) + ' / ' + exact(r.base_n) + ' × 1 000 = ' + money(r.baseline) +
      '; B — ' + exact(r.variant_amount) + ' / ' + exact(r.variant_n) + ' × 1 000 = ' +
      money(r.treatment) + ' USD на 1 000 показов.</p>').join("") +
    '<p>amount50: каждое пожертвование свыше $50 учитывается как $50. Пожертвования не исключаются. Разницы рассчитаны до округления; доверительные интервалы не рассчитаны.</p></details></section>';
}
function renderCard(c) {
  const fields = [
    ["Задача пользователя", c.task],
    ["Что изменили", c.change],
    ["Тема", c.intervention_family],
    ["Компания · отрасль", c.company + " · " + c.industry],
    ["Единица / аудитория", c.unit],
    ["Плановый сплит", c.planned_split],
    ["Окно", c.window],
    [
      "Метрики в карточке",
      c.metrics.length
        ? c.metrics.length +
          " · " +
          c.metrics.map((m) => m.name + " (" + m.type + ")").join(", ")
        : null,
    ],
    ["Статкритерий команды", c.reported_test],
  ];
  if (c.verification_level) fields.unshift(["Уровень проверки источника", c.verification_level]);
  if (c.source_summary) fields.push(["Что опубликовано", c.source_summary]);
  if (c.design_evidence) fields.push(["Назначение в группы", c.design_evidence === "randomized"
    ? "Случайное назначение описано в источнике."
    : "Контролируемый онлайн-опыт. Механизм назначения не раскрыт."]);
  if (c.outcome) fields.unshift(["Результат теста", c.outcome]);
  if (c.selection_reason) fields.unshift(["Почему выбран", c.selection_reason]);
  if (c.variant_count != null)
    fields.push(["Опубликовано вариантов с базой", c.variant_count]);
  if (c.archive_split)
    fields.push(
      ["Часть архива", c.archive_split],
      [
        "Период возможного сбоя",
        c.randomization_risk_period
          ? "Да, по дате создания пакета"
          : "Даты создания вне указанного периода",
      ],
    );
  const groups = c.groups.length
    ? "headline" in c.groups[0]
      ? table(
          ["Пакет", "Заголовок", "ID изображения", "Клики / показы"],
          c.groups.map((g) => [
            g.label,
            g.headline || "—",
            g.image || "—",
            g.clicks + " / " + g.impressions,
          ]),
        )
      : table(
          ["Группа", "Размер группы"],
          c.groups.map((g) => [g.label, g.n == null ? "Не указано" : number(g.n)]),
        )
    : "";
  let results;
  if (c.source_summary) {
    results = table(["Метрика и сравнение", "Опубликовано", "Пересчёт по уровням"], c.results.map((result) => {
      const levels = [result.baseline, result.treatment].map((value) => value == null
        ? "Не опубликовано"
        : number(result.unit === "п.п." ? value * 100 : value) + (result.unit === "п.п." ? "%" : " " + (result.unit ?? "")));
      const published = [result.reported, "Уровни: " + levels.join(" → ")];
      if (result.reported_ci) published.push("ДИ авторов: " + result.reported_ci.bounds.map(number).join("…") + " " + result.reported_ci.unit);
      const calculated = result.absolute == null
        ? "Недостаточно исходных уровней для пересчёта."
        : number(result.absolute) + " " + result.unit + " (" + relativePercent(result.relative_pct) + " относительно базы). Входные уровни округлены.";
      return [result.metric + " · " + result.comparison + ". Знаменатель: " + result.denominator, published.filter(Boolean).join(". "), calculated];
    })) + "<p>Точных пар «события / участники» для обеих групп нет. Собственные доверительные интервалы здесь не рассчитаны.</p>";
  } else if (!c.results.length) {
    results = "<p>Для сравнения нужен второй опубликованный вариант.</p>";
  } else if (c.results[0].base_events != null) {
    const percent = (v) =>
      (100 * v).toLocaleString("ru-RU", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      }) + "%";
    const arm = (events, n, rate) =>
      events.toLocaleString("ru-RU") +
      " / " +
      n.toLocaleString("ru-RU") +
      " (" +
      percent(rate) +
      ")";
    results =
      table(
        [
          "Метрика",
          c.base_label || "Контроль",
          c.variant_label || "Вариант",
          "Разница, п.п.",
          "Относительно контроля",
        ],
        c.results.filter((r) => r.base_events != null).map((r) => [
          c.variant_count > 2 ? r.metric + " · " + r.comparison : r.metric,
          arm(r.base_events, r.base_n, r.baseline),
          arm(r.variant_events, r.variant_n, r.treatment),
          countReviewIds.has(c.id) ? reviewDelta(r.absolute) : number(r.absolute),
          countReviewIds.has(c.id) ? reviewRelative(r.relative_pct) : relativePercent(r.relative_pct),
        ]),
      ) +
      "<small>В каждой группе указаны число событий, знаменатель и доля. Разница рассчитана до округления.</small>";
  } else if (c.evidence === "Пересчёт по опубликованным долям") {
    results =
      table(
        [
          "Метрика",
          "Контроль",
          "Вариант",
          "Разница, п.п.",
          "Относительно контроля",
        ],
        c.results.map((r) => [
          c.variant_count > 2 ? r.metric + " · " + r.comparison : r.metric,
          number(r.baseline * 100) + "%",
          number(r.treatment * 100) + "%",
          number(r.absolute),
          relativePercent(r.relative_pct),
        ]),
      ) +
      "<small>Приближённый пересчёт по округлённым долям из публикации.</small>";
  } else if (c.evidence === "Пересчёт") {
    const daily = c.results[0].day != null;
    const labels = [
      "Сравнение",
      "Метрика",
      "База / вариант¹",
      "Разница",
      "Отн. разница",
    ];
    if (daily) labels.push("День", "N базы / варианта");
    results =
      table(
        labels,
        c.results.map((r) => {
          const values = [
            r.comparison,
            r.metric,
            number(r.baseline) + " / " + number(r.treatment),
            number(r.absolute) + " " + r.unit,
            r.relative_pct == null ? "—" : number(r.relative_pct) + "%",
          ];
          if (daily)
            values.push(
              number(r.day),
              number(r.n_control) + " / " + number(r.n_variant),
            );
          return values;
        }),
      ) +
      "<small>¹ Доли указаны от 0 до 1. Разница посчитана до округления.</small>";
  } else
    results = table(
      ["Метрика", "Что сообщила команда"],
      c.results.map((r) => [r.metric, r.reported]),
    );
  const reports = c.analyses ?? [];
  const facts =
    '<details class="facts"><summary>Дизайн и параметры</summary><dl>' +
    fields
      .map(
        ([k, v]) =>
          "<dt>" + esc(k) + "</dt><dd>" + esc(v ?? "Не указано") + "</dd>",
      )
      .join("") +
    "</dl>" +
    groups +
    "</details>";
  return (
    '<details id="' +
    esc(c.id) +
    '">' +
    caseSummary(c.company, c.title, shortResult(c), reports, c.id, c.practice_url) +
    '<div class="body">' + reports.map((report) => renderAnalysis(report, c.id)).join("") + "<p>" +
    esc(c.design) +
    "</p>" + renderMoneyComparison(c) + "<h3>" +
    esc(c.evidence) +
    "</h3>" +
    results +
    "<p>" +
    esc(c.note) +
    "</p>" +
    '<p><a href="decision/?case=' + encodeURIComponent(c.id) + '#memo">Подготовить решение по этому опыту</a></p>' +
    (c.practice_url && c.id !== "LA-me-paid-content-site-shorter-registration" ? '<p><a href="' + esc(c.practice_url) + '">Прими решение сам</a></p>' : "") +
    facts +
    '<p><a href="' +
    esc(c.source) +
    '">Первоисточник</a> · ' +
    esc(c.locator) +
    (c.extra_url
      ? ' · <a href="' + esc(c.extra_url) + '">' + esc(c.extra_label) + "</a>"
      : "") +
    (c.company === "Upworthy"
      ? ' · <a href="https://upworthy.natematias.com/about-the-archive">Словарь архива</a>'
      : "") +
    ' · <a href="#' +
    esc(c.id) +
    '">Ссылка на тест</a></p></div></details>'
  );
}

async function init() {
  const response = await fetch(new URL("cases.json?v=dd3845caf954", import.meta.url));
  if (!response.ok) throw new Error("Не удалось загрузить подборку");
  const cards = await response.json();
  const full = new Map(cards.map((card) => [card.id, card]));
  const companies = {};
  for (const card of cards)
    companies[card.company] = (companies[card.company] || 0) + 1;
  const entries = Array.from(full.values()).map((c) => ({
    id: c.id,
    title: c.title,
    company: c.company,
    hasReview: (c.analyses ?? []).some((report) => report.kind === "memo"),
    hasAnalysis: Boolean(c.analyses?.length),
    task: c.task,
    change: c.change,
    family: c.intervention_family,
    evidence: c.evidence,
    shape: c.subtype,
    risk: c.randomization_risk_period,
    search: JSON.stringify(c).toLocaleLowerCase(),
  }));
  const fmt = (n) => n.toLocaleString("ru-RU");
  const analysed = entries.filter((entry) => entry.hasAnalysis).length;
  byId("coverage").textContent = `К ${fmt(analysed)} из ${fmt(entries.length)} экспериментов опубликованы разборы агента`;
  for (const [scope, count] of Object.entries({
    all: entries.length, with: analysed, without: entries.length - analysed,
  })) byId("count-" + scope).textContent = fmt(count);

  const featured = ["NA-2715", "LA-teamleader-signup-customer-logos"];
  const rank = (id) => featured.includes(id) ? featured.indexOf(id) : featured.length;
  entries.sort((a, b) => rank(a.id) - rank(b.id));

  function option(id, label, value) {
    const o = document.createElement("option");
    o.textContent = label;
    o.value = value;
    byId(id).add(o);
  }
  for (const [company, n] of Object.entries(companies).sort())
    option("co", company + " (" + fmt(n) + ")", company);
  for (const key of ["task", "change", "family"]) {
    for (const v of [...new Set(entries.map((e) => e[key]))].sort((a, b) =>
      a.localeCompare(b, "ru"),
    ))
      option(key, v, v);
  }
  for (const v of [
    ...new Set(entries.map((e) => e.shape).filter(Boolean)),
  ].sort())
    option("shape", v, v);

  let selected = [],
    page = 0;
  const pageSize = 20;
  function renderPage() {
    const slice = selected.slice(page * pageSize, (page + 1) * pageSize);
    byId("list").innerHTML =
      slice.map((e) => renderCard(full.get(e.id))).join("") ||
      "<p>Совпадений нет. Измените запрос или сбросьте фильтры.</p>";
    byId("total").textContent =
      "Найдено " + fmt(selected.length) + " из " + fmt(entries.length);
    byId("page").textContent = selected.length
      ? fmt(page * pageSize + 1) + "–" + fmt(page * pageSize + slice.length)
      : "";
    byId("prev").disabled = page === 0;
    byId("next").disabled = (page + 1) * pageSize >= selected.length;
  }
  byId("atlas-filter").addEventListener("submit", (event) =>
    event.preventDefault(),
  );
  function filter() {
    const scope = byId("atlas-filter").elements.scope.value;
    const reviewsOnly = byId("with-review").checked;
    const words = byId("q").value.trim().toLocaleLowerCase().split(/\s+/);
    selected = entries.filter(
      (e) =>
        (scope === "all" || e.hasAnalysis === (scope === "with")) &&
        (!reviewsOnly || e.hasReview) &&
        (!byId("task").value || e.task === byId("task").value) &&
        (!byId("change").value || e.change === byId("change").value) &&
        (!byId("family").value || byId("family").value === e.family) &&
        (!byId("co").value ||
          (byId("co").value === "__other_sources"
            ? e.company !== "Upworthy"
            : byId("co").value === e.company)) &&
        (!byId("ev").value || byId("ev").value === e.evidence) &&
        (!byId("shape").value || byId("shape").value === e.shape) &&
        (!byId("risk").value || e.risk === (byId("risk").value === "flag")) &&
        words.every((w) => e.search.includes(w)),
    );
    page = 0;
    renderPage();
  }
  byId("atlas-filter").addEventListener("input", ({ target }) => {
    if (target.name === "scope") byId("with-review").checked = false;
    if (target.id === "with-review" && target.checked)
      byId("atlas-filter").elements.scope.value = "with";
    filter();
  });
  byId("atlas-filter").addEventListener("reset", () => setTimeout(filter, 0));
  for (const [id, delta] of [
    ["prev", -1],
    ["next", 1],
  ])
    byId(id).onclick = () => {
      page += delta;
      renderPage();
      byId("total").scrollIntoView();
    };
  filter();
  function openLinkedCase() {
    if (!location.hash) return;
    const replySuffix = "-paired-goal-answers";
    const toReplies = location.hash.endsWith(replySuffix);
    const id = toReplies
      ? location.hash.slice(1, -replySuffix.length)
      : location.hash.slice(1);
    if (
      !selected.some((e) => e.id === id) &&
      entries.some((e) => e.id === id)
    ) {
      byId("atlas-filter").elements.scope.value = "all";
      byId("with-review").checked = false;
      for (const el of byId("atlas-filter").querySelectorAll('input[type="search"], select'))
        el.value = "";
      filter();
    }
    const i = selected.findIndex((e) => e.id === id);

    if (i >= 0) {
      page = Math.floor(i / pageSize);
      renderPage();
      const el = byId(selected[i].id);
      el.open = true;
      const target = toReplies && byId(id + replySuffix);
      if (target) {
        const replies = target.parentElement.querySelectorAll(".analysis-reply");
        for (const reply of Array.from(replies).slice(0, 2)) reply.open = true;
        target.querySelector("summary").focus({ preventScroll: true });
        const scrollTarget = target.parentElement.querySelector(".analysis-highlight") ?? target;
        scrollTarget.scrollIntoView({ block: "start" });
      } else {
        el.scrollIntoView();
      }
    }
  }
  byId("list").addEventListener("click", (event) => {
    const link = event.target.closest("a.answer-jump");
    if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    event.stopPropagation();
    if (location.hash === link.hash) openLinkedCase();
    else location.hash = link.hash;
  });
  window.addEventListener("hashchange", openLinkedCase);
  openLinkedCase();
}
init().catch(() => {
  byId("total").textContent =
    "Не удалось загрузить карточки. Обновите страницу.";
});
