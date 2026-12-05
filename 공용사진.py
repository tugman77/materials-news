"""공용 이미지검색 연결 (2026-12-05, Claude 작성).

~/My World/00_운영/공용도구/이미지검색 의 `node 검색.mjs --json` 을 불러 기사 대표 사진을 찾는다.
검색 순서는 검색라인/<사이트>.json, 판정은 공용 도구가 두 번(둘 다 YES) 한다. 사이트 간 중복도 공용 도구가 막는다.

find() 반환:
  None                 — 공용 검색 꺼짐(SHARED_IMAGE_SEARCH=0) 또는 공용 폴더 없음(맥 밖) → 예전 경로
  {"ok": True, ...}    — img_path 에 JPEG 저장, 출처 캡션은 CAPTIONS[img_path]
  {"ok": False, ...}   — 맞는 사진 없음(빈자리) 또는 판정 불가(보류) → 사진 칸 비움(AI 도식만 시도)
검사 안 된 사진(큐레이션 풀·picsum·판정 실패 사진)으로는 절대 되돌아가지 않는다.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile

CAPTION_PREFIX = "[자료사진] 사진: "
CAPTIONS: dict = {}   # os.path.normpath(img_path) → 출처 캡션
_HERE = os.path.dirname(os.path.abspath(__file__))
_SITE = {"소재타임스": "sojaetimes", "시그널코리아": "signalkorea"}.get(os.path.basename(_HERE), "news-template")
_KOREA = re.compile(r"한국|국내|삼성|SK|LG|현대|포스코|K-|서울|정부|산업부|대한민국")


def _root() -> str | None:
    d = _HERE
    while True:
        if os.path.exists(os.path.join(d, ".myworld-root")):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            return None
        d = parent


def _tool() -> str | None:
    if os.environ.get("SHARED_IMAGE_SEARCH") == "0":
        return None
    root = _root()
    f = root and os.path.join(root, "00_운영", "공용도구", "이미지검색", "검색.mjs")
    return f if f and os.path.exists(f) else None


def _node() -> str | None:
    for c in (shutil.which("node"), os.path.expanduser("~/.nvm/versions/node/v24.18.0/bin/node"),
              "/opt/homebrew/bin/node", "/usr/local/bin/node"):
        if c and os.path.exists(c):
            return c
    return None


def caption_for(img_path) -> str | None:
    return CAPTIONS.get(os.path.normpath(img_path or ""))


def find(title: str, keyword: str, img_path: str, ko: str = "") -> dict | None:
    tool = _tool()
    if not tool:
        return None
    CAPTIONS.pop(os.path.normpath(img_path), None)
    node = _node()
    if not node:
        print("   → 공용 이미지검색: node 없음 — 사진 칸 비움")
        return {"ok": False, "상태": "보류"}
    with tempfile.TemporaryDirectory(prefix="shared-photo-news-") as tmp:
        args = [node, tool, "--사이트", _SITE, "--대상", (title or keyword)[:300], "--en", keyword or title,
                "--언어", "ko", "--저장폴더", tmp, "--json"]
        if ko:
            args += ["--ko", ko]
        if _KOREA.search(f"{title} {keyword}"):
            args.append("--한국대상")
        try:
            p = subprocess.run(args, capture_output=True, text=True, timeout=900, cwd=os.path.dirname(tool))
            r = json.loads((p.stdout or "").strip().splitlines()[-1])
        except Exception as e:  # noqa: BLE001 — 어떤 실패든 칸 비움
            print(f"   → 공용 이미지검색 실패({type(e).__name__}) — 사진 칸 비움")
            return {"ok": False, "상태": "보류"}
        state = r.get("상태")
        if state not in ("사진", "AI"):
            why = "판정 불가" if state == "보류" else "맞는 사진 없음"
            print(f"   → 공용 이미지검색: {state}({why}) — 사진 칸 비움")
            return {"ok": False, "상태": state}
        # 결과 다시 확인: 마지막 판정이 YES 두 번·같은 출처, 파일이 임시 폴더 안의 JPEG
        last = (r.get("판정기록") or [{}])[-1]
        f = r.get("파일경로") or ""
        real = os.path.realpath(f) if f else ""
        ok = (last.get("판정") == ["YES", "YES"] and last.get("출처") == r.get("출처")
              and real.startswith(os.path.realpath(tmp) + os.sep) and os.path.isfile(real)
              and r.get("라이선스") and (r.get("AI여부") or r.get("원본주소")))
        if ok:
            with open(real, "rb") as fh:
                data = fh.read()
            ok = data[:2] == b"\xff\xd8"
        if not ok:
            print("   → 공용 이미지검색: 결과 확인 실패 — 사진 칸 비움")
            return {"ok": False, "상태": "보류"}
        with open(img_path, "wb") as fh:
            fh.write(data)
    if r.get("AI여부"):
        cap = "[AI 생성 이미지] 기사 내용을 설명하는 그림이며 실제 사진이 아닙니다."
    else:
        who = " / ".join(x for x in (r.get("작가"), r.get("출처")) if x)
        cap = f"{CAPTION_PREFIX}{who} · {r.get('라이선스')}"
    CAPTIONS[os.path.normpath(img_path)] = cap
    print(f"   → 공용 이미지검색: {r.get('출처')} 채택 ({r.get('라이선스')})")
    return {"ok": True, "상태": state, "ai": bool(r.get("AI여부")), "bytes": data}
