# 香川大学 呼吸器・乳腺内分泌外科 ホームページ

Hugo で作り、`docs/` に書き出して GitHub Pages（master ブランチの docs）で公開している。

- ビルド: Hugo 0.164.0 extended で `hugo` を実行すると `docs/` が更新される。`docs/` もコミットする。
- サイトは `/kagawa-u-dainigeka/` 配下にある。テンプレートのリンクは `{{ "research/" | relURL }}` のように先頭のスラッシュなしで書く（`"/"` から始めると配下のパスが付かず、リンク切れになる）。

## NEWS に論文を載せるときのルール

- 対象: **医局員が筆頭著者**の英文論文で、DOI があるもの。共著のみの論文は載せない。
- 日付: 論文の掲載日（オンライン公開日）。
- 本文: 「わかったこと」を、患者さんや学生にも分かる日本語で 1〜2 行。専門用語には一言説明を添える。
- 形式: `content/news/paper-scirep-202609.md` にならう（タイトル「○○医師の論文が △△ に掲載されました」、わかったこと、英文の書誌、DOI リンク）。
- 業績集（`layouts/research/achievements.html` の `achievements` 配列）にも DOI 付きで追加・更新する。

## 論文アラート

`.github/workflows/paper-alert.yml` が毎月1日に PubMed を検索し、新しい論文があると `paper-alert` ラベルの Issue を作る。
Issue を渡されたら、医局員本人の論文か確かめ、要旨から上のルールで記事を書いて公開し、Issue を閉じる。
検索する医局員の名前は `.github/paper-alert.json` にある。
