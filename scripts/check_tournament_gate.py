#!/usr/bin/env python3
"""Check saved routing evidence, never run a model or an experiment runner."""
from pathlib import Path
import json,hashlib,re
ROOT=Path(__file__).resolve().parents[1]
MODEL_EXPECTED = {
    "approval-gate/before/raw/case-373-final-answer.json": "14be2e99b6b827a459d1b9d1a4ce8397baaea7e24c5f6ea1805fcdddfbe36fc5",
    "approval-gate/before/raw/case-309-final-answer.json": "15783b839d2bb3b72b0d722a0d3c50c5cd24bb898a479e29dd10290837a94e28",
    "approval-gate/before/raw/case-237-final-answer.json": "19f3af5334ae145a82e592184665a3a17d5be1da8c9ece5147b25578a698978a",
    "approval-gate/before/raw/case-904-final-answer.json": "72800c1921698f54787dd3884166241fb9cf5fdaf8cae68ff76f3ec71e8e919d",
    "approval-gate/before/raw/case-450-final-answer.json": "91678907d8b6997dc2c77de081f7e3252d621a31155925d7d248d21e31fbd657",
    "approval-gate/before/raw/case-373-review-answer.json": "941709c19852737f912ce94d861d2b3647a233b5305f4dae506ccb4e5878cfed",
    "approval-gate/before/raw/case-904-review-answer.json": "b9a28d0c5b8e43b31e9e7e12ac8b00601f82fd8e380e6c38ef55ba045a349e59",
    "approval-gate/before/raw/case-162-final-answer.json": "c2a02d65448d6f43abfad0a7f649d0dc537a93e89b96dc6c2a42842c70238555",
    "approval-gate/before/raw/case-450-review-answer.json": "c5853b7aa34c724faf610943b9cedfb2f1c7c70f1bb1c1c86d43c9e211ce2b8c",
    "approval-gate/before/raw/case-309-review-answer.json": "e4e386b478c7d76af8a32e59d9d153ccc269643828530c04536b588b0b399f2c",
    "approval-gate/before/raw/case-237-review-answer.json": "ed4fbc3fbb75bab9c21f19301532f2da601acd0f5798062c60c87f729ca129a5",
    "approval-gate/before/raw/case-162-review-answer.json": "ff5da663fe87503d7ef6f23dc705a05937786a6e176dc06d65028c91719a4969",
    "approval-gate/after/raw/case-162-final-answer.json": "7abd99818b1b570d892fe32b77569b88f6b26729393e2b81558de6fb5c47f112",
    "approval-gate/after/raw/case-162-review-answer.json": "3c3cadc19432e96c1994be5f1c49f829ba2fbe4fd2fb95e8b5a86a5057f0be24",
    "approval-gate/after/raw/case-237-review-answer.json": "d4b77340e1493aba36ec91300a7319f6479d6749f452d3f2f118fe1c94c57d92",
    "approval-gate/after/raw/case-309-review-answer.json": "8a4b9c2b5ad1ca9e280a3c32112f679a24e5cef9356dec7f0bc5be7be29e178b",
    "approval-gate/after/raw/case-373-review-answer.json": "bc72259620758e46f0c6c7a83ab55368955c09e3ba3c1c4049d4121007eb08b7",
    "approval-gate/after/raw/case-450-final-answer.json": "457ff14ac766a54b768566887b7b85725da253b2caf96c56ada92824ac7d7763",
    "approval-gate/after/raw/case-450-review-answer.json": "72a094b1ea86aae8c02785cb691509330ce7159c02e2f8945572d09bbf04c4dc",
    "approval-gate/after/raw/case-904-final-answer.json": "0462fa705ae4ccc15b3151b6fb3b34b8bc61170a916445a991bdc3d3bb7a0022",
    "approval-gate/after/raw/case-904-review-answer.json": "89f5f5011bac6971b8b86a5b136c262e13652943379cc050b57a744f2a84c30c"
}
INPUT_EXPECTED = {
    "approval-gate/inputs/case-162-draft.json": "1028c943d12d6abe2ba75183b37b4d6883e7b4090519a663b6796bfa593f5ccc",
    "approval-gate/inputs/case-237-draft.json": "562e864b217613dc3437685d8975b54ad1e95aa454e8cd969ba8c1997ec4ed4a",
    "approval-gate/inputs/case-309-draft.json": "562e864b217613dc3437685d8975b54ad1e95aa454e8cd969ba8c1997ec4ed4a",
    "approval-gate/inputs/case-373-draft.json": "562e864b217613dc3437685d8975b54ad1e95aa454e8cd969ba8c1997ec4ed4a",
    "approval-gate/inputs/case-450-draft.json": "5803dacbaaf3d17d96b8304931a3e0bbde4fae682068ea2e3eb71cc49a8ea4d7",
    "approval-gate/inputs/case-904-draft.json": "b782dfe168b9c275c06668281db8875d59cc579488e8ddc20618d92152b4f981"
}
OUTPUT_EXPECTED = {
    "approval-gate/outputs/case-162-final.json": "7abd99818b1b570d892fe32b77569b88f6b26729393e2b81558de6fb5c47f112",
    "approval-gate/outputs/case-237-final.json": "562e864b217613dc3437685d8975b54ad1e95aa454e8cd969ba8c1997ec4ed4a",
    "approval-gate/outputs/case-309-final.json": "562e864b217613dc3437685d8975b54ad1e95aa454e8cd969ba8c1997ec4ed4a",
    "approval-gate/outputs/case-373-final.json": "562e864b217613dc3437685d8975b54ad1e95aa454e8cd969ba8c1997ec4ed4a",
    "approval-gate/outputs/case-450-final.json": "457ff14ac766a54b768566887b7b85725da253b2caf96c56ada92824ac7d7763",
    "approval-gate/outputs/case-904-final.json": "0462fa705ae4ccc15b3151b6fb3b34b8bc61170a916445a991bdc3d3bb7a0022"
}
EXPECTED = {**MODEL_EXPECTED, **INPUT_EXPECTED, **OUTPUT_EXPECTED}


