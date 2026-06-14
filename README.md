# liquidity-market-analysis

流動性與市場分析模型主幹。這個 monorepo 會逐步收納多個市場流動性、價格動能與資金面分析子模型。

## 目前子模型

第一個子模型是 `modules/tw_margin_growth_chart`，用來追蹤台股加權指數與融資餘額的變化率，並輸出市場流動性圖表。

圖表線條定義：

- 灰線 = 融資變化率
- 藍線 = 指數季增率
- 橘線 = 指數年增率

目前第一版不包含 signal，只處理資料抓取、三條線計算與圖表輸出。

## 快速執行

```bash
python modules/tw_margin_growth_chart/main.py --start 2012-01-01 --ymin -100 --ymax 350 --smooth-days 1
```

輸出檔案：

- `modules/tw_margin_growth_chart/output/tw_margin_growth_data.csv`
- `modules/tw_margin_growth_chart/output/tw_margin_growth_chart.png`

## 安裝依賴

```bash
python -m pip install -r requirements.txt
```
