# 期末報告簡報（草稿）

18 頁、約 16 分鐘的簡報和講稿草稿，內容取自 [README.zh-TW.md](../README.zh-TW.md) 和 `results/` 的分析結果，用 [open-slide](https://github.com/open-slide/open-slide) 製作。

## 直接使用

| 檔案 | 用途 |
| --- | --- |
| [exports/final-presentation-draft.pdf](exports/final-presentation-draft.pdf) | 最穩定的版本，任何電腦都能開。 |
| [exports/final-presentation-draft.pptx](exports/final-presentation-draft.pptx) | 可以用 PowerPoint 修改：文字和圖形都能編輯，講稿在備忘稿。 |
| [exports/speaker-script.zh-TW.md](exports/speaker-script.zh-TW.md) | 講稿草稿：每頁要講的內容和預估時間。 |

- PPTX 的字型是微軟正黑體。圖表是用方塊和線條拼成的，改數字時要一起調整長度。
- 時間不夠時，可以跳過第 8 頁（結婚年數）和第 12 頁（婚姻類型）。
- 封面還沒有組員姓名，也沒有分工頁，請自行補上。

## 在瀏覽器播放或修改

需要 Node.js 22（或 20.19 以上）：

```text
cd presentation
npm install
npm run dev
```

打開終端機顯示的網址，選「哪些條件和外遇有關？」。

- 按 `f` 全螢幕播放，按 `p` 開主講人檢視（講稿和計時器）。播放時 `←` `→` 換頁、`o` 總覽、`b` 黑屏、`h` 列出所有快捷鍵。
- 每一頁都寫在 [slides/dm-final-findings/index.tsx](slides/dm-final-findings/index.tsx)。講稿在檔案最後的 `notes`，每段開頭的〔約 N 秒〕是預估時間。
- 改了講稿後執行 `npm run notes`，重新產生 `exports/speaker-script.zh-TW.md`。
- 改了投影片後要重新匯出：右上角的下載圖示 → Export as PDF 或 Export as PPTX，再覆蓋 `exports/` 裡的檔案。PDF 請用 Chrome 或 Edge 匯出（Safari 不支援）。PPTX 會使用匯出那台電腦上第一個可用的字型。

## 數字來源

| 頁 | 內容 | 出處 |
| --- | --- | --- |
| 2–3 | 三個數字、研究問題 | README.zh-TW.md 的重點摘要、研究問題 |
| 4 | 三份問卷 | `results/final/survey_overview.csv` |
| 6 | 單一條件 | 結果第 1 節、`results/final/factors_by_sex.csv` |
| 7–8 | 四個常見說法、結婚年數 | 結果第 2 節、[external validation](../docs/external_validation.md) |
| 9–10 | 外遇比例最高、最低的組合 | 結果第 3 節、`results/final/top_rules.csv` |
| 11 | 兩性差異 | 結果第 4 節 |
| 12 | 婚姻類型 | 結果第 5 節 |
| 13–14 | 多變量模型 | 結果第 7 節、`results/models/` |
| 15 | 驗證總覽 | 結果第 6 節、`results/final/verdict_summary.csv` |
| 16–17 | 一致的結論、限制與倫理 | 跨方法一致的結論、限制、倫理 |

分析結果更新後，這些頁面的數字不會自動更新，要手動修改。
