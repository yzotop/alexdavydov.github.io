"""Check the public case projection without invoking models."""
import hashlib,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
ORIGINALS = {'number-and-decision/originals/input.json': 'f44ae9927ce8bcf4287f39cf98f9e96583fab01bc7b76a13f94a777862040bb1', 'number-and-decision/originals/answer.txt': 'a2688712e2d6d9b29b699dd584ebcbf24772aaf3bc365a22cc9f19cd87ff0397', 'review-made-it-longer/originals/input.json': '5a8722345a9a60f443c3536e1333df695b6af79f2d899013a4413fd6377eceb8', 'review-made-it-longer/originals/first.txt': 'ffba6f80407d8d23120596d4a9992987d7510364bc9d52b9c42e63f48cecba99', 'review-made-it-longer/originals/review.txt': 'e2dafbbb0d4e2f7365fa2eb8b9c948e970f7fe3fabb79ff59dc8c3caff628514', 'review-made-it-longer/originals/final.txt': '9be4079bc32d6b14efe32c87d2fbc1ee64148615af3b64a81573e60ebbfcad53'}
ORIGINALS.update({'cautious-conclusion/originals/draft.txt': 'bfb5c6dbcc1adb24c397fd2a5ab75b638f343fde19066be986403f93cf9edc1b', 'cautious-conclusion/originals/evidence.txt': '1abc087d71418ca066da0605d5687c5f89ee5e2842d4850dd78300cad30e0ca9', 'cautious-conclusion/originals/instruction.txt': '0197f7df117c6a5c1faa59a81112a120a514865c6352093a22b0c217e2a507f5', 'cautious-conclusion/originals/procedure.txt': 'd7afcdc147bc2db986b6786e43138c649f8d62114e8d2599755559e61f7d0385', 'cautious-conclusion/originals/a1.txt': '345245cc542cc70c6486ffb0e7896ed23a1bfc1b982aee599e84ece8dfe47f22', 'cautious-conclusion/originals/a2.txt': '72cf1ba1391f5606f4cddadf96e8c67cb1a5e9b29682c0ce547e9d74ab6e74c8', 'cautious-conclusion/originals/b1.txt': 'cc3ec6393bfa7e7984ae54f0822d5b2dce504f35d4576435252d4b70c931fe57', 'cautious-conclusion/originals/b2.txt': '72a5bf4b161cf4f5cbf49f83ee856cc8934a58983b6aee28efa957685116fc92', 'cautious-conclusion/originals/a1-outcome.json': 'ed90d014b76edc854b374650aca94274f7b6c2c0f558ea1e3a9833fbb442ca10', 'cautious-conclusion/originals/a2-final.txt': '8295ff76b01af212d9c057cbbe5dfdb9a7c33bd76414a97cf215a28c77e2e301', 'cautious-conclusion/originals/b1-final.txt': 'bfb5c6dbcc1adb24c397fd2a5ab75b638f343fde19066be986403f93cf9edc1b', 'cautious-conclusion/originals/b2-final.txt': 'bfb5c6dbcc1adb24c397fd2a5ab75b638f343fde19066be986403f93cf9edc1b'})
PUBLIC_FILES=set(ORIGINALS)|{"number-and-decision/index.html","review-made-it-longer/index.html","cases.css","cases.js","cautious-conclusion/index.html"}
def check(root=ROOT):
    from html import unescape
    base=root/"ai-first/workshop/tournament"
    for file,sha in ORIGINALS.items():
        raw=(base/file).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==sha,("Changed case original",file)
        assert not re.search(rb"/Users/|PRIVATE KEY|Authorization:",raw)
    for slug in ["number-and-decision","review-made-it-longer"]:
        page=(base/slug/"index.html").read_text()
        assert not re.search(r"£|GBP|фунт",page,re.I),"Unadapted currency in case presentation"
        assert 'id="originals"' in page and 'id="outcome-title"' in page
    home=(base/"index.html").read_text()
    assert home.index('id="stage-1"')<home.index('id="summary-results"')<home.index('id="chapters"')<home.index('id="stage-2"')<home.index('id="follow-up-cases"')
    assert all('href="/ai-first/workshop/tournament/'+slug+'/"' in home for slug in ['number-and-decision','review-made-it-longer','cautious-conclusion'])
    assert (base/"cautious-conclusion/originals/draft.txt").read_bytes()==(base/"cautious-conclusion/originals/b1-final.txt").read_bytes()==(base/"cautious-conclusion/originals/b2-final.txt").read_bytes()
    new=(base/"cautious-conclusion/index.html").read_text()
    assert all(t in new for t in ['синтетически изменено','не доказательство вреда','фактически верны','6/8','8/8','полезно запрошены данные'])
    n=(base/"number-and-decision/index.html").read_text()
    assert all(t in n for t in ["−291,55 ₽","НЕ выполнен","без валютной конвертации","не исправленный ответ модели"])
    r=unescape((base/"review-made-it-longer/index.html").read_text())
    for name in ["first","final"]:
        assert json.loads((base/("review-made-it-longer/originals/"+name+".txt")).read_text())["memo"] in r
    assert 'edit' in r and 'approve' in r and 'не решает' in r
    print("Cases: eighteen frozen originals, editorial labels, exact caption quotes and adapted currency PASS")
