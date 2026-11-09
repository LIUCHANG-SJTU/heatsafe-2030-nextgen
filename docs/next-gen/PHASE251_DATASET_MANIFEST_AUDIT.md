# PHASE 2.5.1 — Dataset Manifest Audit（P0-B）

## 逐文件核对

对 `dataset_manifest.json` 里登记的全部哈希与磁盘实文件比对（不只是四个 pairs CSV）：

- 检查 44 项（outputs + GHCNh inputs + era5_raw）。
- **43 项 MATCH。**
- **1 项 MISMATCH：`validation_report.json`。**
  - manifest 记录 `3e45d808eed7152e…`
  - 磁盘实际 `c1699dde213a2b9e…`

`pairs_2023..2026.csv`、`unmatched_*.csv`、四年 GHCNh parquet、ERA5 原始文件全部匹配。
数值样本没有被静默换过。

## 原因

`build_seasonal_v1.py` 先把当时磁盘上的 `validation_report.json` 算进 manifest，
然后再写入带 `all_passed` 的最终报告。第一次失败运行留下的旧报告被哈希，
成功运行又覆盖了它。Phase 2.5 的测试只断言四个 pairs CSV，所以没抓住。

生成顺序已改：**先写 validation_report.json，再计算 manifest。**
manifest 不包含自身哈希。

## git_head 与最终提交

| 对象 | 哈希 | 含义 |
|---|---|---|
| manifest.git_head | `294e88c` | **生成** seasonal_v1 时的代码 |
| 包含该数据集的提交 | `fe18dcb` | **收录** seasonal_v1 的提交 |

二者不是同一个对象。不能把 manifest 说成“由 fe18dcb 生成”。
关系是：294e88c 的代码产出数据，fe18dcb 把数据和那份代码一起提交。
manifest 增加了 `git_head_meaning` 字段，避免以后再混用。

不在 manifest 里写入“当前 HEAD”，因为包含 manifest 的提交永远晚于生成它的 HEAD。
两段式关系（生成提交 → 收录提交）是可核查的，自我哈希不是。

## 未重写 seasonal_v1

底层配对数值不需要改（见格点审计，四年逐时差为 0）。
按冻结原则，旧 manifest 与旧 validation_report **留在原地**。
失配记录在 `results/phase251/manifest_integrity_audit.json`。
下次重建才会得到内部一致的 manifest；那将是新版本，不是静默覆盖。
