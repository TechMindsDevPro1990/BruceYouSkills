# 每日产品灵感扫描任务

这个目录实现了一个可长期运行的「每日产品灵感扫描任务」：每天从中文和海外产品/技术站点采集公开内容，按 AI 工具、开发者工具、开源项目、效率工具、Coding Agent、iOS/移动端等方向做筛选、评分和 Markdown 报告生成。

## 一键运行

在项目根目录执行：

```bash
./daily_product_idea_scanner/run_daily_scan.sh
```

报告会生成到：

```text
daily_product_idea_scanner/output/daily/YYYY-MM-DD_product_ideas.md
```

日志会写入：

```text
daily_product_idea_scanner/logs/scanner.log
```

## 目录结构

```text
daily_product_idea_scanner/
├── config/
│   ├── sites.json
│   ├── keywords.json
│   └── scoring_rules.json
├── scripts/
│   ├── scan_sites.py
│   ├── extract_items.py
│   ├── analyze_ideas.py
│   ├── generate_report.py
│   ├── run_daily_scan.py
│   └── utils.py
├── output/
│   ├── daily/
│   └── archive/
├── cache/
│   └── seen_items.json
├── logs/
├── requirements.txt
└── run_daily_scan.sh
```

## 扫描策略

- 优先使用 RSS。
- 没有 RSS 时使用公开 HTML 页面。
- 每个站点/抓取器独立失败，失败只写入日志，不中断整次任务。
- 不抓取登录后内容，不使用账号态。
- 默认请求间隔为 `1.2s`，可在 `config/sites.json` 的 `request.delay_seconds` 中调整。
- 使用 `cache/seen_items.json` 记录已处理 URL/标题、首次出现时间、最近出现时间和重复次数。
- 报告 Top 10 默认只展示新内容；旧内容如果重复出现且评分较高，会进入「重复出现但仍值得关注」区域。

## 手动运行

完整运行：

```bash
./daily_product_idea_scanner/run_daily_scan.sh
```

调试指定站点：

```bash
./daily_product_idea_scanner/run_daily_scan.sh --limit-sites v2ex,github_trending,hacker_news_show --max-items-per-site 10 --verbose
```

只生成报告、不更新去重缓存：

```bash
./daily_product_idea_scanner/run_daily_scan.sh --no-update-cache
```

指定报告日期：

```bash
./daily_product_idea_scanner/run_daily_scan.sh --date 2026-07-07
```

## macOS crontab 定时任务

默认每天早上 9:30 执行一次。

1. 打开 crontab：

```bash
crontab -e
```

2. 添加以下配置，注意把路径改成你的项目实际路径：

```cron
30 9 * * * cd "/Users/long/Documents/New project" && /bin/zsh daily_product_idea_scanner/run_daily_scan.sh >> daily_product_idea_scanner/logs/cron.log 2>&1
```

3. 查看是否生效：

```bash
crontab -l
```

## GitHub Actions 定时任务

已生成 workflow：

```text
.github/workflows/daily_product_idea_scanner.yml
```

它会在每天北京时间 09:30，即 UTC 01:30 执行，并把 Markdown 报告和日志作为 artifact 上传。

如果你希望 GitHub Actions 自动提交报告到仓库，可以在 workflow 中额外增加 commit/push 步骤；当前默认只上传 artifact，避免自动修改仓库历史。

## 如何新增网站

编辑：

```text
daily_product_idea_scanner/config/sites.json
```

新增一个站点配置：

```json
{
  "id": "example",
  "name": "Example",
  "homepage": "https://example.com/",
  "enabled": true,
  "language": "en",
  "focus": ["AI", "developer tools"],
  "fetchers": [
    {
      "name": "RSS",
      "type": "rss",
      "url": "https://example.com/feed.xml",
      "max_items": 30
    },
    {
      "name": "Homepage",
      "type": "html",
      "url": "https://example.com/",
      "selectors": ["article h2 a", "a[href*=\"/posts/\"]"],
      "max_items": 30
    }
  ]
}
```

字段说明：

- `type=rss`：使用 RSS/Atom，推荐优先配置。
- `type=html`：使用静态 HTML 抓取。
- `selectors`：CSS 选择器列表，尽量指向文章标题链接或项目链接，减少噪音。
- `parser=github_trending`：用于 GitHub Trending 的专用解析器。
- `parser=hacker_news`：用于 Hacker News 的专用解析器。

## 如何调整关键词和评分

关键词：

```text
daily_product_idea_scanner/config/keywords.json
```

评分权重和阈值：

```text
daily_product_idea_scanner/config/scoring_rules.json
```

当前满分 100，默认维度：

- 痛点强度：20
- 用户频率：15
- 独立开发可行性：15
- 技术实现难度可控：10
- 商业化潜力：15
- 差异化空间：10
- 和你的技术栈匹配度：10
- 传播潜力：5

## 注意事项

- 报告分析是规则和关键词驱动的启发式判断，不会编造抓取不到的产品数据。
- 如果某个站点失败，请查看 `logs/scanner.log`。
- 对 JS 渲染重、反爬严格或登录墙后的站点，当前任务会跳过或只采集可公开访问的部分。
- 如果未来确实需要 Playwright，可以新增一个 fetcher 类型，但建议只对少数必要站点启用，避免日常任务过重。
