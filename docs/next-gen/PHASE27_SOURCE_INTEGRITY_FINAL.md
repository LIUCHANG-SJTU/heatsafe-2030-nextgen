# PHASE 2.7 — Source Integrity Final

外部审查三个问题全部修复并以测试锁定（backend/tests/test_phase261_dashboard.py，10 项全绿）：

1. **基线固定到不可变 git 对象**：预期 SHA 经 `git show fe18dcb:…/dataset_manifest.json`
   与 `git show a932993:…/release_manifest.json` 读取——不再信任磁盘 Manifest。
   `test_baseline_comes_from_git_not_working_tree` 证明篡改磁盘 manifest 不改变预期值。
2. **同名覆盖消除**：预期键全部为含目录的仓库相对路径；`test_baseline_keys_are_full_paths_not_basenames` 断言无裸文件名键且无重复。
3. **冻结制品完整 SHA**：64 位 `85a568dc55c14288e9173d42815b4501369093ceda85ceb6edb47fa3e57632da`
   全量比较（前缀只作为额外断言）。冻结 geojson 伴生文件无独立基线 → 维持 HASH_RECORDED_ONLY。

发布计数：**19 源 = 16 VERIFIED / 1 KNOWN_MISMATCH / 2 HASH_RECORDED_ONLY**。
负面测试：篡改源 → SystemExit（test_shielded_mismatch_detection）。
