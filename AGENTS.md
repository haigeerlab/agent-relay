# AGENTS.md

- 本仓库处于**稳定维护状态**（常规在用，跨宿主按需修缺陷与轻量演进）。
- 规格与任务按精简流程：`spec/CAPABILITY-MAP.md`、模块 `spec/<id>.md`、隔离 `tasks/<id>/`。

<!-- shared:begin -->
## 提交、检查与合并（`WORKFLOW-LITE`）

- 提交信息、PR 标题与正文一律用中文（保留路径、命令、代码标识符与 `fix:`/`feat:` 等前缀）；代码和注释沿用仓库原有语言。
- 检查入口：全量 `bash scripts/validate.sh`（先在 `plugins/agent-relay/bridge` 执行 `npm ci`），与 `.github/workflows/ci.yml:101` 一致；快检查 `bash scripts/validate.sh --quick`。
- 合并口径：已通过本机全量测试与槽位 3 独立红线终检（0 阻断）、不改 `.github/` / 权限 / 密钥 / 发版版本号的低风险 PR，开完 PR 直接执行 `gh pr merge <PR#> --auto --squash --delete-branch`（CI 已绿则直接 `--squash --delete-branch`）；T4 与详细授权边界见 [docs/boundaries-and-auth.md](docs/boundaries-and-auth.md)。
<!-- shared:end -->
