# 分类归档与发布

归档包由逐文件审核后的清单生成。类别为 `reports`、`evaluations`、`failures`、`observations`、`provenance`。目录包含项目原创报告、数值及统计评估、失败诊断、去标识观察收据及素材来源元数据。完整实验素材、转写、手工答案、原始截图及原生模型日志另存。仓库根保留导航、政策和打包工具。

```json
{
  "source_commits": {"EvidenWeft": "40-character-git-commit"},
  "files": [
    {"path": "reports/summary.md", "category": "reports", "license": "Apache-2.0"},
    {"path": "licenses/Apache-2.0.txt", "category": "reports", "license": "Apache-2.0"}
  ]
}
```

运行 `python tools/package_release.py --manifest reviewed.json --root reviewed-input --out release-assets`。用 `gh release create <唯一标签> --repo AporiFell/EvidenWeft-Archive --draft --title <标题> --notes-file <审查说明> <分类 ZIP 和 archive-index.json>`。用 `gh release download` 下载到新目录，再核对外层 SHA-256 和 ZIP 内层 `MANIFEST.json`。成功后用 `gh release edit <同一标签> --draft=false --repo AporiFell/EvidenWeft-Archive` 发布，并从已发布页面再核验。标签和附件使用追加版本。

打包工具清理常见凭证、路径、个人联系方式、私密字段和内嵌媒体，保留完整性清单。文件清单只列经审查可公开的资产，人工版权和语义审查仍必须完成。压缩包的派生文件可能经过脱敏，SHA-256 对应发布字节。Git 历史上的旧文件自有来源版本，当前目录迁移与旧版本处置是独立操作。
