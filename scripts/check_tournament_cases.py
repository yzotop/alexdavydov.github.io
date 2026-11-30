"""Check the public case projection without invoking models."""
import hashlib,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
ORIGINALS = {'number-and-decision/originals/input.json': 'f44ae9927ce8bcf4287f39cf98f9e96583fab01bc7b76a13f94a777862040bb1', 'number-and-decision/originals/answer.txt': 'a2688712e2d6d9b29b699dd584ebcbf24772aaf3bc365a22cc9f19cd87ff0397', 'review-made-it-longer/originals/input.json': '5a8722345a9a60f443c3536e1333df695b6af79f2d899013a4413fd6377eceb8', 'review-made-it-longer/originals/first.txt': 'ffba6f80407d8d23120596d4a9992987d7510364bc9d52b9c42e63f48cecba99', 'review-made-it-longer/originals/review.txt': 'e2dafbbb0d4e2f7365fa2eb8b9c948e970f7fe3fabb79ff59dc8c3caff628514', 'review-made-it-longer/originals/final.txt': '9be4079bc32d6b14efe32c87d2fbc1ee64148615af3b64a81573e60ebbfcad53'}
PUBLIC_FILES=set(ORIGINALS)|{"number-and-decision/index.html","review-made-it-longer/index.html","cases.css","cases.js"}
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
    assert home.index('id="summary-results"')<home.index('id="follow-up-cases"')<home.index('id="chapters"')
    assert all('href="/ai-first/workshop/tournament/'+slug+'/"' in home for slug in ['number-and-decision','review-made-it-longer'])
    n=(base/"number-and-decision/index.html").read_text()
    assert all(t in n for t in ["−291,55 ₽","НЕ выполнен","без валютной конвертации","не исправленный ответ модели"])
    r=unescape((base/"review-made-it-longer/index.html").read_text())
    for name in ["first","final"]:
        assert json.loads((base/("review-made-it-longer/originals/"+name+".txt")).read_text())["memo"] in r
    assert 'edit' in r and 'approve' in r and 'не решает' in r
    print("Cases: six frozen originals, editorial labels, exact caption quotes and adapted currency PASS")