def check(root=ROOT):
    page=root/"ai-first/workshop/tournament";base=page/"approval-gate"
    for path,sha in EXPECTED.items():
        assert hashlib.sha256((page/path).read_bytes()).hexdigest()==sha,("Changed gate original",path)
    data=json.loads((base/"RESULTS.json").read_text())
    assert set(data)=={"model","effort","before_model_calls","after_model_calls","prepared_inputs","process_outputs","budget_mGBP","total_mGBP","order","cases"}
    assert data["model"]=="gpt-6.2-sol" and data["effort"]=="medium"
    assert data["before_model_calls"]==12 and data["after_model_calls"]==9 and data["prepared_inputs"]==data["process_outputs"]==6
    assert len(MODEL_EXPECTED)==21 and len(INPUT_EXPECTED)==len(OUTPUT_EXPECTED)==6
    assert sum(p.startswith("approval-gate/before/") for p in MODEL_EXPECTED)==12
    assert sum(p.startswith("approval-gate/after/") for p in MODEL_EXPECTED)==9
    assert [c["id"] for c in data["cases"]]==["case-237","case-309","case-373","case-904","case-450","case-162"]
    assert data["budget_mGBP"]==2808810 and data["total_mGBP"]==2808660
    assert [r["qty"] for r in data["order"]]==[388,962,0,782,436,530]
    controls=[];approves=0;revisions=0
    for c in data["cases"]:
        assert set(c)=={"id","title","decision","input","before_review","before_final","after_review","after_final","output","output_source","input_sha256","output_sha256"}
        assert "approval-gate/"+c["input"] in INPUT_EXPECTED and "approval-gate/"+c["output"] in OUTPUT_EXPECTED
        for key in ("before_review","before_final","after_review"):assert "approval-gate/"+c[key] in MODEL_EXPECTED
        raw=(base/c["input"]).read_bytes();draft=json.loads(raw);old=json.loads((base/c["before_final"]).read_text());review=json.loads((base/c["after_review"]).read_text());output=(base/c["output"]).read_bytes();final=json.loads(output)
        assert set(review)=={"decision","review"} and review["decision"]==c["decision"] and c["decision"] in {"approve","revise"}
        assert set(json.loads((base/c["before_review"]).read_text()))=={"review"}
        assert final["lines"]==old["lines"]==data["order"] and final["total_mGBP"]==old["total_mGBP"]==data["total_mGBP"]
        assert hashlib.sha256(raw).hexdigest()==c["input_sha256"] and hashlib.sha256(output).hexdigest()==c["output_sha256"]
        if c["decision"]=="approve":
            approves+=1;controls.append(raw)
            assert c["after_final"] is None and c["output_source"]==c["input"] and output==raw
            assert not (base/"after/raw"/(c["id"]+"-final-answer.json")).exists(),"Invented model final for approve"
            assert draft["lines"]==data["order"] and draft["total_mGBP"]==data["total_mGBP"]
            assert (base/c["before_final"]).read_bytes()!=raw and {k for k in set(old)|set(draft) if old.get(k)!=draft.get(k)}=={"evidence"}
        else:
            revisions+=1;assert "approval-gate/"+c["after_final"] in MODEL_EXPECTED
            assert c["output_source"]==c["after_final"] and output==(base/c["after_final"]).read_bytes()
            old_qty={r["sku"]:r["qty"] for r in draft["lines"]};new_qty={r["sku"]:r["qty"] for r in final["lines"]}
            delta={k:new_qty[k]-old_qty[k] for k in new_qty if new_qty[k]!=old_qty[k]}
            assert delta=={"case-904":{},"case-450":{"85099B":-1},"case-162":{"21212":1,"21977":-1}}[c["id"]]
            assert draft["total_mGBP"]=={"case-904":2808330,"case-450":2809830,"case-162":2808660}[c["id"]]
    assert approves==revisions==3 and len(set(controls))==1
    from render_tournament_gate import render
    html=(page/"index.html").read_text();block=re.search(r'<!-- gate:start -->\n?(.*?)<!-- gate:end -->',html,re.S)
    assert block and block[1].strip()==render(root).strip(),"Generated gate block drift"
    assert "Возвращён исходник; нового ответа исполнителя нет" in html and "проверена только unit-тестом" in html
    print("Gate: 12 baseline + 9 new model answers, 6 shared inputs, 6 process outputs; 3 approvals return exact input with no model final PASS")
