# liquidity-market-analysis

流動性與市場分析模型主幹。這個 monorepo 會逐步收納多個市場流動性、價格動能與資金面分析子模型。

## 目前子模型

第一個子模型是 `modules/tw_margin_growth_chart`，用來追蹤台股加權指數與融資餘額的變化率，並輸出市場流動性圖表。

正式主圖定義：

- 灰線 = 融資變化率，預設 52 週變化率
- 藍線 = 指數季增率，13 週變化率
- 橘線 = 指數年增率，52 週變化率

第一版不包含：

- signal
- z-score
- percentile
- autocorrelation
- market regime

目前第一版只處理資料抓取、三條線計算與圖表輸出。

第二個子模型是 `modules/oil_rate_inflation_pressure`，用來建立「原油 + 利率 + 通膨壓力」的 weekly baseline。

模型 thesis：

- 利率是錢的價格。
- 原油是生產與運輸的底層成本。
- 油價比 CPI 更即時，因為油價每日交易，CPI 是月頻且滯後。
- 判斷原油先看三件事：
  1. 油價是在反映需求還是供給。
  2. 曲線是 backwardation 還是 contango。
  3. 油價與利率是共振還是拉扯。

資料來源分工：

- EIA 負責原油與能源 physical data。
- BLS 負責 CPI 與通膨細項。
- FRED 負責利率、實質利率、breakeven、美元。

第二模型 v2 futures curve prototype：

- 期貨曲線比新聞更重要。
- M1-M2 是短期緊缺 / 寬鬆的前瞻觀察。
- backwardation = 現貨緊。
- contango = 現貨寬 / carry trade 有利。
- EIA futures data 僅作 historical prototype；EIA futures prices after 2024-04-05 may not be available。
- current production-grade data source TODO: CME DataMine for WTI、ICE Data Services for Brent、broker API / vendor API。

第二模型第一版尚未完整包含，列為 v2 TODO：

- futures curve
- M1-M2 timespread
- crack spread
- freight / VLCC
- OSP
- DUC
- Baker Hughes rig count
- OPEC export tracking

## 快速執行

台股融資週頻基準圖：

```bash
python modules/tw_margin_growth_chart/main.py --start 2012-01-01 --freq weekly --margin-window-weeks 52 --ymin -80 --ymax 180 --smooth-weeks 1
```

原油、利率與通膨壓力週頻基準圖：

```bash
python modules/oil_rate_inflation_pressure/main.py --start 2010-01-01 --freq weekly --oil-ymin -100 --oil-ymax 200 --macro-ymin -2 --macro-ymax 12
```

輸出檔案：

- `modules/tw_margin_growth_chart/output/tw_margin_growth_weekly_data.csv`
- `modules/tw_margin_growth_chart/output/tw_margin_growth_chart.png`
- `modules/oil_rate_inflation_pressure/output/oil_rate_inflation_weekly_data.csv`
- `modules/oil_rate_inflation_pressure/output/oil_rate_inflation_pressure_chart.png`

## 安裝依賴

```bash
python -m pip install -r requirements.txt
```
