# 天天开心 · 奶龙下载站

**已上线。2026-12-13 首轮真实 GitHub Actions 更新与 Pages 发布成功。**

- [打开网站](https://chi1234561.github.io/nailong-downloads/)
- [公开仓库](https://github.com/chi1234561/nailong-downloads)
- [更新任务与运行记录](https://github.com/chi1234561/nailong-downloads/actions/workflows/update-and-deploy.yml)
- [首轮成功记录](https://github.com/chi1234561/nailong-downloads/actions/runs/49077829032)
- [自动回写与再次发布验证](https://github.com/chi1234561/nailong-downloads/actions/runs/49078303616)

## 自动更新

GitHub 云端运行器每天北京时间约 **09:00** 检查更新，再把 `site/` 自动发布到 GitHub Pages。电脑可以关机，Codex 可以退出；无需本机常驻。GitHub 调度可能延迟，并非精确时钟。

- 自动更新 **11 个 GitHub 项目**的下载链接、版本号与文件大小。
- **6 个静态下载项不自动更新**；奶龙页头、开场、页签图标与页面交互保持不变。
- 先在临时副本抓取，验证通过后原子替换；抓取失败保留对应旧条目，校验失败不覆盖。
- 只发布 `site/`，不发布聊天、本机文件、日志、备份或 Git 配置。
- 使用 GitHub 自动注入的短期 `GITHUB_TOKEN`，没有把个人令牌写进源码。
- 部分抓取失败仍可发布已验证页面，但本轮任务会标记失败，便于发现问题。

首轮已确认：11/11 项目抓取成功，17 条下载项完整，6 条静态入口和 UI 保持不变；本轮没有新版本，因此下载地址没有变化。奶龙图标与线上页面均已实测。

第二轮额外验证了真正的“更新 → 自动提交 → 推送 → 发布”闭环：仅把仓库源码的日期徽章临时设为前一天，云端自行恢复当天日期，由 `github-actions[bot]` 成功提交并推送后发布；没有修改下载链接或 UI。[机器人提交记录](https://github.com/chi1234561/nailong-downloads/commit/228558b7555b7097897a1e2e70b7e5964c95e5e7)。

## 手机手动更新

1. 登录 GitHub，打开上方“更新任务与运行记录”。
2. 点 **Run workflow**，选择 `main`，再点 **Run workflow**。
3. 等本轮运行变绿，刷新网站即可。运行详情中的摘要显示抓取数量、变化数量和保护校验结果。

## 维护与限制

- Pages 发布源已设置为 **GitHub Actions**，默认分支为 `main`。
- 配置文件：`.github/workflows/update-and-deploy.yml`；更新器：`update.py`；安全执行器：`auto_update.py`。
- 本机新版定时任务已暂停，云端任务独立运行。旧站和其他定时任务未改动。
- 不会自动迁移旧域名或其他托管平台；上方 GitHub Pages 地址是本次实际发布的新站。
- GitHub 定时任务只在默认分支运行。公开仓库连续 60 天无活动时，定时工作流可能自动停用，需要在 Actions 中重新启用。页面正常刷新日期时通常会产生提交，但这不是永不停用的保证。
- 公开仓库意味着网页和更新脚本可被他人查看。依赖的 GitHub Actions 已固定完整提交 SHA。

## 官方依据

- [GitHub 托管运行器](https://docs.github.com/en/actions/concepts/runners/github-hosted-runners)
- [定时任务的触发、延迟及停用规则](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)
- [使用自定义工作流部署 Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)
