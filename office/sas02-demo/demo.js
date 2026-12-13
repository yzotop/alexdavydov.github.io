{
  const form = document.getElementById("sas02-form");
  const source = JSON.parse(document.getElementById("sas02-demo-input").textContent);
  const feedback = document.getElementById("sas02-feedback");
  const receiptLink = document.getElementById("sas02-open-receipt");
  const emptyReceipt = document.getElementById("sas02-receipt-empty");
  const receipt = document.getElementById("sas02-receipt-content");
  document.getElementById("sas02-submit").disabled = false;

  const errors = {
    average: document.getElementById("sas02-average-error"),
    leading: document.getElementById("sas02-leading-error"),
    conclusion: document.getElementById("sas02-conclusion-error"),
  };

  function setError(name, message) {
    errors[name].textContent = message;
    errors[name].hidden = !message;
    for (const input of form.querySelectorAll(`[name="${name}"]`)) {
      if (message) input.setAttribute("aria-invalid", "true");
      else input.removeAttribute("aria-invalid");
    }
  }

  function setReceipt(accepted) {
    receiptLink.hidden = !accepted;
    receipt.hidden = !accepted;
    emptyReceipt.hidden = accepted;
  }

  function cents(value) {
    const match = /^(\d{1,8})(?:[.,](\d{1,2}))?$/.exec(value.trim());
    return match ? 100 * Number(match[1]) + Number((match[2] || "").padEnd(2, "0")) : null;
  }

  function checkAverage(value) {
    if (!value.trim()) return "Введите средний чек.";
    const actual = cents(value);
    if (actual === null) return "Введите число с точностью до двух знаков после запятой или точки.";
    if (actual === source.v1_average_cents) return "Это значение V1. Возьмите продажи и заказы V2 за 23–29 ноября.";
    if (actual !== source.average_cents) return "Сверьте деление продаж на число завершённых заказов в строке 23–29 ноября.";
    return "";
  }

  form.addEventListener("input", event => {
    if (Object.hasOwn(errors, event.target.name)) setError(event.target.name, "");
    setReceipt(false);
    feedback.textContent = "";
    delete feedback.dataset.state;
  });

  form.addEventListener("submit", event => {
    event.preventDefault();
    const answer = new FormData(form);
    const messages = {
      average: checkAverage(answer.get("average")),
      leading: !answer.has("leading") ? "Выберите один вклад."
        : answer.get("leading") === source.leading ? "" : "Сравните величину обоих вкладов по модулю.",
      conclusion: !answer.has("conclusion") ? "Выберите вывод."
        : answer.get("conclusion") === source.conclusion ? "" : "Разложение показывает вклады. Для оценки акции нужно отдельное сравнение с данными о промо.",
    };
    for (const [name, message] of Object.entries(messages)) setError(name, message);
    const incomplete = Object.keys(messages).find(name => messages[name]);
    setReceipt(!incomplete);
    if (incomplete) {
      feedback.textContent = "Ответ нужно уточнить. Проверьте отмеченные поля.";
      feedback.dataset.state = "returned";
      form.querySelector(`[name="${incomplete}"]`).focus();
      return;
    }
    feedback.textContent = "Разбор принят в демо. Квитанция готова.";
    feedback.dataset.state = "accepted";
    feedback.focus();
  });
}

// Both views stay in this document, preserving the visitor's three inputs.
function showSas02View() {
  const isReceipt = window.location.hash === '#sas02-demo-receipt';
  document.getElementById('sas02-demo').hidden = isReceipt;
  document.getElementById('sas02-demo-receipt').hidden = !isReceipt;
  window.scrollTo(0, 0);
}
showSas02View();
window.addEventListener('hashchange', showSas02View);
