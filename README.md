# EMailot / 邮点多

[中文](#中文) · [English](#english)

> 面向邮件商发、企业调研和商业伙伴联系的桌面工作台。  
> 一个正在公开测试的基础设计版本，欢迎社区参与调试、优化和共同开发。

<div align="center">
  <img src="docs/assets/mail-workspace.png" alt="EMailot mail workspace" width="900">
</div>

## 中文

### 项目简介

**EMailot（邮点多）** 是一个专注于邮件 LLM 群发与商业伙伴管理的软件项目。当前版本处于基础设计和公开测试阶段，主要提供：

- 企业名单管理、导入、去重与在线编辑
- AI 企业调研 Agent 与多轮 Function Calling
- 官网、Bing 和浏览器爬虫信息采集
- 邮件 HTML 写作、排版、格式检查与批量发送
- 收件箱、草稿箱、已发送与收件箱管理
- Windows 绿色免安装、一键打包与离线浏览器插件支持

> 后续计划继续开发自动化版本、自动调研、自动跟进等能力。

### 快速开始

#### Windows：绿色免安装版

1. 解压项目附带或发布页面提供的绿色免安装 ZIP。
2. 双击 `双击启动_邮点多.bat`。
3. 浏览器自动打开 `http://127.0.0.1:3789`。
4. 在写信工作台或 AI 调研页面开始使用。

不想看到黑框，可双击 `无黑框启动_邮点多.vbs`。

#### 从源码运行

```bat
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python bridge_server.py
```

打开浏览器访问：`http://127.0.0.1:3789`

如需浏览器自动化，安装 Playwright：

```bat
python -m pip install playwright
python -m playwright install chromium
```

Linux / macOS：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python bridge_server.py
```

> 首次运行应使用本地或私有环境中的测试账号，避免误发真实邮件。批量发送前请核对收件人、退订流程、发送频率和数据来源。

### 主要模块

| 模块 | 功能 |
|---|---|
| 写信工作台 | 可视化编辑、HTML 源码、AI 排版、格式检查、附件式主题定制 |
| 企业调研 Agent | 自动搜索、爬取、核查、去重、补全和批量结果导出 |
| 传统爬虫 | 官网、Bing、企查查、爱企查、天眼查等站点采集 |
| 邮件收发 | SMTP 发件、IMAP 收件、草稿、已发送、收件箱 |
| 打包发布 | Windows 绿色版、离线版和单文件 EXE |

### 目录结构

```text
bridge_server.py       Flask 后端与邮件、爬虫、LLM API
static/
  index.html           主界面
  app.js               前端交互与 Agent 工作流
  styles.css           界面样式
  icons/               图标与界面资源
build_all_in_one.bat   Windows 一键打包脚本
build_all_in_one.sh    Linux/macOS 一键打包脚本
requirements.txt       Python 依赖
```

### 开源与商业使用

本项目源码采用 **Apache License 2.0** 开源。允许他人在遵守许可证、保留版权与许可声明的前提下使用、修改、分发，包括商业用途。

- 欢迎提交 Issue、建议、补丁、测试报告和文档改进。
- 欢迎个人、团队和企业共同优化项目。
- 后续商业版本和自动化 SaaS 不影响本版源码的 Apache-2.0 许可证。
- EMailot 名称、Logo、邮宝形象及界面视觉设计版权与软件注册权利由项目作者保留；衍生品牌不得暗示官方背书。详见 `TRADEMARKS.md`。

Apache-2.0 是软件许可，不会授予商标权，也不改变对项目界面外观、Logo、品牌名称和原创视觉元素的独立权利。

### 合规与安全提示

- 不得用于未经授权的垃圾邮件、钓鱼、诈骗或侵犯隐私的活动。
- 遵守 CAN-SPAM、GDPR、个人信息保护法（PIPL）及目标地区适用的法规。
- 使用前取得接收者的适当授权，并提供有效退订方式。
- API Key 和 SMTP/IMAP 密码只保存在本机配置，不应提交到 Git。
- 对公开爬取的数据来源、授权、频率限制和个人信息最小化负责。

---

## English

### Overview

**EMailot** is an open-source workbench for LLM-assisted email outreach and business partner research. It is currently a public testing and basic-design release intended for debugging and community collaboration.

Features include:

- Company list import, deduplication, editing and export
- AI research Agent with multi-turn tool calling
- Website, Bing and browser-assisted crawling
- HTML email composition and AI styling
- SMTP/IMAP email workflows
- Windows portable packages and offline browser packaging

An automated commercial partner discovery and follow-up edition is planned.

### Quick Start

#### Windows portable release

1. Extract the portable ZIP completely.
2. Double-click `双击启动_邮点多.bat`.
3. The workbench opens at `http://127.0.0.1:3789`.

Use `无黑框启动_邮点多.vbs` if you prefer a silent launcher.

#### Run from source

```bat
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python bridge_server.py
```

Open `http://127.0.0.1:3789`.

Optional Playwright support:

```bat
python -m pip install playwright
python -m playwright install chromium
```

### Licensing

Source code is licensed under **Apache License 2.0**. You may use, modify and distribute it for commercial purposes subject to the license terms.

The EMailot name, logo, "Youbao" mascot, software appearance and related visual assets remain the rights of the project authors. Apache-2.0 grants patent and copyright permissions for the source code but does not grant trademark rights or rights to the original visual/brand assets.

### Responsible Use

- Do not use EMailot for spam, phishing, fraud or unauthorized data collection.
- Follow CAN-SPAM, GDPR, PIPL and applicable local regulations.
- Obtain consent where required and provide a working unsubscribe mechanism.
- Never commit API keys or email credentials.
- Review the licensing and terms of every crawled source.

---

## Detailed Documentation

- [中文使用教程](docs/QUICKSTART.zh-CN.md)
- [English Quick Start](docs/QUICKSTART.en.md)
- [Contributing Guide](CONTRIBUTING.md)
- [Apache-2.0 License](LICENSE)
- [Trademark and Visual Asset Notice](TRADEMARKS.md)

## V3.0 核心升级
1. **全新高辨识度宠物形象「邮宝」**：原创 SVG 飞翼信封小信使（蓝白邮差帽 + 发光天线 + 动态扑腾双翼 + 眨眼表情），点击展开任务进度与 Token 统计。
2. **专用企业调研 Agent 框架**：
   - 大模型 API 配置收纳进顶部折叠抽屉。
   - 支持单轮数量配置、基于已有表格公司名的 **严格去重 / 核查补全 / 核查+拓展** 策略、多轮历史对话与快捷提示芯片。
   - 支持 **「📋 导出提示词（去其他 LLM 网页端用）」** 与 **「📥 粘贴网页端 LLM 结果入表」**（自动解析 JSON/CSV 并去重合并）。
3. **传统爬虫全面强化**：
   - 支持 **自由定制搜索词条**（字段名 + 关键词，可随时增删）。
   - 支持直接 **导入只有公司的空表格 (`.xlsx` / `.csv`)**，按词条抓取并自动汇总生成 **`备注`** 列。
   - 内置黑色 **实时 Console 控制台**，透明展示每一步搜索关键词、链接命中、页面抓取与备注生成。
   - 支持 **导出带样式的 Excel (`.xlsx`)** 与 **CSV** 表格。
4. **写信工作台：HTML 源代码模式 + 格式检查 + AI 样式排版**：
   - 支持 **可视化 ↔ `</>` 源代码** 一键双向切换。
   - 内置 **HTML 源代码格式检查器**（检查未闭合标签、`<script>/<iframe>` 拦截风险、行内样式、变量占位符与图片体积）。
   - 内置 **AI 邮件 HTML 样式排版助手**：5 种商务/医疗视觉风格可选，支持导出提示词去网页端生成或直接调用 API 生成，不满意或报错时可一键喂给模型迭代重写。

## V3.4 收发稳定性修复
1. **修复收件箱 `unknown encoding: unknown-8bit`**：升级 `decode_str()`，兼容 `unknown-8bit`、`gb2312`/`gbk`（自动按 `gb18030` 解码防乱码）及空响应保护。
2. **修复发件“显示成功却收不到/仅收到一封”隐患**：
   - 邮件格式升级为 `multipart/alternative`（附纯文本回退正文），补齐标准 `Date` 与 `Message-ID` 邮件头。
   - 检查 `server.sendmail()` 返回的部分拒收字典，不再静默误报成功。
   - 支持拆分 `email` 列内的多个邮箱地址，超时放宽至 45 秒并在断连/超时时自动重试 1 次。
   - 默认发送间隔调整为 10 秒（兼容输入 `0`），并兼容 `Email` / `EMAIL` / `邮箱` / `抄送` 列名。

## V3.5 Agent 强约束、提示词润色与多站点额度轮换升级
1. **4 种 Agent 模式代码级强制生效**：
   - `dedup`（严格去重）：后端与前端双层拦截已有公司，只新增新公司。
   - `verify`（核查/矫正已有）：将当前表格真实精简内容传给模型，**严禁新增任何新公司**，允许修正错误字段并支持 `clear_fields` 清空错字段。
   - `clean`（删除/清洗表格）：模型返回的 `delete_companies` 会**真实删除对应行**，同时拦截越权新增；表格行尾新增手动 `🗑️` 删除按钮。
   - `both`（核查 + 删除 + 拓展）：全功能协同。
2. **新增「✨ 润色提示词」按钮**：调用大模型 API 将口语化需求改写为符合当前模式约束的精准提示词（支持一键 `↩ 还原`）。
3. **API 调用与 JSON 容错加固**：兼容 `/v1`、`/v3`、`/v4`、`/v1beta/openai` 等各种官方及中转地址，自动过滤 `<think>...</think>` 思考块，修复尾逗号 JSON 与 `response_format` 不兼容报错。
4. **多站点爬虫 + 浏览器登录态 + 每日免费额度轮换**：
   - 支持配置与排序 `官网+Bing`、`爱企查`、`企查查`、`天眼查`、`国家企业信用公示`、`自定义站点`。
   - 每个站点记录每日已用次数/免费上限（跨天自动清零），超额或遇到限流提示自动切换下一站点。
   - 可选双击运行 `install_browser_crawler.bat`（Linux/macOS 运行 `./install_browser_crawler.sh`）安装 `playwright`，即可在持久化 Chrome/Edge 窗口中手动登录并复用 Cookie；遇到人机验证或登录墙时会暂停等待人工处理或一键切换站点。

## V3.6 真实浏览器自动化接入 Agent（Function Calling 工具调用版）
1. **将 Playwright 浏览器操作封装为标准 Agent Tools**：大模型在对话中可自主决策调用：
   - **静态联网工具**（免登录、无需 Playwright）：`search_web_bing`（带公司核心词过滤）、`fetch_url_static`（轻量提取邮箱/电话/联系页链接）。
   - **真实浏览器工具**（需安装可选组件 `playwright`）：`crawl_company_site`（查询爱企查/企查查/天眼查/国家公示/自定义站点并遵守每日免费额度）、`browser_open_url`、`browser_click`、`browser_fill_and_submit`、`browser_scroll`、`browser_get_state`。
2. **原生 Function Calling + JSON ReAct 自动回退**：兼容支持 `tools` 的模型（DeepSeek-chat / GPT-4o / Qwen / Claude 等）以及不支持原生 `tools` 的中转站/模型；自动保留推理模型的 `reasoning_content` 与 4 模式代码级强约束。
3. **异步任务轮询 + 实时工具轨迹 + 人工接管暂停**：
   - 新增 `/api/agent/tools`、`/api/agent/start`、`/api/agent/status/<id>`、`/api/agent/resume/<id>`、`/api/agent/stop/<id>`。
   - 聊天框内实时展示当前步数与工具调用轨迹（完成后折叠归档，不污染上下文），右下角「邮宝」同步进度。
   - 遇到登录墙或滑块验证时自动暂停，支持在界面点击 **「✅ 已完成，重试当前操作」 / 「⏭️ 跳过此步继续」 / 「⏹ 停止」**。
   - Agent 调用 `crawl_company_site` 会自动同步扣减并更新「传统爬虫」面板里的站点每日免费额度，日志同步写入实时 Console。

## V3.7 上下文清理修复、内联表格编辑、爬虫直连与 JSON 文件导入
1. **修复清空对话后上下文指示条残留问题**：`renderAgentChat()` 在空历史分支也会强制刷新 `renderContextMeter()` 与邮宝余额，并清空 `lastRawAgentPrompt` 与润色还原状态；在上下文条中透明展示「结果表 X 家 · 发件表 Y 家」，并新增 **`含发件表去重`** 开关。
2. **清理默认示例公司名称**：将爬虫占位提示、快捷芯片、工具描述及导出的 CSV 模板中的测试企业名称统一替换为 **`示例公司A` / `示例公司B`**。
3. **结果总表支持直接在线编辑**：每个单元格可直接点击输入、修改、删除并自动防抖保存；新增 **`＋ 新增一行` / `＋ 新增列` / 表头 `×` 删列 / 单行 `🕷️` 送爬虫**。
4. **打通表格 → 爬虫直连**：传统爬虫新增 **`📋 载入结果总表`** 与 **`📨 载入发件表格`**，结果总表新增 **`🕷️ 送去爬虫`**；文本框为空时点击开始爬取也会提示一键载入现有表格。改为按规范化公司名匹配行数据，避免删改行后错位。
5. **全流程支持直接选择 JSON 文件导入**：后端 `/parse-table` 原生支持 `.json`（兼容数组、包裹对象与 `delete_companies`）；`📥 导入/粘贴 JSON 结果` 弹窗新增 **`📂 选择 JSON / CSV / Excel 文件`**，且 `写信工作台`、`结果总表`、`传统爬虫` 全部支持直接选择 `.json` 文件。

## V3.8 验证暂停误跳过修复与批量产出/Token 优化
1. **多维度人机验证 / 登录弹窗检测（不再误判跳过）**：
   - 调整检测优先级为 **`人机验证 (captcha) → 登录墙/弹窗 (need_login) → 严格额度耗尽 (quota_exceeded)`**。
   - 移除页面导航栏常驻词（`"开通VIP"`、`"升级VIP"`、`"会员专享"`、`"免费查看次数"`），避免正常页面或验证页被提前误判为 `quota_exceeded` 而跳过。
   - 放宽验证与登录正文长度阈值，并新增 **URL/标题关键词、跨源 `iframe`（极验/腾讯防水墙/阿里云滑块/易盾/Cloudflare 等）与可见弹窗 DOM 选择器检测**，同时在打开空白页时增加二次等待。
   - Agent 工具条新增 **`疑似额度也暂停`** 可选开关，默认关闭；开启后遇到疑似额度提示也会暂停等你确认。
2. **修复「Token 暴涨但结果只出 1 家」**：
   - 新增 **`prune_old_tool_messages()`**：每步调大模型前自动将更早轮次的历史工具快照压缩为精简摘要（剥离过期的 22 条链接、输入框、按钮和大段正文），单次快照上限从 3,400 字符收紧至 2,000 字符，显著降低多步累计 Token 消耗。
   - 重构批量调研策略：在 `dedup` / `both` 模式下引导模型「先批量列出 >= N 家候选公司 → 再并行 tool_calls 核查 → 缺邮箱也先入表留空注明待补」，避免死磕第 1 家耗尽步数后只输出 1 条；默认最大步数从 `6` 调为 `8`（上限 `16`）。
   - 聊天摘要与黑色 Console 日志新增 **每步 Token 增量** 与 **目标 N 家 / 本轮实得 M 家** 统计。

## V3.9 Bing 精准爬虫重构、搜索框折叠抽屉与防调试模式登录修复
1. **彻底修复 Bing 静态爬虫找不到邮箱的问题**：
   - 新增 **`decode_bing_redirect_url()`**：自动解码 `bing.com/ck/a?...&u=a1<base64>` 跳转链接，不再被目录站过滤误杀，也不再卡在 Bing JS 跳转页。
   - 新增 **官网自动深挖流水线**：只要找到候选官网，自动抓取首页并追踪 `联系我们 / Contact / 关于 / About / 商务合作` 子页（最多 4 页），未发现联系子链时再探测 `/contact`、`/contact.html`、`/contactus`、`/about`。
   - 强化 **全页面邮箱提取（`extract_emails_from_html`）**：支持 `<a href="mailto:...">`、Cloudflare `data-cfemail` 加密邮箱、`[at]/(at)/（at）` 混淆写法，并按官网域名和商务前缀（`sales`/`info`/`bd`/`contact`/`ir`）智能排序。
   - 支持 **多模糊词组匹配**：单个词条支持用 `|` / `,` / `/` 填写多个模糊词（如 `联系我们 | 邮箱 | contact | mailto`），自动拆分多组短查询并辅以 `site:官网域名` 及 360 备用检索；可选开启「官网动态渲染兜底」处理 Vue/React 空壳页面。
2. **爬虫搜索框支持抽屉式折叠**：将「目标公司列表与自定义模糊词条」与「爬取站点、纯净登录与免费额度」封装为两个带实时摘要胶囊的折叠抽屉，并提供 **`↕ 一键收起搜索配置`**。
3. **彻底解决企查查登录失败的两大问题**：
   - **「请关闭调试模式再登录」**：点击 **`🔑 纯净登录`** 改为启动本机原生 Chrome/Edge（零 Playwright、零 `--enable-automation`、零调试端口）打开 `browser_profile/` 完成登录，并记录所用浏览器内核（Chrome/Edge 严格对齐避免 Cookie 加密不兼容）；Playwright 爬取启动时启用 `ignore_default_args=["--enable-automation"]`、`no_viewport=True` 与反检测注入脚本。
   - **`Page.goto: Target page, context or browser has been closed`**：新增 `_get_page()` 存活探测与 `_run_with_recovery()` 断连自动重建重试，并在纯净登录窗口未关闭时弹窗提示一键关闭保存 Cookie。

## V3.10 反调试拦截绕过（disable-devtool）与严格相关性校验（零乱填邮箱）
1. **彻底绕过企查查/爱企查「请关闭浏览器的调试窗口再访问页面！」**：
   - 该拦截源自网页端 `disable-devtool` 脚本利用 Playwright 的 CDP (`Runtime.enable`) 触发 `console.log`/`console.table` 序列化陷阱、`Function("debugger")` 定时陷阱与 `outerWidth` 差值检测，随后通过 `innerHTML` 重写页面。
   - V3.10 在 `BrowserWorker` 注入 5 层防护：
     1) 页面脚本执行前接管 `console.log/table/info/debug/dir/clear` 等方法为无副作用空函数（并伪装 `[native code]`），彻底消除 CDP 序列化陷阱；
     2) 拦截 `Function("debugger")` 定时反调试；
     3) 归一化 `window.outerWidth / outerHeight`；
     4) 拦截企图把 `innerHTML` / `document.write` 重写为「请关闭浏览器的调试窗口」的调用并屏蔽 `window.close()`；
     5) 通过 Playwright `context.route()` 拦截外部 `disable-devtool` / `devtools-detector` 脚本。
