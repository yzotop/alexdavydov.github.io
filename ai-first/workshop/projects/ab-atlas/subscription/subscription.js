
"use strict";

const forms = {
  A: {hits: 3388, free: 1670, paid: 33, revenue: 1263.50},
  B: {hits: 3631, free: 2084, paid: 26, revenue: 1187.00},
};
const metrics = {
  free: {
    label: "Бесплатные регистрации на 1 000 обращений",
    advantage: "больше бесплатных регистраций на 1 000 обращений",
    tradeoff: "У B при этом меньше платных регистраций и ниже выручка на 1 000 обращений.",
  },
  paid: {
    label: "Платные регистрации на 1 000 обращений",
    advantage: "больше платных регистраций на 1 000 обращений",
    tradeoff: "У A при этом меньше бесплатных регистраций на 1 000 обращений.",
  },
  revenue: {
    label: "Выручка в долларах на 1 000 обращений",
    advantage: "больше выручки на 1 000 обращений",
    tradeoff: "У A при этом меньше бесплатных регистраций на 1 000 обращений.",
  },
};
const decimals = new Intl.NumberFormat("ru-RU", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});
const valueText = (key, value) => key === "revenue"
  ? decimals.format(value) + " USD"
  : decimals.format(value);
const show = key => {
  const metric = metrics[key];
  const scores = Object.fromEntries(Object.entries(forms).map(([arm, row]) =>
    [arm, row[key] / row.hits * 1000]
  ));
  const lead = scores.B > scores.A ? "B" : "A";
  const other = lead === "A" ? "B" : "A";
  document.getElementById("metric-label").textContent = metric.label;
  const decision = "По этой метрике лидирует " + lead;
  const reason = "У формы " + lead + " на " + valueText(key, scores[lead] - scores[other]) + " " + metric.advantage + ".";
  document.getElementById("decision").textContent = decision;
  document.getElementById("effect-value").textContent = "+" + valueText(key, scores[lead] - scores[other]);
  document.getElementById("effect-unit").textContent = metric.advantage;
  document.getElementById("announcement").textContent = decision + ". " + reason;
  document.getElementById("tradeoff").textContent = metric.tradeoff;
  const labels = {free:"Бесплатные регистрации",paid:"Платные регистрации",revenue:"Выручка, USD"};
  document.getElementById("other-metrics").replaceChildren(...Object.keys(metrics).map(k=>{
    const tr=document.createElement("tr"),th=document.createElement("th");th.scope="row";th.textContent=labels[k];tr.append(th);
    for(const arm of ["A","B"]){const td=document.createElement("td");td.textContent=valueText(k,forms[arm][k]/forms[arm].hits*1000);tr.append(td);}return tr;
  }));
  for (const [arm, score] of Object.entries(scores)) {
    const row = document.getElementById("row-" + arm.toLowerCase());
    row.dataset.leads = String(arm === lead);
    row.querySelector(".sp-bar").style.width = (score / scores[lead] * 100) + "%";
    row.querySelector(".sp-value").textContent = valueText(key, score);
  }
  document.getElementById("prompt").hidden = true;
  document.getElementById("result").hidden = false;
};

const choices = document.querySelectorAll('input[name="metric"]');
for (const choice of choices) {
  choice.addEventListener("change", () => show(choice.value));
  if (choice.checked) show(choice.value);
}

document.getElementById("reset-choice").addEventListener("click",()=>{for(const choice of choices)choice.checked=false;document.getElementById("result").hidden=true;document.getElementById("prompt").hidden=false;document.getElementById("announcement").textContent="Выберите главную метрику";choices[0].focus();});

// Native hash navigation must reveal the saved replies without selecting a goal.
function revealOriginals() {
  if (location.hash === "#agent-originals") {
    const replies = document.getElementById("agent-originals");
    replies.open = true;
    requestAnimationFrame(() => replies.scrollIntoView({block: "start"}));
  }
}
window.addEventListener("hashchange", revealOriginals);
revealOriginals();
