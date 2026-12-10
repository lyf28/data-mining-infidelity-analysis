# 期末報告簡報（草稿）

44 頁的簡報和講稿草稿，用 [open-slide](https://github.com/open-slide/open-slide) 製作。正文 40 頁約 26 分鐘；時間不夠時，跳過標「可略過」的第 5、11、17、20、24、26 頁約 22 分鐘。第 41–44 頁是附錄，問答時使用。

- 每頁左上角標出用到的技巧和參數，左下角標出數字的出處檔案。
- 結果都寫成數字（lift、信賴區間、q 值、人數），不用「成立／不成立」這類判定字眼。
- 表格、圖表和內文的數字都從 `results/` 產生的資料檔讀取。少數標題裡的數量（例如 73 條規則、1969 年 601 人）和講稿是手寫的，分析改了要自己核對。

## 直接使用

| 檔案 | 用途 |
| --- | --- |
| [exports/final-presentation-draft.pdf](exports/final-presentation-draft.pdf) | 最穩定的版本，字型和畫面跟瀏覽器裡一樣，任何電腦都能開。 |
| [exports/final-presentation-draft.pptx](exports/final-presentation-draft.pptx) | 可以用 PowerPoint 修改：文字和表格都能編輯，講稿在備忘稿。 |
| [exports/speaker-script.zh-TW.md](exports/speaker-script.zh-TW.md) | 講稿草稿：每頁要講的內容和預估時間。 |

- PPTX 裡的字型換成 Windows 內建的字型：內文微軟正黑體，標題新細明體（英數字 Cambria），數字和規則 Consolas。所以版面和 PDF 會有一點差異。
- PPTX 裡的圖表是圖片，不能直接改。要改圖表，請改 `index.tsx` 再重新匯出。
- 封面和第 40 頁（分工）還沒有組員姓名，請自行補上。

## 頁面與數字來源

| 頁 | 段落 | 內容 | 主要出處 |
| --- | --- | --- | --- |
| 1–3 | 開場 | 封面、五個問題的答案、用到的技巧 | `results/final/`、`results/models/`、`results/clustering/` |
| 4–8 | §1 資料與前處理 | 三份問卷、轉成交易、缺漏、單一條件、探索組與驗證組的切分 | `results/final/survey_overview.csv`、`factors_by_sex.csv`、`data/splits/gss_holdout_split.csv` |
| 9–15 | §2 關聯規則（C） | support／confidence／lift、Apriori 與 FP-Growth、Subgroup Discovery、篩選過程、風險與保護規則、性別的比較基準 | `results/final/rule_metrics.csv`、`c_rules_within_sex.csv`、`results/overall_patterns/report.md` |
| 16–20 | §3 男女分開的規則（E） | 分性別 Apriori、9,716 條候選的 volcano plot、對比集、19 條規則的重測、交互作用 | `results/rules_by_sex/`、`results/interactions/` |
| 21–27 | §4 驗證（D） | 驗證設計、73 條規則的重測結果、規則縮水、失敗的規則、決策樹、只看沒離過婚的人 | `results/final/check_summary.csv`、`rule_metrics.csv`、`results/validation/full/` |
| 28–33 | §5 舊問卷與分群 | 1969、1974 年問卷重測、結婚年數、Mantel-Haenszel 調整、K-Modes、分群結果與檢查 | `results/validation/external/`、`results/clustering/`、`results/clustering_checks/` |
| 34–35 | §6 多變量模型 | 邏輯斯迴歸的勝算比、四種分類器的 AUC | `results/models/` |
| 36–40 | §7 結論 | 各方法的數字對照、七個發現、限制、倫理、分工與重現 | [README.md](../README.md) |
| 41–44 | 附錄 | C 的 47 條規則、E 的 19 條規則、所有演算法與參數 | `results/final/rule_metrics.csv`、`results/rules_by_sex/selected_rules.csv`、`docs/` |

## 在瀏覽器播放或修改

需要 Node.js 22（或 20.19 以上）：

```text
cd presentation
npm install
npm run dev
```

打開終端機顯示的網址，選「哪些條件和外遇有關？」。

- 按 `f` 全螢幕播放，按 `p` 開主講人檢視（講稿和計時器）。播放時 `←` `→` 換頁、`o` 總覽、`b` 黑屏、`h` 列出所有快捷鍵。
- 每一頁都寫在 [slides/dm-final-findings/index.tsx](slides/dm-final-findings/index.tsx)。講稿在檔案最後的 `notes`，每段開頭的〔約 N 秒〕是預估時間，標（可略過）的頁可以跳過。
- 改了講稿後執行 `npm run notes`，重新產生 `exports/speaker-script.zh-TW.md`。

## 分析結果更新之後

1. 在 repo 根目錄重跑 `python scripts/final_report.py` 和 `python scripts/presentation_data.py`。後者重新產生 `slides/dm-final-findings/assets/` 裡的 `data.json`（所有表格和圖表）和 `e_candidates.json`（E 的 9,716 條候選規則）。
2. 投影片上出現了新的中文字時，執行 `npm run fonts`（需要 Python 3.9 以上和 `pip install fonttools brotli`）。
   - 簡報用三個 Google Fonts 的字型：標題 Noto Serif TC、內文 Noto Sans TC、數字和規則 JetBrains Mono。
   - 完整字型每個 12–17 MB，所以 `scripts/subset_fonts.py` 只留下投影片用到的字，放在 `slides/dm-final-findings/assets/fonts/`（三個檔共約 600 KB，換電腦開也是同樣的字型）。
   - 字型採用 SIL Open Font License 1.1，授權檔放在同一個資料夾。
3. 核對講稿裡的數字，再執行 `npm run notes`。
4. 重新匯出：右上角的下載圖示 → Export as PDF 或 Export as PPTX。PDF 請用 Chrome 或 Edge 匯出（Safari 不支援）。PPTX 下載後，換成 PowerPoint 的字型再覆蓋 `exports/` 裡的檔案：

```text
python scripts/pptx_fonts.py <下載的 .pptx> exports/final-presentation-draft.pptx
```
