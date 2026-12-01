#!/usr/bin/env python3
"""Compose the reading route while preserving all frozen source artifacts."""
from pathlib import Path
import argparse,re
ROOT=Path(__file__).resolve().parents[1]
DESCRIPTION='Два этапа турнира: как организовать работу агентов и как проверять аналитические решения. Результаты и сохранённые ответы, без запуска моделей на сайте.'


def set_description(text):
    return re.sub(r'(<meta\s+(?:name="description"|property="og:description")\s+content=")[^"]*(")',lambda m:m[1]+DESCRIPTION+m[2],text)


def render(root=ROOT):
    from render_tournament_repeat import render as repeat
    from render_tournament_pair import render as pair
    from render_tournament_gate import render as gate
    text=(root/'_partials/tournament-reader.html').read_text().strip()
    for key,value in {'SEASON':(root/'_partials/tournament-season.html').read_text().strip(),'REPEAT':repeat(root),'PAIR':pair(root),'GATE':gate(root)}.items():
        assert text.count('@@'+key+'@@')==1
        text=text.replace('@@'+key+'@@',value)
    return text


def workshop_entry():
    return '''<section class="wh-landing-section" id="tournament" aria-labelledby="tournament-heading">
<h2 id="tournament-heading">Турнир AI-команд</h2>
<a class="wh-landing-item" href="/ai-first/workshop/tournament/"><h3>Когда полезен проверяющий?</h3><p>Сравниваю способы исполнения и ревью: когда проверяющий помогает, а когда добавляет лишнюю работу. Сохранённые ответы и проверки процесса; сайт не запускает модели.</p><span class="wh-landing-action">Открыть турнир →</span></a>
</section>'''


def compose(text,start,end,body):
    assert text.count(start)==text.count(end)==1
    return re.sub(re.escape(start)+'.*?'+re.escape(end),lambda _:start+'\n'+body+'\n'+end,text,flags=re.S)


def check(root=ROOT):
    import json
    page=(root/'ai-first/workshop/tournament/index.html').read_text()
    assert set_description(page)==page,'Reader description drift'
    block=re.search(r'<!-- reader:start -->\n?(.*?)<!-- reader:end -->',page,re.S)
    assert block and block[1].strip()==render(root).strip(),'Generated reader route drift'
    work=(root/'ai-first/workshop/index.html').read_text()
    entry=re.search(r'<!-- tournament-entry:start -->\n?(.*?)<!-- tournament-entry:end -->',work,re.S)
    assert entry and entry[1].strip()==workshop_entry().strip(),'Generated workshop tournament entry drift'
    ids=re.findall(r'\bid="([^"]+)"',page)
    assert len(ids)==len(set(ids)),'Duplicate reader anchor'
    assert set(json.loads((root/'_partials/tournament-legacy-ids.json').read_text()))<=set(ids),'Lost legacy anchor'
    assert len(re.findall(r'<section[^>]+class="trn-reader-chapter"',page))==4
    hero=re.search(r'<section class="trn-reader-hero".*?</section>',page,re.S)[0]
    assert 'id="edition"' not in hero and 'id="roster"' not in hero
    assert hero.count('class="trn-stage-entry"')==2
    assert 'href="#stage-1"' in hero and 'href="#stage-2"' in hero
    assert 'Как организовать работу агентов' in hero and 'Как проверять аналитические решения' in hero
    summary=re.search(r'<div class="trn-summary".*?</div>',page,re.S)[0]
    assert 'Что показал первый этап' in summary and summary.count('<tr>')==5
    assert all(text in summary for text in ['0/3 → 3/3','12 → 9','не рейтинг моделей','3 специально внесённые ошибки'])
    assert 'href="#chapters">Как мы это проверили' in page and 'id="play" href="#rounds"' in page
    assert not re.search(r'<details[^>]*data-trn-protocol[^>]*\bopen\b',page)
    assert page.index('id="season-takeaway"')<page.index('<!-- repeat:start -->'),'Old takeaway escaped first season'
    final=re.search(r'<section id="conclusions".*?</section>',page,re.S)[0]
    assert 'Зафиксируйте, что считается правильным результатом.' in final and '15' not in final
    print('Reader: four compact chapters, two entries, mixed-series bridge, frozen sources and all legacy anchors PASS')


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true');args=parser.parse_args()
    path=ROOT/'ai-first/workshop/tournament/index.html';text=path.read_text()
    if '<!-- reader:start -->' not in text:
        assert not args.check,'Missing reader markers'
        text=re.sub(r'<main\b.*?</main>',lambda _:'<!-- reader:start -->\n'+render()+'\n<!-- reader:end -->',text,count=1,flags=re.S)
    result=set_description(compose(text,'<!-- reader:start -->','<!-- reader:end -->',render()))
    work=ROOT/'ai-first/workshop/index.html';old=work.read_text()
    if '<!-- tournament-entry:start -->' not in old:
        assert not args.check,'Missing workshop entry markers'
        old=re.sub(r'<section class="wh-landing-section" id="tournament".*?</section>',lambda _:'<!-- tournament-entry:start -->\n'+workshop_entry()+'\n<!-- tournament-entry:end -->',old,count=1,flags=re.S)
    new=compose(old,'<!-- tournament-entry:start -->','<!-- tournament-entry:end -->',workshop_entry())
    if args.check:
        assert result==text and new==old,'Generated tournament reading route drift'
        print('Tournament reading route and single workshop entry match sources')
    else:
        if result!=path.read_text():path.write_text(result)
        if new!=work.read_text():work.write_text(new)
        print('Rendered tournament reading route and workshop entry')


if __name__=='__main__':main()