2. **杜绝 Bing 未抓到时乱填无关网站邮箱（如 `v.mail.163.com`）**：
   - 彻底移除 `[放宽匹配]`（不再保留不含企业核心词的无关搜索结果）；
   - 将企业核心词相关性过滤提前到提取摘要邮箱/电话之前，避免从被丢弃结果中漏提邮箱；
   - 封锁所有邮箱服务商与非企业门户（`126.com`、`163.com`、`yeah.net`、`188.com`、`mail.*`、`v.mail.*`、`vip.*`、`qiye.*` 等）以及门户客服邮箱（`kf@163.com`、`vip@188.com` 等）；
   - 官网联系页追踪严格锁定**同主域名**，移除宽泛的 `"mail"` 匹配词，杜绝跨站跳到 `v.mail.163.com`；
   - 新增**网页级企业相关性门禁（`page_matches_company`）**：抓取到的网页标题/正文必须实际提及目标企业核心词（如 `菁益医疗` / `菁益`），否则整页丢弃，绝不乱填他人邮箱。

## 一键整合打包脚本（含 Playwright 插件免安装分发）
为解决终端用户不会安装 Python / Playwright 的痛点，目录内新增 **`build_all_in_one.bat`**（Windows）与 **`build_all_in_one.sh`**（Linux/macOS）：
1. **模式 1：标准绿色免安装版（推荐，约 90–130 MB）**：将 Python 运行时、所有依赖与 **Playwright 插件及 Node 驱动** 打包为绿色目录并自动压缩成 `release\邮点多_V3.10_绿色免安装版.zip`；运行时自动复用用户电脑自带的 Edge/Chrome，启动快且无需任何安装步骤。
2. **模式 2：完全离线全量版（约 280–360 MB）**：连同 **离线 Chromium 浏览器内核 (`pw-browsers`)** 一并打包进绿色目录，`bridge_server.py` 与启动脚本均自动识别 `pw-browsers`，断网/无 Chrome 电脑也能开箱即用。
3. **模式 3：单文件 EXE 版（约 80–110 MB）**：打包为单个 `YouDianDuo.exe`（内置 Playwright 驱动，复用本机 Chrome/Edge）。
