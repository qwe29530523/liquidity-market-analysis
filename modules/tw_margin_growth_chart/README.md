# tw_margin_growth_chart

追蹤台股加權指數年增率、季增率，以及融資餘額變化率，並輸出市場流動性圖表。

正式圖使用 weekly model。原始資料仍抓日資料，接著用週五為週結束日轉成週頻資料；如果週五沒有交易，該週會取最後一筆有效交易資料。

## 指標

```text
df_weekly = df_daily.resample("W-FRI", on="date").last()

index_yoy = (weekly_taiex_close / weekly_taiex_close.shift(52) - 1) * 100
index_qoq = (weekly_taiex_close / weekly_taiex_close.shift(13) - 1) * 100
margin_roc_13w = (weekly_margin_balance / weekly_margin_balance.shift(13) - 1) * 100
margin_roc_26w = (weekly_margin_balance / weekly_margin_balance.shift(26) - 1) * 100
margin_roc_52w = (weekly_margin_balance / weekly_margin_balance.shift(52) - 1) * 100
margin_roc = margin_roc_52w
```

## 圖表

- 灰線：Margin ROC / 融資變化率，預設 52 週變化率
- 藍線：Index QoQ / 指數季增率，13 週變化率
- 橘線：Index YoY / 指數年增率，52 週變化率

第一版不包含 signal、z-score、percentile rank、autocorrelation 或 normalize，只輸出原始週頻變化率線圖。

## CLI

```bash
python modules/tw_margin_growth_chart/main.py --start 2012-01-01 --freq weekly --margin-window-weeks 52 --ymin -80 --ymax 180 --smooth-weeks 1
```

參數：

- `--start`: 資料起始日，預設 `2012-01-01`
- `--freq`: 頻率，預設 `weekly`。正式圖使用 weekly。
- `--margin-window-weeks`: 正式灰線的融資變化率窗口，可用 `13`、`26`、`52`，預設 `52`。
- `--ymin`: y 軸下限，預設 `-80`
- `--ymax`: y 軸上限，預設 `180`
- `--smooth-weeks`: rolling mean 週數，預設 `1`。大於 `1` 時才平滑三條週頻線。

## 輸出

- `output/tw_margin_growth_weekly_data.csv`
- `output/tw_margin_growth_chart.png`
