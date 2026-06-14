# Model Registry

| Module | Status | Purpose | Output |
| --- | --- | --- | --- |
| `modules/tw_margin_growth_chart` | v1 | 追蹤 TAIEX 年增率、季增率與台股融資餘額變化率 | CSV, PNG |

## `tw_margin_growth_chart`

計算欄位：

- `index_yoy`: TAIEX close 的 252 trading days 變化率，單位為 %
- `index_qoq`: TAIEX close 的 63 trading days 變化率，單位為 %
- `margin_roc`: 融資餘額的 63 trading days 變化率，單位為 %

目前沒有 signal 或市場 regime 判斷。
