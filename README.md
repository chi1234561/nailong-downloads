# 天天开心 · 奶龙下载站云端版

**状态：云端文件已准备；尚未创建远程仓库、授权账号或部署网站。**

## 上线后怎样工作

GitHub 云端机器每天北京时间约 09:00 运行更新，再把 `site/` 自动部署到 GitHub Pages。
不需要本机开机，也不需要保持 Codex 运行。GitHub 的定时调度可能延迟，不是精确时钟。

- 更新 11 个 GitHub 项目的链接、版本号与文件大小。
- 6 个静态下载项、奶龙图标、排版及交互保持不变。
- 先在临时副本抓取，验证后写入；失败保留旧条目。
- 只发布 `site/`，不发布聊天、日志、备份、Git 配置或授权信息。
- 更新时使用 GitHub 自动注入的 `GITHUB_TOKEN`；无需把个人令牌写进文件。
- 部分抓取失败仍可发布已验证的页面，但会把本轮工作流标记为失败，便于发现问题。

## 首次接入

1. 登录 / 授权 GitHub。没有账号则先在 GitHub 注册。
2. 确认仓库可见性后新建仓库，建议名称 `nailong-downloads`，默认分支 `main`。
3. 将本包解压后的文件放到仓库根目录，保留隐藏目录 `.github/`；不要只上传 ZIP。
4. 在仓库 **Settings → Pages → Build and deployment → Source** 选择 **GitHub Actions**。
5. 在 **Actions → Update download links and deploy → Run workflow** 手动跑第一轮。
6. 确认部署成功和奶龙页面可访问后，再停用本机定时任务，避免误以为本机任务已经变成云端。

默认方案使用公开仓库。GitHub Free 可在公开仓库使用 Pages；私有仓库的 Pages 可用性取决于账号方案。
公开意味着网页源码与更新脚本都能被别人查看，创建前需要你确认。
本包没有上传到任何远程仓库，也没有改动已有本机任务。

## 验证和限制

- 本地验证只能证明脚本与配置可解析、保护规则生效，不等于已通过远程 CI 或已成功发布。
- 首次真实 Actions 执行、仓库写入权限和 Pages 发布，必须在完成账号授权后验证。
- GitHub 定时工作流只在默认分支触发。公开仓库连续 60 天无活动时，定时工作流可能自动停用，需要在 Actions 中重新启用。
- 正常情况下，页面的每日更新日期也会生成提交；不要将“正常会提交”当作永不停止的保证。

## 官方依据

- [GitHub 托管运行器](https://docs.github.com/en/actions/concepts/runners/github-hosted-runners)
- [定时工作流及延迟 / 停用规则](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)
- [使用自定义工作流部署 Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)

Actions 依赖已按官方稳定版本固定到完整提交 SHA。
