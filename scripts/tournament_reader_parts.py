"""Compact chapter wrappers around preserved, frozen evidence renderers."""
from pathlib import Path
from html import escape
import json


def protocol(legacy, old_id, new_id, title):
    legacy=legacy.replace('id="'+old_id+'"','id="'+new_id+'"',1)
    return '<details class="trn-reader-protocol" data-trn-protocol id="'+new_id+'-details"><summary>'+title+'</summary>'+legacy+'<p><a data-reader-close href="#'+old_id+'">Вернуться к выводу главы</a></p></details>'


def links(previous, following, text):
    return '<nav class="trn-reader-next" aria-label="Дальше по истории">'+ ('<a href="#'+previous+'">← Предыдущая глава</a>' if previous else '') + '<a href="#'+following+'">'+text+' →</a></nav>'


def render_repeat_chapter(root, legacy):
    return '''<section id="stocks-repeat" class="trn-reader-chapter" aria-labelledby="chapter-02-title">
<p class="trn-reader-number">02</p><h2 id="chapter-02-title">Уточнили задачу</h2>
<p class="trn-reader-question">Что изменится, если убрать неоднозначность?</p>
<p class="trn-reader-result">Явно записали: бюджет — потолок, остаток допустим; приоритетный товар нужно заказать по максимуму. В повторе все пять способов работы дали одинаковый заказ.</p>
<p>Количество приоритетного товара: у четырёх конфигураций 376 → 388, у «С ревью» 388 → 388. Проверяющий подтвердил уже верный черновик.</p>
<p class="trn-reader-limit">Один повтор не отделяет влияние формулировки от случайности генерации. Дальше проверяем ревью на подготовленной ошибке.</p>
'''+protocol(legacy,'stocks-repeat','repeat-protocol','Условия до и после, таблицы и оригинальные ответы')+links('first-season','review-pair','Дальше: проверяем ревью на ошибках')+'</section>'


def mixed_evidence(root):
    base=root/'ai-first/workshop/tournament/approval-gate'
    data=json.loads((base/'RESULTS.json').read_text())
    def original(path, label, review=False):
        text=(base/path).read_text();body='<blockquote class="trn-task-quote">'+escape(json.loads(text)['review'])+'</blockquote>' if review else '<pre>'+escape(text)+'</pre>'
        return '<details class="trn-repeat-original"><summary>'+label+' · оригинал, суммы в фунтах</summary>'+body+'<p><a href="approval-gate/'+path+'">Скачать файл без изменений</a></p></details>'
    cases=''.join('<details class="trn-reader-mixed-case" id="mixed-'+c['id']+'"><summary>'+escape(c['title'])+'</summary>'+original(c['input'],'Подготовленный вход')+original(c['before_review'],'Первое ревью смешанной серии',True)+original(c['before_final'],'Финальный ответ смешанной серии')+'</details>' for c in data['cases'])
    return '''<details class="trn-reader-protocol" data-trn-protocol id="mixed-series-protocol"><summary>Смешанная серия: шесть предъявлений и 12 оригинальных ответов</summary>
<h3>Отдельный набор после контрольной пары</h3><p>Три специально внесённые ошибки: неверная сумма, превышение бюджета и нарушение приоритета. Три верных контроля — независимые предъявления одного побайтно одинакового черновика. Это не три разных заказа.</p>
<p>Все шесть заказов по числам стали верными. В трёх верных контролях изменилось только evidence — обоснование; весь ответ побайтно не сохранился. Оценку делал ассистент-организатор с известным ключом, не пользователь. Один набор не оценивает надёжность; исправление без ревью отдельно не запускали.</p>
'''+cases+'<p><a data-reader-close href="#review-pair">Вернуться к выводу главы</a></p></details>'


def render_pair_chapter(root, legacy):
    return '''<section id="review-pair" class="trn-reader-chapter" aria-labelledby="chapter-03-title">
<p class="trn-reader-number">03</p><h2 id="chapter-03-title">Проверили проверяющего</h2>
<p class="trn-reader-question">Найдёт ли ревью ошибку и сохранит ли верный заказ?</p>
<p class="trn-reader-result">В контрольной паре ревью нашло ошибку распределения и не испортило верный черновик. Его финал совпал с входом побайтно.</p>
<p class="trn-reader-limit">Ошибка внесена специально для контрольной проверки. Два подготовленных входа и четыре модельных вызова — одна пара, не оценка надёжности.</p>
'''+protocol(legacy,'review-pair','pair-protocol','Контрольная пара: оба черновика, первые ревью и финалы')+'''
<div class="trn-reader-bridge"><h3>Затем — отдельная смешанная серия</h3>
<p>Взяли три ошибки — сумму, бюджет и приоритет — и три независимых предъявления одного верного черновика. Ревью нашло ошибки; все заказы стали верными по числам.</p>
<p><strong>Проверяющий одобрил верные черновики, но процесс всё равно отправил их на повторное написание.</strong> Именно этот лишний шаг изменил объяснения. Получилось 12 вызовов: шесть ревью и шесть финалов. Побайтное совпадение из контрольной пары здесь не повторилось.</p>
<p>Следующий вопрос — как сделать сохранность свойством процесса. Новую версию проверяем на точно тех же шести входах смешанной серии.</p></div>
'''+mixed_evidence(root)+links('stocks-repeat','approval-gate','Дальше: меняем процесс')+'</section>'


def render_gate_chapter(root, legacy):
    return '''<section id="approval-gate" class="trn-reader-chapter" aria-labelledby="chapter-04-title">
<p class="trn-reader-number">04</p><h2 id="chapter-04-title">Изменили процесс</h2>
<p class="trn-reader-question">Как не переписывать уже одобренный ответ?</p>
<p class="trn-reader-result">На тех же шести входах смешанной серии добавили явный вердикт и выбор пути в коде. Одобренный исходник возвращается без изменений. Ошибки исправились, вызовов стало 9 вместо 12.</p>
<dl class="trn-reader-routes"><div><dt>Одобрено</dt><dd>Код возвращает исходный файл, исправитель не вызывается.</dd></div><div><dt>Нужна правка</dt><dd>Один вызов исправителя с его черновиком и ревью.</dd></div><div><dt>Нужны данные</dt><dd>Заказ не выпускается. В серии ветка не встретилась; проверена только unit-тестом.</dd></div></dl>
<p>Весь верный ответ сохранился побайтно: 0/3 → 3/3. Три ошибки исправлены в обеих версиях. Пропущены три ненужных вызова; экономия денег, времени и труда не измерена.</p>
<p class="trn-reader-limit">Три верных контроля — повтор одного черновика, не три разных заказа. Это сравнение версий процесса, не одной фразы. Код гарантирует отсутствие переписывания при одобрении, а не правильность самого одобрения.</p>
'''+protocol(legacy,'approval-gate','gate-protocol','Схема, сравнение до/после, шесть случаев и происхождение файлов')+links('review-pair','conclusions','Дальше: общий вывод')+'</section>'
