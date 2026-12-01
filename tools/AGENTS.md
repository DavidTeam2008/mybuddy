# AGENTS.md · tools

> 触发：新增/修改 checker 规则、hook、夹具评分器、测试包装器或 lint 脚本前先读本页。
> 项目规则见根 [`AGENTS.md`](../AGENTS.md)；docs 约定见 [`docs/AGENTS.md`](../docs/AGENTS.md) §7；lint 规则见 [`docs/agents/lint.md`](../docs/agents/lint.md)。

## 依赖与执行

- 只做开发工具：shell + Python 标准库 + 已安装的 lint 工具；不引入产品运行时依赖，不新增 Makefile。
- 脚本从自身路径解析 repo root，可在任意 cwd 运行；使用 `set -euo pipefail`。
- Python 入口用 `python3 -I`；仓库内不写绝对本地路径；原始证据留 `.device-state/`。

## 门与测试

- `tools/check-docs.py` 是 docs 门；改规则必须同批改 `tools/test-check-docs.py` 的变异用例，并更新规则页/ownership 注册。
- `tools/check-static.sh` 是静态门；保持无第三方依赖、失败即失败。它调用 `tools/check-architecture.py` 执行 docs/02 §1 的四条非 App 依赖规则和新文件 ratchet；不要把这些检查降级成 advisory。
- `tools/test-tools.sh` 发现并运行 `tools/tests/test_*.py`；新增测试文件必须能被它发现。
- lint 脚本与配置按 [`docs/agents/lint.md`](../docs/agents/lint.md) 执行；不要在 hook 里绕过。
- hook 通过 `tools/install-hooks.sh` 安装；pre-commit 的顺序以 `.githooks/pre-commit` 为准，不复制到别处。

## 夹具与证据

- `tools/fixtures/` 只放确定性、可移植的夹具；不放音频、日志或设备产物。
- 改夹具必须同批改评分器/测试和 verification 行；不静默改 baseline。
- 不新增第二个队列/状态文件；工作项是 GitHub issue。

## 完成

- `tools/test-tools.sh`、`tools/check-static.sh`、`python3 -I tools/check-docs.py` 通过。
