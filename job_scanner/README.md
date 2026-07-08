# 每日 iOS / Flutter 工作机会扫描器

这个目录实现了一个配置驱动的每日求职情报扫描器：抓取公开招聘页、公司官网、技术社区、远程平台和目标公司搜索结果，过滤明显不相关岗位，按你的 iOS / Flutter / 移动端架构画像打分，并生成 Markdown 日报与 JSON 数据。

## 手动运行

先安装依赖：

```bash
cd /Users/long/Documents/New\ project/job_scanner
python3 -m pip install -r requirements.txt
```

运行完整扫描：

```bash
python3 scripts/job_scanner.py
```

快速验证前 3 个来源且不写入报告：

```bash
python3 scripts/job_scanner.py --limit-sources 3 --dry-run
```

也可以使用封装脚本：

```bash
./scripts/run_daily_job_scan.sh
```

如果希望脚本运行前自动安装依赖：

```bash
INSTALL_DEPS=1 ./scripts/run_daily_job_scan.sh
```

## 日报输出

输出目录：

```text
job_scanner/output/jobs/
```

每天生成两个文件：

```text
YYYY-MM-DD_iOS机会日报.md
YYYY-MM-DD_iOS机会日报.json
```

抓取状态写入：

```text
job_scanner/cache/source_status.json
```

历史去重缓存写入：

```text
job_scanner/cache/seen_jobs.json
```

运行日志写入：

```text
job_scanner/logs/job_scanner.log
```

## 配置关键词

编辑：

```text
job_scanner/config/keywords.json
```

常用字段：

- `core`：技术关键词，例如 `Swift`、`Flutter`、`音视频`、`IoT`。
- `roles`：目标岗位名，例如 `iOS架构师`、`移动端负责人`。
- `remote`：远程相关关键词。
- `shenzhen`：深圳地区关键词。
- `business`：业务方向加分关键词。
- `negative_filters`：必须过滤的岗位或风险词。
- `search_terms`：保留给后续扩展搜索源使用。

## 增加招聘网站

编辑：

```text
job_scanner/config/sites.json
```

在 `sources` 里追加：

```json
{
  "id": "example_ios",
  "name": "示例招聘站",
  "category": "综合招聘平台",
  "source_type": "html",
  "url": "https://example.com/jobs?q=iOS",
  "notes": "公开搜索页。"
}
```

目前支持 `html` 和 `markdown` 两类公开内容。每个来源失败不会中断整体扫描。

## 增加目标公司官网

编辑：

```text
job_scanner/config/target_companies.json
```

在 `companies` 里追加公司、别名和官网：

```json
{
  "name": "示例公司",
  "aliases": ["Example"],
  "official_urls": ["https://example.com/careers"]
}
```

如果需要直接抓官网职位页，也建议同步在 `sites.json` 里新增一个 `category` 为 `公司官网职位页` 的 source。

## 设置 macOS crontab

默认每天早上 9:00 执行：

```bash
crontab -e
```

加入：

```cron
0 9 * * * cd /Users/long/Documents/New\ project/job_scanner && ./scripts/run_daily_job_scan.sh
```

如果 cron 环境找不到 Python，可写绝对路径，例如：

```cron
0 9 * * * cd /Users/long/Documents/New\ project/job_scanner && /usr/bin/env bash ./scripts/run_daily_job_scan.sh
```

## 设置 GitHub Actions

已创建：

```text
.github/workflows/daily_ios_job_scanner.yml
```

它会在北京时间每天 9:00，即 UTC 1:00 运行：

```yaml
schedule:
  - cron: "0 1 * * *"
```

也支持在 GitHub Actions 页面手动触发 `workflow_dispatch`。运行后会把 `job_scanner/output/jobs/` 上传为 artifact。

## 如何避免重复岗位

扫描器会按公司、岗位名、城市、薪资和链接生成稳定 key，并合并同一天多来源重复岗位。历史出现记录存放在：

```text
job_scanner/cache/seen_jobs.json
```

同一岗位多平台重复出现会提高优先级；长期重复刷新会被标记风险并降分。

## 调整评分规则

编辑：

```text
job_scanner/config/scoring_rules.json
```

可调内容：

- `weights`：8 个基础维度权重。
- `bonuses`：远程、深圳、官网、内推、近期发布等加分项。
- `penalties`：外包驻场、低薪、初级、描述空泛、猎头不透明等降分项。
- `thresholds`：高薪、低薪、长期重复刷新阈值。

## 常见抓取失败原因

- 招聘站需要登录。
- 页面有验证码或风控。
- 页面完全依赖前端动态渲染，直接 HTML 中没有岗位数据。
- 官网职位页需要调用内部 API。
- 搜索引擎结果页限流。
- 网络超时或目标站点临时不可用。

本项目不会绕过登录、破解验证码、抓取隐私内容或高频请求。失败来源会写入 `cache/source_status.json`，日报底部也会列出失败摘要。

## 当前支持的网站

已配置尝试抓取：

- 综合招聘平台：BOSS直聘、猎聘、拉勾、智联招聘、前程无忧、脉脉、牛客、Indeed 中国、LinkedIn 中国。
- 技术社区/内推：V2EX、牛客内推圈、Ruby China、TesterHome、掘金、SegmentFault、OSChina。
- 远程/兼职：电鸭、程序员客栈、猿急送、GitWork、GitHub remote-working、GitHub remote-work。
- 公司官网：字节、腾讯、阿里、美团、快手、小红书、B站、大疆、百度、京东、小米。
- 目标公司搜索：影石、大疆、腾讯、字节、小红书、快手、B站、阿里、美团、百度、京东、小米、华为、荣耀、OPPO、vivo、SHEIN、Shopee、TP-Link、绿联、安克创新、影目科技、韶音、大疆车载。

## 登录/验证码不稳定的网站

以下来源经常无法用普通公开 HTML 稳定抓取，只会尝试公开页并记录失败：

- BOSS直聘
- 拉勾
- 脉脉
- LinkedIn
- 部分牛客、掘金和公司官网动态页

下一步可以针对稳定公开 API、RSS、sitemap 或官网职位接口做单站适配；必要时再用 Playwright 打开公开页面，但仍不绕过登录和验证码。

## 后续推送扩展

当前先落地本地日报和 GitHub artifact。后续可以在 `generate_report.py` 输出后增加推送模块：

- 邮件：读取 Markdown 日报，使用 SMTP 发给自己。
- 飞书：把 Top 10 和报告链接 POST 到飞书机器人 webhook。
- Notion：把 JSON jobs 写入 Notion 数据库，字段映射公司、岗位、分数、风险和链接。
- GitHub Issue：每天创建或更新一个 issue，把 Markdown 日报作为正文，方便追踪投递动作。
