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
| 写信工作台 | 可视化编辑、HTML 源码、AI 排版、格式检查和主题定制 |
| 企业调研 Agent | 自动搜索、爬取、核查、去重、补全和批量结果导出 |
| 传统爬虫 | 官网、Bing、企查查、爱企查、天眼查等站点采集 |
| 邮件收发 | SMTP 发件、IMAP 收件、草稿、已发送和收件箱 |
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

## Documentation

- [中文使用教程](docs/QUICKSTART.zh-CN.md)
- [English Quick Start](docs/QUICKSTART.en.md)
- [Version History](VersionList.md)
- [Contributing Guide](CONTRIBUTING.md)
- [Apache-2.0 License](LICENSE)
- [Trademark and Visual Asset Notice](TRADEMARKS.md)
