(() => {
  const article = document.querySelector('.p4');
  const box = article?.querySelector('.choices');
  if (!box) return;

  const states = [...article.querySelectorAll('.state')];
  const review = article.querySelector('.office-review');
  const swap = review?.querySelector('[data-swap]');

  function checkAdvice(state) {
    const choice = review.querySelector('[aria-pressed="true"]');
    const [a, b] = [...state.querySelectorAll('dd')].map(node =>
      Number(node.textContent.replace(/[\s,]/g, ''))
    );
    const leader = a > b ? '16' : '17';
    const store = choice.dataset.store;
    let verdict, reason;
    if (store === 'share') {
      verdict = 'Недостаточно данных';
      reason = 'Отчёт показывает только прирост суммы. Чтобы проверить долю, запросите суммы возвратов и продажи после скидок за обе недели по №17.';
    } else if (leader === store) {
      verdict = 'Рекомендация подтверждается';
      reason = 'У №' + leader + ' самый большой прирост суммы возвратов. Можно предложить проверку директору. Причину роста ещё предстоит выяснить.';
    } else {
      verdict = 'Рекомендация не проходит';
      reason = 'По этой версии первым нужно проверить №' + leader + '. ' +
        (store === '16' ? 'Выбор №16 остаётся в журнале с отчётом от 2 марта.' :
          'Выбор №17 можно обосновать только после уточнения данных.');
    }
    review.querySelector('[data-version]').textContent = state.querySelector('.printopt').textContent;
    review.querySelector('[data-verdict]').textContent = verdict;
    review.querySelector('[data-reason]').textContent = reason;
  }

  function choose(n) {
    article.querySelectorAll('.r5map g').forEach((g,i) => g.classList.toggle('active',i === n));
    states.forEach((s,i) => s.hidden = i !== n);
    box.querySelectorAll('button').forEach((b,i) => b.setAttribute('aria-pressed',String(i === n)));
    if (review) {
      checkAdvice(states[n]);
      swap.textContent = n === 0 ? 'Проверить по отчёту от 9 марта' : 'Проверить по отчёту от 2 марта';
    }
  }

  if (review) {
    swap.addEventListener('click', () => choose(states[0].hidden ? 0 : 1));
    const buttons = review.querySelectorAll('[data-store]');
    buttons.forEach(button => button.addEventListener('click', () => {
      buttons.forEach(b => b.setAttribute('aria-pressed',String(b === button)));
      checkAdvice(states.find(s => !s.hidden));
    }));
  }
  choose(0);
  box.hidden = false;
  if (review) review.hidden = false;
  box.querySelectorAll('button').forEach(b =>
    b.addEventListener('click', () => choose(Number(b.dataset.step)))
  );
})();
