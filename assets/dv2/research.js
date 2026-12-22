for (const section of document.querySelectorAll("[data-research]")) {
  const filters = section.querySelector(".dv-filters");
  const rows = section.querySelectorAll("[data-topic]");
  const buttons = Array.from(filters.querySelectorAll("button[data-filter]"));

  function selectFilter(button) {
    const topic = button.dataset.filter;
    buttons.forEach((item) => {
      item.setAttribute("aria-pressed", String(item === button));
    });
    rows.forEach((row) => {
      row.hidden = topic !== "all" && row.dataset.topic !== topic;
    });
  }

  const topic = new URLSearchParams(location.search).get("topic");
  selectFilter(buttons.find((button) => button.dataset.filter === topic) || buttons[0]);
  filters.addEventListener("click", (event) => {
    const button = event.target.closest("button[data-filter]");
    if (!button) return;
    selectFilter(button);
    const url = new URL(location.href);
    if (button.dataset.filter === "all") url.searchParams.delete("topic");
    else url.searchParams.set("topic", button.dataset.filter);
    history.replaceState(history.state, "", url);
  });
  filters.hidden = false;
}

for (const exercise of document.querySelectorAll('[data-exercise]')) {
  const buttons = [...exercise.querySelectorAll('button[data-pick]')];
  const answers = {
    observed: ['Подтверждается', '110 из 1 000 против 100 из 1 000. Это разница в выборке. Знак эффекта для всей аудитории остаётся неопределённым.'],
    equal: ['Эквивалентность не доказана', 'Даже 90%-й интервал от −1,25 до +3,25 п. п. выходит за границы ±0,5 п. п. Данные допускают и заметное снижение, и рост.'],
    ship: ['Недостаточно данных для запуска', 'В примере нет правила запуска и результатов по защитным метрикам. По одной конверсии принять решение нельзя.']
  };
  function renewal(change) {
    const expansion = 200 + (change === 'extra' ? 50 : 0);
    const service = 100 + (change === 'service' ? 50 : 0);
    const total = 3000 + expansion;
    const rub = amount => amount.toLocaleString('ru-RU') + ' ₽';
    return ['3 продления · ' + rub(total),
      'Включаем 3 × 1 000 ₽ и расширение за ' + rub(expansion) +
      '. Разовую услугу за ' + rub(service) + ' исключаем. ' +
      (change === 'extra' ? 'Итог вырос на 50 ₽.' : change === 'service' ? 'Итог остался прежним.' : 'Это исходная сумма.')];
  }
  function choose(button) {
    const choice = button.dataset.pick;
    const [title, detail] = exercise.dataset.exercise === 'renewals' ? renewal(choice) : answers[choice];
    for (const item of buttons) item.setAttribute('aria-pressed', String(item === button));
    exercise.querySelector('strong').textContent = title;
    exercise.querySelector('p').textContent = detail;
  }
  for (const button of buttons) button.addEventListener('click', () => choose(button));
  choose(buttons[0]);
  exercise.hidden = false;
}
