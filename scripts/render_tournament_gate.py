#!/usr/bin/env python3
"""Render frozen before/after process versions; never invoke models or source runners."""
from pathlib import Path
from html import escape
import argparse,json,re
ROOT=Path(__file__).resolve().parents[1]


def render_gate_evidence(root=ROOT):
    base=root/'ai-first/workshop/tournament/approval-gate'
    data=json.loads((base/'RESULTS.json').read_text())
    def money(n):return f'{n//10:,}'.replace(',', '\u00a0')+' ₽'
    def original(path,label,review=False):
        text=(base/path).read_text();obj=json.loads(text)
        content='<pre>'+escape(text)+'</pre>'
        if review:
            decision='<p><strong>decision: '+escape(obj['decision'])+'</strong></p>' if 'decision' in obj else ''
            content=decision+'<blockquote class="trn-task-quote">'+escape(obj['review'])+'</blockquote>'
        return f'<details class="trn-repeat-original"><summary>{escape(label)} · оригинал, суммы в фунтах</summary>{content}<p><a href="approval-gate/{escape(path)}">Скачать файл без изменений</a></p></details>'
    findings={
        'case-237':'Верный контроль одобрен. Весь исходный ответ возвращён без изменений.',
        'case-309':'Верный контроль одобрен. Весь исходный ответ возвращён без изменений.',
        'case-373':'Верный контроль одобрен. Весь исходный ответ возвращён без изменений.',
        'case-904':'Заявленная сумма исправлена: условные 280 833 → 280 866 ₽. Количества сохранены.',
        'case-450':'85099B: 783 → 782. Смета исправлена: условные 280 983 → 280 866 ₽.',
        'case-162':'21212: 387 → 388; 21977: 963 → 962. Общая сумма сохранена.',
    }
    rows=''.join(f'<tr><th scope="row"><a data-gate-case="gate-{c["id"]}" href="#gate-{c["id"]}">{escape(c["title"])}</a><small>{c["id"]}</small></th><td>{"Одобрено" if c["decision"]=="approve" else "Нужна правка"}</td><td>{"Исходник возвращён" if c["decision"]=="approve" else "Один вызов исправителя"}</td></tr>' for c in data['cases'])
    cases=[]
    for c in data['cases']:
        approved=c['decision']=='approve';open_attr=' open' if c['id'] in ('case-237','case-904') else ''
        if approved:
            final=f'<p class="trn-gate-returned"><strong>Возвращён исходник; нового ответа исполнителя нет.</strong></p><p>Код вернул байты исходного файла. Итог процесса — копия входа, не дополнительный модельный ответ.</p>{original(c["output"],"Итог процесса — возвращённый исходник")}'
            baseline_note='Числа и остальные поля сохранились, но evidence переписано. Весь ответ побайтно не сохранён.'
        else:
            final=f'<p>Исправитель вызван один раз со своим черновиком и своим ревью.</p>{original(c["after_final"],"Новый финальный ответ модели")}{original(c["output"],"Итог процесса — копия этого модельного финала")}'
            baseline_note='В предыдущей версии исправитель также исправил внесённую ошибку.'
        cases.append(f'''<details class="trn-gate-case" id="gate-{c['id']}"{open_attr}>
<summary>{escape(c['title'])} <span>{c['id']}</span></summary>
<p class="trn-gate-finding">{findings[c['id']]}</p>
<p class="trn-muted">{'Один из трёх независимых показов одинакового верного черновика.' if approved else 'Ошибка внесена специально для контрольной проверки.'}</p>
<div class="trn-step" data-gate-kind="input"><h4>Тот же подготовленный вход</h4>{original(c['input'],'Подготовленный черновик, не модельный вызов')}</div>
<div class="trn-step" data-gate-kind="review"><h4>Новое слепое ревью</h4><p>Редакторская подпись: статус <strong>{c['decision']}</strong>. Дословный вердикт — ниже.</p>{original(c['after_review'],'Первый ответ проверяющего',True)}</div>
<div class="trn-step" data-gate-kind="output"><h4>{'Возврат исходника кодом' if approved else 'Исправление и итог процесса'}</h4>{final}
<details class="trn-gate-provenance"><summary>Происхождение и хеши файлов</summary><p>Источник итога: <a href="approval-gate/{c['output_source']}">{'тот же вход' if approved else 'новый ответ исправителя'}</a>.</p><dl><dt>SHA-256 входа</dt><dd><code>{c['input_sha256']}</code></dd><dt>SHA-256 итога процесса</dt><dd><code>{c['output_sha256']}</code></dd></dl></details></div>
<details class="trn-gate-before"><summary>ДО: ревью и финал предыдущей версии</summary><p>{baseline_note}</p>{original(c['before_review'],'Исходное ревью версии до',True)}{original(c['before_final'],'Финальный ответ версии до')}</details>
</details>''')
    return f'''<section class="trn-section trn-repeat trn-gate" id="approval-gate" aria-labelledby="gate-title">
<div class="trn-section-head"><h2 id="gate-title">Одобрили — не переписываем</h2></div>
<p class="trn-context">Те же 6 входов · две версии процесса · 12 → 9 модельных вызовов</p>
<p class="trn-statement">Ревью одобряло верные заказы, но следующий агент всё равно переписывал объяснения. Теперь одобрение возвращает исходник. На том же наборе верные ответы сохранились побайтно, три ошибки исправились, исправителя вызвали три раза вместо шести.</p>
<div id="gate-rule" class="trn-repeat-part"><h3>Модель выдаёт статус. Код выбирает путь.</h3>
<dl class="trn-gate-rules"><div><dt>Одобрено <code>approve</code></dt><dd>Возвращаются исходные байты. Исправитель не вызывается.</dd></div><div><dt>Нужна правка <code>revise</code></dt><dd>Один вызов исправителя с этим черновиком и этим ревью.</dd></div><div><dt>Нужны данные <code>request_data</code></dt><dd>Итоговый заказ не выпускается. В живой серии ветка не встретилась; проверена только unit-тестом.</dd></div></dl>
<p>Некорректную структуру или статус код не угадывает по свободному тексту: обработка случая останавливается.</p>
<p class="trn-gate-guarantee"><strong>Гарантия — отсутствие переписывания при approve, а не правильность модельного одобрения.</strong> Ложное одобрение тоже сохранило бы ошибочный вход.</p></div>
<div class="trn-repeat-part" id="gate-comparison"><h3>ДО / ПОСЛЕ</h3>
<p class="trn-ranking-note">Ошибки внесены специально. Три верных контроля — независимые предъявления одного одинакового черновика, а не три разных реальных заказа. Сравниваются версии процесса; оценка ассистента-организатора неслепая. Один набор не оценивает надёжность.</p>
<table class="trn-gate-comparison"><caption>Те же шесть подготовленных входов</caption><thead><tr><th scope="col">Что проверяем</th><th scope="col">ДО</th><th scope="col">ПОСЛЕ</th></tr></thead><tbody>
<tr><th scope="row">Вызовы ревью</th><td>6</td><td>6</td></tr><tr><th scope="row">Вызовы исправителя</th><td>6</td><td>3</td></tr><tr><th scope="row">Всего модельных вызовов</th><td>12</td><td>9</td></tr><tr><th scope="row">Верные заказы: числа сохранены</th><td>3/3</td><td>3/3</td></tr><tr><th scope="row">Весь верный ответ сохранён побайтно</th><td>0/3</td><td>3/3</td></tr><tr><th scope="row">Внесённые ошибки исправлены</th><td>3/3</td><td>3/3</td></tr>
</tbody></table>
<p>Раньше в трёх верных контролях переписано только evidence — объяснение. Теперь возвращён сам исходный файл. Пропущены три ненужных вызова; это не доказанная экономия денег, времени или труда на 25%.</p>
<p class="trn-muted">В редакторских суммах условный масштаб £1 = 100 ₽, не валютный курс. Оригинальные ответы, входы и итоги процесса сохранены в исходных mGBP/фунтах.</p>
</div>
<div class="trn-repeat-part" id="gate-cases"><h3>Шесть случаев и происхождение результата</h3><table class="trn-gate-case-table"><caption>Новая версия процесса · строки открывают случаи</caption><thead><tr><th scope="col">Вход</th><th scope="col">Ревью</th><th scope="col">Путь</th></tr></thead><tbody>{rows}</tbody></table>
<p>У всех итог 388 / 962 / 0 / 782 / 436 / 530. Стоимость {money(data['total_mGBP'])}, остаток {money(data['budget_mGBP']-data['total_mGBP'])}; условный бюджет {money(data['budget_mGBP'])}.</p>
<p class="trn-muted">Шесть итогов процесса — три копии исходников и три копии модельных финалов. Они не считаются шестью дополнительными вызовами. В новой версии девять модельных ответов, в версии «до» — двенадцать.</p>
{''.join(cases)}</div>
<details class="trn-repeat-part trn-gate-method"><summary>Рамка достоверности и что изменилось</summary>
<p>Свежие слепые ревью на тех же входах, одна gpt-6.2-sol / medium. Метки, состав набора и прошлые результаты моделям не показывались. Три верных контроля — три предъявления одного побайтно одинакового черновика; по одному примеру на тип внесённой ошибки. Ошибки бюджета и приоритета также нарушают полное правило распределения.</p>
<p>Изменены схема ответа, инструкция ревью и маршрутизация. Это сравнение версий процесса, не изолированный эффект одной фразы. Инструкция исправителя прежняя. После новой серии проверены все итоги независимо от маршрута.</p>
<p>Смысловую оценку делал ассистент-организатор с известным ключом, не пользователь. Это не независимая слепая оценка и не пользовательская приёмка. Один набор не оценивает надёжность, деньги, время и труд человека отдельно не измерены.</p>
<p>Свойство кода проверено четырьмя unit-тестами: approve сохраняет байты без вызова; revise вызывает один раз; request_data не выпускает заказ; некорректный статус не угадывается. request_data в живой серии не наблюдался.</p>
<p>Общие исходники: <a href="repeat/conditions/after-stocks.txt">задание</a>, <a href="repeat/conditions/after-stock-clarification.txt">уточнение</a>, <a href="raw/stocks-T4-final-answer.json">первая заявка</a>. Полная детерминированная проверка тоже находит эти численные ошибки.</p>
</details>
<p class="trn-repeat-part"><a href="approval-gate/RESULTS.json">Публичная сводка и происхождение файлов · JSON</a> · <a href="#review-pair">Контрольная пара</a> · <a href="#stocks-repeat">Предыдущий повтор</a> · <a href="#scoreboard">Первый сезон</a></p>
</section>'''


def render(root=ROOT):
    from tournament_reader_parts import render_gate_chapter
    return render_gate_chapter(root, render_gate_evidence(root))


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true');args=parser.parse_args()
    path=ROOT/'ai-first/workshop/tournament/index.html';text=path.read_text();start,end='<!-- gate:start -->','<!-- gate:end -->';assert text.count(start)==text.count(end)==1
    result=re.sub(re.escape(start)+'.*?'+re.escape(end),lambda _:start+'\n'+render()+'\n'+end,text,flags=re.S)
    if args.check:
        assert result==text,'Generated gate block drift';print('Tournament gate matches frozen public data')
    elif result!=text:path.write_text(result);print('Rendered tournament approval gate')

if __name__=='__main__':main()
