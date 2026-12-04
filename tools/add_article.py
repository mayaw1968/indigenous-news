#!/usr/bin/env python3
"""把一篇評論插入 index.html。用法：python3 tools/add_article.py article.json [index.html]

article.json 欄位：
  slug        "YYYY-MM-DD"
  title       標題（不可含半形雙引號）
  sub         副標（可省略）
  regions     ["紐西蘭","澳洲","台灣","美國","加拿大"] 中實際涵蓋者
  body_html   評論本文 HTML：從第一個 <h2> 起，到 <h3>資料來源</h3> 的 <ul> 止
  script_html 播報稿 HTML：從 <h2>【開場｜…】</h2> 起，到結語止（不含播報備註）
  script_notes 播報備註 <li> 內容的字串陣列（可省略）
  script_html 可省略（沒有播報稿時不顯示該區塊）
  imported    true 表示內容轉自既有原稿（Markdown 轉 HTML），不強制資料來源附連結
主題依星期自動決定；篇數與「最後更新」自動更新；依日期新到舊插入。
"""
import sys, re, json, html, datetime

TH = {"lang": "語言與文化復振", "land": "土地、領域與環境", "edu": "教育與知識主權",
      "just": "健康、司法與社會正義", "poli": "政治自治與法律權利",
      "econ": "經濟發展與永續生計", "media": "媒體、藝術與全球連結"}
BY_WD = ["lang", "land", "edu", "just", "poli", "econ", "media"]  # 週一至週日
WD_ZH = "一二三四五六日"

def text(h): return re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", h))

def main():
    a = json.load(open(sys.argv[1], encoding="utf-8"))
    path = sys.argv[2] if len(sys.argv) > 2 else "index.html"
    s = open(path, encoding="utf-8").read()
    slug = a["slug"]; d = datetime.date.fromisoformat(slug)
    theme = BY_WD[d.weekday()]; tn = TH[theme]; wd = WD_ZH[d.weekday()]
    title = a["title"]; assert '"' not in title
    regions = a["regions"]; assert len(regions) >= 3, "至少三地"
    body, script = a["body_html"], a.get("script_html", "")
    if not a.get("imported"):  # 匯入既有原稿時不強制檢查
        assert "<h3>資料來源</h3>" in body and "href=" in body.split("<h3>資料來源</h3>")[1], "資料來源須附連結"
    assert f"data-slug='{slug}'" not in s, "該日期已存在"
    date_zh = f"{d.year}年{d.month}月{d.day}日（星期{wd}）"
    spoken = len(text(re.sub(r"<h2>.*?</h2>", "", script)))
    mins = max(1, round(spoken / 250))
    head = f"<p><strong>全球原住民族新聞評論｜{date_zh}</strong><br />\n<strong>今日主題：{tn}</strong></p>\n<hr />\n"
    notes = "".join(f"<li>{n}</li>" for n in a.get("script_notes", []))
    shead = (f"<p><strong>播出日期：{date_zh}</strong><br />\n<strong>主題：{tn}</strong><br />\n"
             f"<strong>預估播報時間：約{mins}分鐘（全文約{spoken:,}字，語速每分鐘250字）</strong></p>\n<hr />\n")
    stail = (f"\n<hr />\n<h3>播報備註</h3>\n<ul>\n<li>全文約 {spoken:,} 字，以每分鐘 250 字之新聞播報語速估算，約 {mins} 分鐘。</li>"
             f"<li>粗體處為建議加重語氣之處。</li>{notes}\n</ul>")
    m = re.search(r"<p>(.*?)</p>", body, re.S)
    summ = text(m.group(1)) if m else ""
    summ = re.sub(r"<[^>]+>", "", m.group(1)).strip()[:90] + "…"
    search = f"{title} {a.get('sub','')} {summ} {tn} {' '.join(regions)} {slug}".lower()
    e = lambda t: html.escape(t, quote=True)
    tags = "".join(f"<span class='tag'>{r}</span>" for r in regions)
    art = (f"<article data-slug='{slug}' data-theme='{theme}' data-ym='{slug[:7]}' data-title=\"{e(title)}\" "
           f"data-sum=\"{e(summ)}\" data-sub=\"{e(a.get('sub',''))}\" data-wd='{wd}' data-regions=\"{'，'.join(regions)}\" "
           f"data-search=\"{e(search)}\"><div class='kicker'>{tn}</div><h1>{title}</h1>"
           f"<div class='byline meta'><time>{date_zh}</time><span class='tag th'>{tn}</span>{tags}</div>"
           f"<div class='body'>{head}{body}</div>"
           + (f"<details class='script'><summary>📻 當日主播播報稿（約 {mins} 分鐘）</summary>"
              f"<div class='inner body'>{shead}{script}{stail}</div></details>" if script else "") +
           f"<div class='navlinks'><a href='#/' class='back'>← 回總覽</a><span></span></div></article>")
    # 依日期新到舊找插入點
    pos = None
    for mm in re.finditer(r"<article data-slug='(\d{4}-\d{2}-\d{2})'", s):
        if mm.group(1) < slug: pos = mm.start(); break
    if pos is None:
        pos = s.rindex("</article>") + len("</article>")
    s = s[:pos] + art + s[pos:]
    slugs = re.findall(r"<article data-slug='(\d{4}-\d{2}-\d{2})'", s)
    assert slugs == sorted(slugs, reverse=True), "排序錯誤"
    s, c1 = re.subn(r"每日綜整・\d+ 篇", f"每日綜整・{len(slugs)} 篇", s)
    s, c2 = re.subn(r"最後更新：\d{4}-\d{2}-\d{2}", f"最後更新：{max(slugs)}", s)
    assert c1 == 1 and c2 == 1
    open(path, "w", encoding="utf-8").write(s)
    print(f"OK {slug} {theme} 共 {len(slugs)} 篇；本文 {len(text(body))} 字，播報 {spoken} 字")

if __name__ == "__main__":
    main()
