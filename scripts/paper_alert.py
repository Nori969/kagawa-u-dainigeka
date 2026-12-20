#!/usr/bin/env python3
"""医局員が筆頭著者の新しい英文論文を PubMed で探し、見つかったら GitHub Issue を作る。

GitHub Actions（.github/workflows/paper-alert.yml）から月1回実行する。
すでに NEWS に載っている論文（DOI か PMID が content/news/ にあるもの）と、
以前にアラートを出した論文（paper-alert ラベルの Issue にある PMID）は飛ばす。

  python3 scripts/paper_alert.py            # 検索して Issue を作る
  python3 scripts/paper_alert.py --dry-run  # Issue は作らず、見つかった論文を表示する
"""
import json, os, pathlib, re, subprocess, sys, time, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / ".github/paper-alert.json").read_text(encoding="utf-8"))
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
DRY = "--dry-run" in sys.argv


def eutils(tool, **params):
    params.setdefault("db", "pubmed")
    params["tool"] = "kagawa-u-dainigeka-paper-alert"
    url = EUTILS + tool + ".fcgi?" + urllib.parse.urlencode(params)
    for i in range(3):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read().decode("utf-8")
        except Exception:
            if i == 2:
                raise
            time.sleep(5)


def build_query():
    names = " OR ".join(f'"{a}"[1au]' for a in CFG["authors"])
    return (f'({names}) AND "{CFG["affiliation"]}"[ad] AND english[la] '
            f'AND ("{CFG["since"]}"[edat] : "3000"[edat])')


def search():
    res = json.loads(eutils("esearch", term=build_query(), retmax=200, retmode="json"))
    ids = res["esearchresult"]["idlist"]
    if not ids:
        return []
    time.sleep(0.4)
    summ = json.loads(eutils("esummary", id=",".join(ids), retmode="json"))["result"]
    papers = []
    for pmid in ids:
        s = summ.get(pmid)
        if not s:
            continue
        doi = next((a["value"] for a in s.get("articleids", []) if a.get("idtype") == "doi"), "")
        papers.append({
            "pmid": pmid,
            "title": s.get("title", "").rstrip("."),
            "journal": s.get("fulljournalname") or s.get("source", ""),
            "pubdate": s.get("epubdate") or s.get("pubdate", ""),
            "authors": [a["name"] for a in s.get("authors", [])],
            "doi": doi,
        })
    return papers


def abstract(pmid):
    time.sleep(0.4)  # NCBI の上限（毎秒3回）を守る
    return eutils("efetch", id=pmid, rettype="abstract", retmode="text").strip()


def already_on_site():
    text = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "content/news").glob("*.md"))
    return text.lower()


def already_alerted():
    out = subprocess.run(
        ["gh", "issue", "list", "--label", CFG["label"], "--state", "all",
         "--limit", "500", "--json", "body"],
        capture_output=True, text=True, check=True).stdout
    return set(re.findall(r"PMID: (\d+)", " ".join(i["body"] for i in json.loads(out))))


def issue_body(p, abs_text):
    doi_line = f"https://doi.org/{p['doi']}" if p["doi"] else "（まだDOIなし）"
    return f"""医局員が筆頭著者の新しい英文論文が PubMed で見つかりました。

- **タイトル**: {p['title']}
- **雑誌**: {p['journal']}
- **掲載日**: {p['pubdate']}
- **著者**: {', '.join(p['authors'])}
- **DOI**: {doi_line}
- **PubMed**: https://pubmed.ncbi.nlm.nih.gov/{p['pmid']}/
- PMID: {p['pmid']}

### 次にすること
1. 当科の医局員の論文か確かめる（同姓の別人のことがある）。別人ならこの Issue を閉じる。
2. この Issue のリンクを Claude に渡し、「NEWSと業績集に載せて公開して」と頼む。
3. 公開できたらこの Issue を閉じる。

<details><summary>要旨（PubMed）</summary>

```
{abs_text}
```
</details>
"""


def main():
    papers = search()
    site = already_on_site()
    seen = set() if DRY else already_alerted()
    new = [p for p in papers
           if p["pmid"] not in seen
           and f"pmid: {p['pmid']}" not in site
           and not (p["doi"] and p["doi"].lower() in site)]
    print(f"PubMed で {len(papers)} 件、うち新しいもの {len(new)} 件")
    for p in new:
        title = f"新しい論文: {p['authors'][0] if p['authors'] else ''} — {p['journal']}"
        body = issue_body(p, abstract(p["pmid"]))
        if DRY:
            print("----", title, "\n", body[:600])
            continue
        subprocess.run(["gh", "issue", "create", "--title", title, "--body", body,
                        "--label", CFG["label"]], check=True)


if __name__ == "__main__":
    main()
