# Oil Rate Inflation Pressure Framework

## 核心觀念

- 利率是錢的價格，會影響折現率、融資成本、債券定價與美元。
- 原油是生產與運輸的底層成本，會傳導到物流、電費、企業成本與 headline inflation。
- 油價每日交易，通常比月頻且滯後的 CPI 更早反映市場變化。
- CPI 要拆 headline 與 core；headline 高但 core 沒跟，較偏能源、食品或供給衝擊。headline 與 core 一起上升，才是較廣泛的通膨重新定價。

## 判斷順序

1. 判斷油價是在反映需求還是供給。
2. 看 futures curve 是 backwardation 還是 contango。
3. 看油價與利率是共振還是拉扯。
4. 用 headline/core CPI gap 判斷是否集中在能源與非核心項。
5. 用 breakeven inflation 判斷市場是否重新定價長期通膨。
6. 用 EIA physical data 檢查庫存、產量、出口、SPR 與煉油使用率。

## Futures Curve Layer

期貨曲線比新聞更重要。新聞常描述短線事件，但 futures curve 直接呈現市場對不同交割月份的供需、庫存與 carry cost 定價。

v2 prototype 使用 EIA historical NYMEX WTI futures prices 的 contract 1-4：

- `wti_contract_1`
- `wti_contract_2`
- `wti_contract_3`
- `wti_contract_4`

並計算：

- `wti_m1_m2 = wti_contract_1 - wti_contract_2`
- `wti_m2_m3 = wti_contract_2 - wti_contract_3`
- `wti_m1_m4 = wti_contract_1 - wti_contract_4`

分類 `wti_curve_state` 只是 macro diagnosis：

- `BACKWARDATION`: 近月比遠月貴，現貨端偏緊。
- `CONTANGO`: 遠月比近月貴，現貨端偏寬鬆或庫存壓力較高。
- `FRONT_TIGHT_BACK_LOOSE`: 短端緊，但曲線後段沒有同步轉緊。
- `FRONT_LOOSE_BACK_TIGHT`: 短端寬，但後段相對較緊。
- `MISSING`: 必要資料缺失。
- `MIXED`: 其他狀況。

資料源限制：EIA futures prices after 2024-04-05 may not be available。EIA 只作 historical / prototype source。Current production-grade futures curve 需要 CME DataMine、ICE Data Services、broker API 或 market data vendor。

## v1 已包含資料

- EIA: WTI、Brent、crude inventory、gasoline inventory、distillate inventory、refinery utilization、U.S. crude production、U.S. crude exports、SPR。
- EIA futures prototype: WTI contract 1-4 historical NYMEX futures prices。
- BLS: headline CPI、core CPI、energy CPI、gasoline CPI、food CPI、shelter CPI。
- FRED: 5Y/10Y breakeven、10Y nominal yield、10Y real yield、Fed Funds、美元 proxy。
- Weekly baseline: 日頻或週頻資料 resample 到 W-FRI；CPI 先月頻 YoY，再 forward fill 到 weekly。
- Macro diagnosis: `oil_rate_mix` 只描述 macro pressure，不是交易訊號。

## v2 TODO

- production-grade futures curve
- M1-M2 timespread
- crack spread
- freight / VLCC
- OSP
- DUC
- Baker Hughes rig count
- OPEC export tracking

## 限制

本模型不做 trading signal，不提供 buy/sell、risk-on/risk-off 或投資建議。`oil_rate_mix` 是 macro diagnosis，用於整理油價、利率與通膨壓力的組合狀態。
