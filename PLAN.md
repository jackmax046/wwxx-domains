# 两字域名 GitHub 申请 · 方案与上线计划（2026-12-18 原型）

井路定：开放两字域名注册，前提通过 Git。库存约 7,719 个两字（六后缀），
此前只作抽奖奖品；GitHub 通道与抽奖并行，互不占名额；双字重复/纯数字对已开放（2026-12-19），保留名/精品预留清单以服务端为准、服务端复检兜底。

## 架构（借力不交权）

```
用户 Fork 仓库 → PR 新增 domains/<后缀>/<两字>.json
  → Actions 校验（validator 取自 base，PR 内容只当数据，永不执行）
  → 自动合并（满180天）/ 人工审核（30–179天）/ 不满30天不受理
  → GitHub webhook（HMAC 签名）→ 首尔 app /api/github-claim
  → 服务端原子复检：github_id 已绑定 WENTIAN 账号 / 终身限1 / 名字未占 / 保留名
  → 发放为普通域名（未配置），面板配解析走现有审核+7天规则+巡查
```

设计区别：不委派 NS、不在仓库放解析记录。仓库被攻破/
GitHub 故障只影响新申请，不影响存量解析。

## 已完成原型（本目录）

- `README.md` 用户规则页；`examples/ab.json` 模板
- `scripts/validate_pr.py` 校验器：单文件、路径=域名、数字 ID=作者、
  保留名、用途文本、终身限1、账号年龄分级
- `.github/workflows/validate.yml`：pull_request 只读权限，
  base/pr 双 checkout 防 PR 改校验器，PR 文本不进 shell
- `tests/saturation.py` 饱和攻击 27/27：冒充 ID/登录名、改 workflow、
  路径穿越、符号链接、重复键、字段走私、同形字、抢已领名、
  二次终身领取、小号账号等全拒

## 上线还差（需井路点头后执行）

1. 建公开仓库（建议 `wentian-strider/wwxx-domains`，Strider 自有账号可建；
   是否用组织名义待定）并推原型，开启 branch protection：
   校验绿才可合并、禁止直推 main。
2. 首尔 app 加 `/api/github-claim`：webhook HMAC 验签+幂等（delivery id）、
   原子发放（applications 唯一约束兜底竞态）、审计+站内信/邮件通知；
   未绑定 GitHub 的 PR 合并后挂起 7 天，绑定后自动发放，逾期释放名字。
3. 自动合并机器人：校验 PASS 且账号满 180 天自动 merge（30–179 天 MANUAL 人工、<30 天不受理）；
   MANUAL 进后台待审列表（复用审核页）。
4. 首页/查名页加入口：「两字域名 · GitHub 申请」；查到两字时提示此通道
   （替换现「至少3字符」话术）；规则页+docs 八语言补条。
5. 上线前再跑一轮：webhook 伪造/重放、并发同名 PR、绑定竞态、
   GitHub API 限流降级（降级为全人工，不误发）。

## 待井路拍板

- 账号年龄门槛已定版（2026-12-18）：满 180 天自动、30–179 天人工、<30 天不受理
- 终身限 1 是否够（或限 1 个 wwxx.uk + 其余后缀再 1 个）
- 仓库名/归属；上线时是否群+频道公告
