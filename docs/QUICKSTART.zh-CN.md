# EMailot 中文使用教程

## 1. 环境准备

推荐：

- Windows 10 / 11
- Chrome 或 Microsoft Edge
- Python 3.10+（从源码运行时）

## 2. 启动方式

### 方式 A：绿色免安装版

1. 解压完整 ZIP，不要在压缩包中直接运行。
2. 双击 `双击启动_邮点多.bat`。
3. 等待浏览器自动打开 `http://127.0.0.1:3789`。
4. 使用结束后关闭启动窗口即可停止服务。

首次企查查或爱企查爬取：

1. 点击站点旁的 `纯净登录`。
2. 在原生 Chrome / Edge 中完成登录。
3. 关闭登录窗口以保存 Cookie。
4. 再执行爬取任务。

### 方式 B：源码运行

```bat
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python bridge_server.py
```

安装浏览器组件：

```bat
python -m pip install playwright
python -m playwright install chromium
```

## 3. 写信工作台

1. 进入 **写信工作台**。
2. 导入或粘贴收件人表格。
3. 填写主题和邮件正文。
4. 切换可视化或 HTML 源码模式。
5. 使用格式检查确认标签和变量。
6. 使用测试邮箱发送一次。
7. 再执行批量发送。

## 4. 企业调研

1. 导入公司列表或输入目标公司。
2. 选择严格去重、核查、清洗或核查拓展模式。
3. 配置 LLM API、模型和最大步数。
4. 启用真实浏览器工具时，先登录目标站点并保存会话。
5. 检查结果中的官网、邮箱、电话和来源。
6. 导出 Excel / CSV。

## 5. 打包发布

```bat
build_all_in_one.bat
```

打包模式：

| 模式 | 说明 |
|---|---|
| 1 | Python、依赖和 Playwright 驱动的绿色免安装版 |
| 2 | 包含离线 Chromium 的全量绿色版 |
| 3 | 单文件 YouDianDuo.exe |

## 6. 安全与合规

- 首先使用测试邮箱和虚拟收件人。
- 不提交 API Key、SMTP/IMAP 密码或登录 Cookie。
- 大规模发送前确认收件人授权、退订机制、发送频率和本地法规。
- 不得用于垃圾邮件、钓鱼、诈骗、骚扰或未经授权的数据采集。
