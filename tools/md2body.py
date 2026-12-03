"""노션 아카이브 본문(노션 마크다운) → build_page.py용 post body(HTML) 변환. 재발행함을 노션에서 다시 만들 때 쓴다.

사용: python3 tools/md2body.py spec.json out_posts.json
spec.json = {"brand":"경제콩|멘토콩","date":"YYYY-MM-DD","sha":"<HEAD SHA>",
             "posts":[{"md":"md 파일 경로","title":"...","type":"...","category":"...","keyword":"...","slot":"아침|저녁"}]}
md 파일 = 노션 페이지 content 그대로(맨 위 태그 줄 → --- → 본문). 이미지 주소는 raw 주소든 저장소 상대경로든 됨.
글 끝 독자 질문: '같이 보면 좋은 글' 소제목 뒤에서 '?'로 끝나는 마지막 문단을 class='ask'로 만든다.
"""
import json, re, sys, html

COLORS = {"yellow_bg": "hl", "green_bg": "hl-g", "blue_bg": "hl-b", "pink_bg": "hl-p", "red": "red", "blue": "blue"}
RAW = re.compile(r"https://raw\.githubusercontent\.com/AXIOMedu/kong-blog-images/[0-9a-f]+/")


def inline(s):
    s = s.replace("\\~", "~").replace("\\[", "[").replace("\\]", "]").replace("\\*", "*")
    s = re.sub(r'<span color="([a-z_]+)">', lambda m: f"<span class='{COLORS.get(m.group(1), 'hl')}'>", s)
    s = re.sub(r"\[([^\]]+)\]\(<?([^)>]+)>?\)", lambda m: f"<a href='{m.group(2)}'>{m.group(1)}</a>", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    return s


def text(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def convert(md):
    tags, _, body = md.partition("\n---\n")
    tags = re.sub(r"^네이버 태그:\s*", "", tags.strip())
    out = []  # (kind, html)
    for block in re.split(r"\n\s*\n", body.strip()):
        block = block.strip()
        if not block or block == "---" or block.startswith("포맷:"):
            continue
        if block.startswith("### "):
            out.append(("h3", f"<h3>{inline(block[4:].strip())}</h3>"))
            continue
        for line in re.split(r"<br\s*/?>|\n", block):
            line = line.strip()
            if not line or line.startswith("포맷:"):
                continue
            m = re.fullmatch(r"!\[[^\]]*\]\(([^)]+)\)", line)
            if m:
                out.append(("img", f"<img src='{RAW.sub('', m.group(1))}'>"))
            else:
                out.append(("p", f"<p>{inline(line)}</p>"))
    # 독자 질문 표시
    start = next((i for i, (k, h) in enumerate(out) if k == "h3" and "같이 보면" in h), None)
    if start is not None:
        end = next((i for i in range(start + 1, len(out)) if out[i][0] == "h3"), len(out))
        cand = [i for i in range(start + 1, end) if out[i][0] == "p" and text(out[i][1]).endswith("?")]
        if cand:
            i = cand[-1]
            out[i] = ("p", "<p class='ask'>" + re.sub(r"</?b>", "", out[i][1][3:-4]) + "</p>")
    return tags, "".join(h for _, h in out)


if __name__ == "__main__":
    spec = json.load(open(sys.argv[1]))
    posts = []
    for p in spec["posts"]:
        tags, body = convert(open(p.pop("md"), encoding="utf-8").read())
        posts.append({**p, "tags": tags, "body": body})
    json.dump({"brand": spec["brand"], "date": spec["date"], "sha": spec["sha"], "posts": posts},
              open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(posts), "posts")
