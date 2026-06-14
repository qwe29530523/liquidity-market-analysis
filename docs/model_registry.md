# Model Registry

| Module | Status | Purpose | Output |
| --- | --- | --- | --- |
| `modules/tw_margin_growth_chart` | v1 | 追蹤 TAIEX 年增率、季增率與台股融資餘額變化率 | CSV, PNG |
| `modules/oil_rate_inflation_pressure` | v1 | 追蹤原油、利率、breakeven 與 CPI 壓力 | CSV, PNG |

## `tw_margin_growth_chart`

計算欄位：

- `index_yoy`: TAIEX close 的 252 trading days 變化率，單位為 %
- `index_qoq`: TAIEX close 的 63 trading days 變化率，單位為 %
- `margin_roc`: 融資餘額的 63 trading days 變化率，單位為 %

目前沒有 signal 或市場 regime 判斷。

## `oil_rate_inflation_pressure`

第一版建立 weekly baseline：

- WTI / Brent price ROC
- headline/core/energy/gasoline/food/shelter CPI YoY
- 5Y/10Y breakeven
- 10Y nominal / real yield
- Fed Funds
- EIA physical data 欄位
- `oil_rate_mix` macro diagnosis

目前沒有 trading signal 或投資建議。
