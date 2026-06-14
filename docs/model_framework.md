# Model Framework

本 repo 是流動性與市場分析模型主幹。每個子模型應維持獨立目錄，包含自己的資料抓取、計算、輸出與說明文件。

## 第一版範圍

目前只建立 `tw_margin_growth_chart`：

- 抓取 TAIEX 加權指數收盤價
- 抓取台股融資餘額
- 合併成日資料
- 計算指數年增率、指數季增率、融資變化率
- 輸出 CSV 與 PNG 圖表

第一版不包含 signal、z-score、percentile rank、autocorrelation、daily summary、market regime、data quality report 或 GitHub Actions。

## 子模型原則

- 每個子模型放在 `modules/<model_name>`。
- 每個子模型保留清楚的 CLI 入口。
- 輸出資料與圖表放在該子模型的 `output` 目錄。
- 指標計算應保留原始單位與明確公式，不在第一層輸出混入額外標準化訊號。
