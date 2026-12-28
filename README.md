# InCloudGitHub

面向 Mihomo / FlClash 的节点收集、真实 HTTP 延迟筛选与订阅构建项目。

> 当前目录是**第二阶段初始化包**：建立安全的项目结构、配置文件校验和 GitHub Actions 运行环境检查。它不会伪造节点，也不会在此阶段生成可用订阅。免费节点采集、Mihomo 实测、WARP 注册及私有分发将在后续阶段逐步加入。

## 当前阶段包含什么

- GitHub Actions：支持手动运行、向 `main` 推送相关文件时运行，以及每周定时环境检查。
- Runner 检查：记录 Python / Ubuntu 环境、Cloudflare 204 HTTP 检查和 Cloudflare trace 的 colo（若可访问）。
- 配置校验：检查亚洲地区、节点数量、HTTP 测试地址及 WARP 参数。
- 不需要 PAT、GitHub 密码、WARP 私钥或其他凭证。

## 安全边界

**绝对不要把以下内容提交到公开仓库：**

- `wgcf-account.toml`、WireGuard 私钥、完整 WARP 私有配置；
- Cloudflare API Token、Worker 管理密码、订阅管理密钥；
- `.env`、`.dev.vars`、浏览器 Cookie 或 GitHub Token。

`.gitignore` 已忽略常见私密文件名，但它不能替代人工检查。后续 WARP 私钥将保存在本地或 Cloudflare Worker 的受保护存储中，公开订阅不会包含它。

## 目录结构

```text
.github/workflows/bootstrap-check.yml  GitHub Actions 初始工作流
config/settings.json                   项目参数
config/sources.json                    公共聚合源清单（第三阶段填写）
scripts/validate_config.py             配置校验
scripts/bootstrap_check.py             Runner 环境与网络检查
tests/test_config.py                   基础单元测试
output/                                后续生成公开订阅
reports/                               本地/CI 测试报告（默认忽略）
```

## 上传到 GitHub

1. 打开自己的仓库：<https://github.com/wsboy001/InCloudGitHub>。
2. 点击 **Add file → Upload files**。
3. 解压初始化 ZIP，将解压后的文件和文件夹内容拖入上传区域。请确保 `.github` 这样的隐藏目录也被包含；如果浏览器没有上传隐藏目录，就在 GitHub 页面单独创建 `.github/workflows/bootstrap-check.yml`。
4. 在页面底部填写提交说明：`Add InCloudGitHub bootstrap files`。
5. 点击 **Commit changes**，提交到 `main`。

如果网页上传界面不能保留目录结构，请按文件路径使用 **Add file → Create new file** 创建文件。GitHub 会根据文件路径自动建立目录。

## 运行第二阶段检查

1. 打开仓库的 **Actions** 标签。
2. 选择 **InCloudGitHub - Bootstrap Check**。
3. 点击 **Run workflow**，分支选择 `main`，再点击绿色按钮。
4. 等待工作流结束，打开本次运行。
5. 下载名为 `bootstrap-check-report` 的 Artifact，里面的 `bootstrap-check.json` 会列出检查结果。

网络检查是诊断项：如果 Actions Runner 访问 Cloudflare 失败，报告会标记为 `warning`，但不会把网络失败冒充成节点测试成功。第二阶段成功的标准是工作流能启动、Python 测试通过、配置有效，并产出报告。

## 工作流说明

- `workflow_dispatch`：可手动触发。
- `push`：更新工作流、配置、脚本或测试时自动触发。
- `schedule`：每周一 03:23 UTC 执行。GitHub 的计划任务仅在默认分支生效；高负载时可能延迟，公开仓库长期无活动也可能自动停用计划任务。
- `permissions: contents: read`：本阶段只读取仓库，不具备推送文件的权限。
- 没有任何 WARP 注册或私钥处理步骤。

## 配置修改

所有基础参数集中在 `config/settings.json`。更改后运行：

```bash
python scripts/validate_config.py
python -m unittest discover -s tests -v
```

## 后续阶段

1. 建立并核验 GitHub Actions Runner 环境。
2. 添加公开聚合源采集、节点格式解析与去重。
3. 用 Mihomo API 对候选节点执行 Cloudflare HTTP 204 实测，最多保留 40 个通过项。
4. 在私有环境注册自己的 WARP，并对候选入口重复测试；不把私钥放进公开仓库或日志。
5. 部署受保护的 WARP 配置分发服务。
6. 生成 Mihomo 配置、固定 commit 版本订阅并回读校验。
