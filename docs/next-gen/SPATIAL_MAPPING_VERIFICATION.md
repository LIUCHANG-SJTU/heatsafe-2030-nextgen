# SPATIAL_MAPPING_VERIFICATION — 格网编号与空间映射验证（Phase 1.5 Task C）

日期：2026-11-07 · 全部结论可由 `scripts/phase15/spatial_verification.py` 一次复算。

## 1. 格网账目 ✓

制品内 **400** 格网 = **315** ANALYZABLE_LAND + **85** NON_URBAN_WATER（水域状态值唯一，`water_fraction ≥ 0.50` 排除政策）。与提交口径完全一致。

## 2. 编号体系与行列方向（可重复验证）

- 20×20 规则格网：质心按 1e-4°（≈11 m）容差聚类后恰为 20 行 × 20 列（质心为栅格多边形质心，存在 <1e-4° 的抖动，故不按精确相等判定）。
- 行步长 0.0022552°（≈250 m），列步长 0.0025977°（≈250 m）。
- **方向：R 编号向北增大（R00 为最南行）；C 编号向东增大（C00 为最西列）。**
- AOI 范围：纬度 30.2344–30.2773°N，经度 120.1205–120.1699°E（杭州 5 km × 5 km）。

**映射规则**：`R{rr}-C{cc}` → 第 rr 行（自南向北数）、第 cc 列（自西向东数）的 250 m 单元。任何"热区在图上的位置"疑问，用质心坐标即可复核，**不得以热力图颜色反推编号**。

## 3. R16-C13 的确切位置（回答视觉位置疑问）

| 项 | 值 |
|---|---|
| 完整 ID | M4B-R-5EEC8B7710-G-R16-C13 |
| 质心（WGS84） | **(120.154316°E, 30.270522°N)** |
| 包围盒 | 120.1528–120.1554°E, 30.2696–30.2719°N |
| 在 AOI 中的方位 | 行 16/19 → 偏北侧（R00 最南）；列 13/19 → 中偏东（C00 最西）。即 **AOI 北部、东西向居中偏东** |

热点簇（R13–R16 × C13–C16）整体位于 AOI 北部。**地图显示正确性**：GeoJSON 有 400 个 feature，feature id 与制品 grid_id 排序完全一致，R16-C13 的几何与制品逐字节一致——地图直接渲染该 GeoJSON，**图上画的位置就是 WGS84 几何本身**，颜色只编码分数、不编码 ID。若目视判断热区应在别处，应以坐标复核为准。

## 4. 评分与证据复算 ✓

- R16-C13：`risk_score = 90.18907524978329`，由 H=0.839326895、E=1.0、V=0.999999972、A=0.2256 按发布公式**逐位复现**。
- 贡献分复现：Hazard 33.573076 = 40×H ✓；Exposure 25.0 = 25×E ✓；Vulnerability 19.999999 = 20×V ✓；Adaptive deficit 11.616 = 15×(1−A) ✓。四项之和与 risk 差 2.5×10⁻⁷——源于制品按 6 位小数存储贡献分，属存储舍入而非模型不一致。
- 证据字段（agent 可引用）：population_total=1589.330 人（WorldPop 面积分数计数传递）、lst_median_c=51.2474 °C（Landsat 9 **地表温度**，非气温）、green_fraction_land=0.2256（Sentinel-2 NDVI 比例）、elderly_share=0.1581、child_share=0.1055。显示精度：风险 1 位小数、LST 1 位小数 °C、比例以 1 位小数百分数显示。

## 5. 冻结与溯源 ✓

- 制品 sha256 `85a568dc55c14288e9173d42815b4501369093ceda85ceb6edb47fa3e57632da`。
- `data/provenance/demo_v1/manifest.json` records 中登记的制品哈希与之**一致**（含 17 条输入记录、source_mode=REAL）。

## 6. 产物

- `scripts/phase15/spatial_verification.py`
- `reports/next-gen/phase15/spatial_verification_results.json`
- `reports/next-gen/phase15/fig_grid_rank_map.svg`（含 R16-C13 高亮的 20×20 排名地图）
