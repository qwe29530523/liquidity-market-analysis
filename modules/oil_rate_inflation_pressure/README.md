# oil_rate_inflation_pressure

原油 + 利率 + 通膨壓力模型。第一版建立資料與圖表 baseline，不做 trading signal，也不做投資建議。

## Thesis

- 利率是錢的價格。
- 原油是生產與運輸的底層成本。
- 油價比 CPI 更即時，因為油價每日交易，CPI 是月頻且滯後。
- 判斷原油先看三件事：
  1. 油價是在反映需求還是供給。
  2. 曲線是 backwardation 還是 contango。
  3. 油價與利率是共振還是拉扯。

## 資料來源

- EIA 負責原油與能源 physical data。
- BLS 負責 CPI 與通膨細項。
- FRED 負責利率、實質利率、breakeven、美元。

API key 透過 `.env` 載入：

```text
EIA_API_KEY=
BLS_API_KEY=
FRED_API_KEY=
```

API key 不存在時，程式會 warning，對可 fallback 的資料使用 public CSV，否則 graceful skip，並輸出 source status。

## v1 output

- `output/oil_rate_inflation_weekly_data.csv`
- `output/oil_rate_inflation_pressure_chart.png`
- `output/wti_futures_curve_chart.png`
- `output/source_status.csv`

## Futures Curve Prototype

期貨曲線比新聞更重要，因為它直接反映不同交割月份的供需與庫存定價。M1-M2 是短期緊缺或寬鬆的前瞻觀察。

- backwardation = 近月比遠月貴，現貨端偏緊。
- contango = 遠月比近月貴，現貨端偏寬或 carry trade 較有利。

本模型 v2 prototype 先使用 EIA historical NYMEX WTI futures prices：

- WTI Contract 1: `RCLC1`
- WTI Contract 2: `RCLC2`
- WTI Contract 3: `RCLC3`
- WTI Contract 4: `RCLC4`

請注意：EIA futures prices after 2024-04-05 may not be available。因此 EIA futures data 僅作 historical / prototype source，不代表 current production-grade futures curve。

Current production-grade data source TODO：

- CME DataMine for WTI
- ICE Data Services for Brent
- broker API / vendor API

## CLI

```bash
python modules/oil_rate_inflation_pressure/main.py --start 2010-01-01 --freq weekly --oil-ymin -100 --oil-ymax 200 --macro-ymin -2 --macro-ymax 12
```

## v2 TODO

第一版尚未完整包含：

- production-grade futures curve
- M1-M2 timespread
- crack spread
- freight / VLCC
- OSP
- DUC
- Baker Hughes rig count
- OPEC export tracking
