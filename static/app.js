const BRIDGE_URL = "";

const state = {
  headers: ["公司", "email", "cc", "联系人", "备注"],
  rows: [],
  drafts: [],
  sent: [],
  inbox: [],
  researchHeaders: ["公司", "官网", "email", "cc", "联系人", "主营业务", "备注", "核查状态"],
  researchRows: [],
  agentHistory: [],
  crawlerRules: [
    { field: "email", keywords: "联系我们 | 邮箱 | contact | mailto" },
    { field: "官网", keywords: "官方网站 | 官网" },
    { field: "电话", keywords: "联系电话 | 客服电话 | 热线" },
    { field: "主营产品", keywords: "主营业务 | 核心产品 | 产品中心" },
  ],
  crawlerSites: [
    { id: "bing", name: "官网 + Bing 搜索", type: "静态免登录", enabled: true, quota: 999, used: 0, customUrl: "" },
    { id: "aiqicha", name: "爱企查", type: "浏览器登录态", enabled: false, quota: 20, used: 0, customUrl: "" },
    { id: "qcc", name: "企查查", type: "浏览器登录态", enabled: false, quota: 10, used: 0, customUrl: "" },
    { id: "tyc", name: "天眼查", type: "浏览器登录态", enabled: false, quota: 10, used: 0, customUrl: "" },
    { id: "gsxt", name: "国家企业信用公示", type: "浏览器/工商核验", enabled: false, quota: 15, used: 0, customUrl: "" },
    { id: "custom", name: "自定义站点", type: "浏览器/模板", enabled: false, quota: 20, used: 0, customUrl: "" },
  ],
  quotaDate: "",
  agentToolsConfig: { enableTools: true, enableWeb: true, enableBrowser: true, maxSteps: 8, pauseOnQuota: false },
  includeContactsInDedup: true,
  tokens: { prompt: 0, completion: 0, total: 0 },
  llm: { apiBase: "https://api.deepseek.com", model: "deepseek-chat", apiKey: "", ctxLimit: 64000 },
  lastPromptTokens: 0,
  settings: {
    email: "",
    senderName: "",
    authCode: "",
    interval: 3,
    smtp: "smtp.exmail.qq.com",
    imap: "imap.exmail.qq.com",
  },
};

let editorMode = "visual"; // visual | source
let lastLintErrors = [];
let crawlerImportedRows = []; // 如果导入了表格
let crawlerImportedMap = new Map(); // 按公司核心名索引，避免删改行后错位
let researchSaveTimer = null;
let crawlerStopFlag = false;
let promptModalCallback = null;

function switchView(viewName) {
  document.querySelectorAll(".view").forEach((v) => v.classList.remove("active"));
  const targetView = document.getElementById(`view-${viewName}`);
  if (targetView) targetView.classList.add("active");
  document.querySelectorAll(".nav-item").forEach((n) => n.classList.remove("active"));
  const navMatch = document.querySelector(`.nav-item[data-view="${viewName}"]`);
  if (navMatch) navMatch.classList.add("active");
}

async function loadState() {
  try {
    const raw = localStorage.getItem("ydd_web_v3_state") || localStorage.getItem("ydd_web_state");
    if (raw) {
      const parsed = JSON.parse(raw);
      Object.assign(state, parsed);
    }
  } catch (e) {
    console.warn("读取本地存储失败:", e);
  }
  if (!Array.isArray(state.crawlerRules) || !state.crawlerRules.length) {
    state.crawlerRules = [
      { field: "email", keywords: "联系我们 | 邮箱 | contact | mailto" },
      { field: "官网", keywords: "官方网站 | 官网" },
      { field: "电话", keywords: "联系电话 | 客服电话 | 热线" },
      { field: "主营产品", keywords: "主营业务 | 核心产品 | 产品中心" },
    ];
  }
  const todayStr = new Date().toISOString().slice(0, 10);
  if (!Array.isArray(state.crawlerSites) || !state.crawlerSites.length) {
    state.crawlerSites = [
      { id: "bing", name: "官网 + Bing 搜索", type: "静态免登录", enabled: true, quota: 999, used: 0, customUrl: "" },
      { id: "aiqicha", name: "爱企查", type: "浏览器登录态", enabled: false, quota: 20, used: 0, customUrl: "" },
      { id: "qcc", name: "企查查", type: "浏览器登录态", enabled: false, quota: 10, used: 0, customUrl: "" },
      { id: "tyc", name: "天眼查", type: "浏览器登录态", enabled: false, quota: 10, used: 0, customUrl: "" },
      { id: "gsxt", name: "国家企业信用公示", type: "浏览器/工商核验", enabled: false, quota: 15, used: 0, customUrl: "" },
      { id: "custom", name: "自定义站点", type: "浏览器/模板", enabled: false, quota: 20, used: 0, customUrl: "" },
    ];
  }
  if (state.quotaDate !== todayStr) {
    state.crawlerSites.forEach((s) => (s.used = 0));
    state.quotaDate = todayStr;
  }
  renderAll();
  checkBridge();
  if (!state.agentToolsConfig || typeof state.agentToolsConfig !== "object") {
    state.agentToolsConfig = { enableTools: true, enableWeb: true, enableBrowser: true, maxSteps: 8, pauseOnQuota: false };
  }
  renderAgentToolsConfig();
  checkBrowserEngine();
}

async function saveState() {
  try {
    localStorage.setItem("ydd_web_v3_state", JSON.stringify(state));
  } catch (e) {
    console.warn("保存本地存储失败（可能超出浏览器 localStorage 5MB 上限）:", e);
  }
  updateBadges();
}

function updateBadges() {
  document.getElementById("badge-contacts").textContent = state.rows.length;
  document.getElementById("badge-drafts").textContent = state.drafts.length;
  document.getElementById("badge-sent").textContent = state.sent.length;
  document.getElementById("badge-inbox").textContent = state.inbox.length;
  const pill = document.getElementById("sender-summary-pill");
  if (pill) {
    pill.textContent = state.settings.email
      ? (state.settings.senderName ? `${state.settings.senderName} <${state.settings.email}>` : state.settings.email)
      : "未配置发件邮箱";
  }
  const llmPill = document.getElementById("llm-summary-pill");
  if (llmPill) {
    llmPill.textContent = state.llm?.apiKey
      ? `${state.llm.model || "deepseek-chat"} · 已配置 Key`
      : "未配置 API Key";
  }
}

// 左侧导航切换
document.querySelectorAll(".nav-item[data-view]").forEach((btn) => {
  btn.addEventListener("click", () => switchView(btn.dataset.view));
});

// 新建群发邮件
document.getElementById("btn-new-mail").addEventListener("click", () => {
  switchView("workspace");
  const subj = document.getElementById("mail-subject");
  const current = getCurrentEmailHtml();
  if ((subj.value.trim() || current.trim()) && !confirm("是否新建一封空白群发邮件？（未保存的内容将被清空）")) {
    return;
  }
  subj.value = "";
  setEmailHtml("");
  document.getElementById("html-lint-result").hidden = true;
  subj.focus();
});

// 收件人表格：展开/收起切换
document.getElementById("btn-toggle-contacts-expand").addEventListener("click", (e) => {
  const sc = document.getElementById("contacts-table-scroll");
  const expanded = sc.classList.toggle("expanded");
  e.target.textContent = expanded ? "↕ 收起为3行" : "↕ 展开全部";
});

// 左下角：重连 & 打开后端目录
document.getElementById("btn-retry-bridge").addEventListener("click", async () => {
  const ok = await checkBridge();
  if (!ok) alert("暂未检测到本地服务，请先运行 start_backend.bat 启动后端。");
});
document.getElementById("btn-open-folder").addEventListener("click", async () => {
  try {
    const res = await fetch(`${BRIDGE_URL}/open-folder`, { method: "POST" });
    const json = await res.json();
    if (!json.ok) alert("打开目录失败：" + json.error);
  } catch {
    alert("本地服务未启动，请先运行 start_backend.bat。");
  }
});

// ================= 写信编辑器：可视化 ↔ HTML 源代码双模式 =================
function getCurrentEmailHtml() {
  if (editorMode === "source") {
    return document.getElementById("editor-source").value;
  }
  return document.getElementById("editor-body").innerHTML;
}

function setEmailHtml(html) {
  document.getElementById("editor-body").innerHTML = html;
  document.getElementById("editor-source").value = html;
}

function switchEditorMode(mode) {
  const visualEl = document.getElementById("editor-body");
  const sourceEl = document.getElementById("editor-source");
  const toolsEl = document.getElementById("visual-tools");
  const btnV = document.getElementById("btn-mode-visual");
  const btnS = document.getElementById("btn-mode-source");

  if (mode === "source" && editorMode !== "source") {
    sourceEl.value = visualEl.innerHTML;
    visualEl.hidden = true;
    sourceEl.hidden = false;
    toolsEl.hidden = true;
    btnV.classList.remove("active");
    btnS.classList.add("active");
    editorMode = "source";
  } else if (mode === "visual" && editorMode !== "visual") {
    visualEl.innerHTML = sourceEl.value;
    sourceEl.hidden = true;
    visualEl.hidden = false;
    toolsEl.hidden = false;
    btnS.classList.remove("active");
    btnV.classList.add("active");
    editorMode = "visual";
  }
}

document.getElementById("btn-mode-visual").addEventListener("click", () => switchEditorMode("visual"));
document.getElementById("btn-mode-source").addEventListener("click", () => switchEditorMode("source"));

// HTML 源代码格式检查器
function validateEmailHtml(html) {
  const errors = [];
  const warnings = [];
  if (!html || !html.trim()) {
    errors.push("邮件正文为空。");
    return { errors, warnings };
  }
  if (/<script[\s>]/i.test(html)) errors.push("包含 <script> 标签：绝大多数邮箱客户端会拦截或判为垃圾邮件。");
  if (/<iframe[\s>]/i.test(html)) errors.push("包含 <iframe> 标签：邮箱客户端不支持内嵌框架。");
  if (/<form[\s>]/i.test(html)) warnings.push("包含 <form> 表单标签：部分邮箱会禁用表单提交。");
  if (/<style[\s>]/i.test(html)) warnings.push("检测到 <style> 块：建议全部使用行内 style=\"...\" 以兼容 QQ/企业微信邮箱。");

  // 检查标签闭合（简易栈检查常见双标签）
  const voidTags = new Set(["br", "hr", "img", "input", "meta", "link", "area", "base", "col", "embed", "source", "track", "wbr"]);
  const tagRegex = /<\/?([a-zA-Z][a-zA-Z0-9]*)\b[^>]*>/g;
  const stack = [];
  let match;
  while ((match = tagRegex.exec(html)) !== null) {
    const full = match[0];
    const tag = match[1].toLowerCase();
    if (voidTags.has(tag) || full.endsWith("/>")) continue;
    if (full.startsWith("</")) {
      if (!stack.length || stack[stack.length - 1] !== tag) {
        errors.push(`标签闭合不匹配：遇到 </${tag}>，但期望闭合 <${stack[stack.length - 1] || "无"}>。`);
      } else {
        stack.pop();
      }
    } else {
      stack.push(tag);
    }
  }
  if (stack.length) {
    errors.push(`存在未闭合的 HTML 标签：${stack.map((t) => "<" + t + ">").join("、")}`);
  }

  // 检查 {变量} 是否存在于当前表格列
  const varMatches = html.match(/\{([^{}]+)\}/g) || [];
  const headerSet = new Set(state.headers.map((h) => h.trim()));
  varMatches.forEach((v) => {
    const k = v.slice(1, -1).trim();
    if (k && !headerSet.has(k) && !k.includes(":") && !k.includes(";")) {
      warnings.push(`变量占位符 ${v} 在当前收件人表格表头中未找到，发送时将保留原文。`);
    }
  });

  // 检查 Base64 图片体积
  const base64Imgs = html.match(/data:image\/[^"']+/g) || [];
  base64Imgs.forEach((b64, idx) => {
    if (b64.length > 1500000) {
      warnings.push(`第 ${idx + 1} 张内嵌图片体积较大（>${Math.round(b64.length / 1024)}KB），可能导致发信缓慢或被拒收。`);
    }
  });

  return { errors, warnings };
}

function runHtmlLintAndRender() {
  const html = getCurrentEmailHtml();
  const { errors, warnings } = validateEmailHtml(html);
  lastLintErrors = [...errors, ...warnings];
  const box = document.getElementById("html-lint-result");
  box.hidden = false;

  if (!errors.length && !warnings.length) {
    box.className = "lint-result ok";
    box.innerHTML = "✅ <b>HTML 源代码格式检查通过！</b> 标签闭合完整，符合企业微信及主流邮箱客户端排版规范。";
  } else if (errors.length) {
    box.className = "lint-result err";
    box.innerHTML =
      `<b>❌ 发现 ${errors.length} 处格式错误` +
      (warnings.length ? `，${warnings.length} 条兼容性警告` : "") +
      `</b>（可在上方 AI 排版助手点击「🔧 喂给模型修改」自动修复）：<ul>` +
      errors.map((e) => `<li>[错误] ${e}</li>`).join("") +
      warnings.map((w) => `<li>[警告] ${w}</li>`).join("") +
      `</ul>`;
  } else {
    box.className = "lint-result warn";
    box.innerHTML =
      `<b>⚠️ 格式基本有效，但有 ${warnings.length} 条建议：</b><ul>` +
      warnings.map((w) => `<li>${w}</li>`).join("") +
      `</ul>`;
  }
  return { errors, warnings };
}

document.getElementById("btn-lint-html").addEventListener("click", runHtmlLintAndRender);

// AI HTML 邮件排版助手（导出提示词 / API 生成 / 粘贴回来 / 迭代修改）
function buildHtmlEmailPrompt(mode) {
  const styleName = document.getElementById("ai-html-style").value;
  const req = document.getElementById("ai-html-req").value.trim();
  const feedback = document.getElementById("ai-html-feedback").value.trim();
  const currentHtml = getCurrentEmailHtml();
  const varsStr = state.headers.map((h) => `{${h}}`).join("、");

  if (mode === "revise") {
    const errText = lastLintErrors.length ? lastLintErrors.map((e) => `- ${e}`).join("\n") : "无明显语法报错";
    return `请帮我修改下面这段 HTML 商业邮件代码：
【目标视觉风格】：${styleName}
【修改意见】：${feedback || "优化视觉层次、字体大小与段落间距"}
【格式检查发现的问题】：
${errText}

【强制要求】：
1. 所有样式必须使用行内 CSS（inline style），禁止使用 <script>、<iframe> 或外部样式表。
2. 适配企业微信邮箱、QQ 邮箱、Outlook 与 Apple Mail，最大宽度建议 640px。
3. 完整保留原文意思及占位符变量（可用变量：${varsStr}）。
4. 只输出可直接粘贴使用的纯 HTML 代码。

【当前 HTML 代码】：
${currentHtml}`;
  }

  return `你是一位专业的 HTML 商业邮件视觉排版专家。请将下方邮件内容排版为【${styleName}】风格的精美 HTML 邮件。
${req ? `【我的额外要求】：${req}\n` : ""}【强制要求】：
1. 全部样式必须使用行内 CSS（inline style），禁止 <script>、<iframe> 和外部 CSS。
2. 适配企业微信邮箱、QQ 邮箱、Outlook、Apple Mail，最大宽度 640px，排版清晰大气。
3. 严禁篡改原文中的数字、联系方式、公司名以及模板变量（当前可用变量：${varsStr}）。
4. 只输出可直接粘贴到源代码模式的纯 HTML 代码。

【待排版的邮件正文】：
${document.getElementById("editor-body").innerText.trim() || currentHtml}`;
}

function openPromptModal({ title, desc, text, showConfirm, confirmText, showFilePicker = false, onConfirm }) {
  document.getElementById("prompt-modal-title").textContent = title;
  document.getElementById("prompt-modal-desc").textContent = desc;
  document.getElementById("prompt-modal-text").value = text || "";
  const confirmBtn = document.getElementById("btn-prompt-modal-confirm");
  confirmBtn.hidden = !showConfirm;
  if (confirmText) confirmBtn.textContent = confirmText;
  const fileLabel = document.getElementById("prompt-modal-file-label");
  const fileNameSpan = document.getElementById("prompt-modal-file-name");
  const fileInput = document.getElementById("prompt-modal-file-input");
  if (fileLabel) fileLabel.hidden = !showFilePicker;
  if (fileNameSpan) fileNameSpan.textContent = "";
  if (fileInput) fileInput.value = "";
  promptModalCallback = onConfirm || null;
  document.getElementById("prompt-modal").hidden = false;
}

document.getElementById("prompt-modal-file-input").addEventListener("change", async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  const nameSpan = document.getElementById("prompt-modal-file-name");
  const txtArea = document.getElementById("prompt-modal-text");
  const lower = (file.name || "").toLowerCase();
  try {
    if (lower.endsWith(".xlsx") || lower.endsWith(".xls")) {
      const formData = new FormData();
      formData.append("file", file);
      const res = await fetch(`${BRIDGE_URL}/parse-table`, { method: "POST", body: formData });
      const json = await res.json();
      if (!json.ok) return alert("表格解析失败：" + json.error);
      txtArea.value = JSON.stringify(json.rows || [], null, 2);
      if (nameSpan) nameSpan.textContent = `已加载 ${file.name}（${(json.rows || []).length} 条）`;
    } else {
      const content = await file.text();
      txtArea.value = content.replace(/^\uFEFF/, "");
      if (nameSpan) nameSpan.textContent = `已加载 ${file.name}（${Math.round(file.size / 1024 * 10) / 10} KB）`;
    }
  } catch (err) {
    alert("读取文件失败：" + err.message);
  }
  e.target.value = "";
});

document.getElementById("btn-close-prompt-modal").addEventListener("click", () => {
  document.getElementById("prompt-modal").hidden = true;
});
document.getElementById("btn-prompt-modal-copy").addEventListener("click", async () => {
  const txt = document.getElementById("prompt-modal-text").value;
  await navigator.clipboard.writeText(txt);
  alert("已复制到剪贴板！");
});
document.getElementById("btn-prompt-modal-confirm").addEventListener("click", () => {
  const txt = document.getElementById("prompt-modal-text").value;
  if (promptModalCallback) promptModalCallback(txt);
  document.getElementById("prompt-modal").hidden = true;
});

document.getElementById("btn-export-html-prompt").addEventListener("click", () => {
  openPromptModal({
    title: "📋 复制 HTML 邮件排版提示词（去其他 LLM 网页端使用）",
    desc: "复制下方提示词粘贴到 DeepSeek / ChatGPT / Gemini 网页端，生成 HTML 后点击「📥 粘贴外部 HTML 到源代码」即可导入并检查格式。",
    text: buildHtmlEmailPrompt("generate"),
    showConfirm: false,
  });
});

document.getElementById("btn-export-revise-prompt").addEventListener("click", () => {
  runHtmlLintAndRender();
  openPromptModal({
    title: "📋 复制 HTML 修改与修复提示词",
    desc: "已自动附带当前 HTML 源代码、你的修改意见以及格式检查报错，复制到网页端 LLM 修改后再粘贴回来即可。",
    text: buildHtmlEmailPrompt("revise"),
    showConfirm: false,
  });
});

document.getElementById("btn-paste-html-back").addEventListener("click", () => {
  openPromptModal({
    title: "📥 粘贴外部 LLM 生成的 HTML 源代码",
    desc: "将网页端 LLM 输出的 HTML 代码粘贴到下方，点击确认后将自动写入源代码模式并执行格式检查。",
    text: "",
    showConfirm: true,
    confirmText: "✅ 写入源代码并检查格式",
    onConfirm: (raw) => {
      const cleaned = raw.trim().replace(/^```(?:html)?\s*/i, "").replace(/\s*```$/, "").trim();
      setEmailHtml(cleaned);
      switchEditorMode("source");
      runHtmlLintAndRender();
    },
  });
});

async function callEmailHtmlApi(mode) {
  if (!state.llm?.apiKey) {
    switchView("research");
    document.getElementById("drawer-llm-config").open = true;
    return alert("请先在「AI调研Agent与爬虫 -> 大模型配置」中填写 API Key（或者点击「导出提示词」去网页端生成）。");
  }
  const styleName = document.getElementById("ai-html-style").value;
  const req = document.getElementById("ai-html-req").value.trim();
  const feedback = document.getElementById("ai-html-feedback").value.trim();
  const currentHtml = getCurrentEmailHtml();
  const plainText = document.getElementById("editor-body").innerText.trim();

  if (mode === "revise") runHtmlLintAndRender();

  const btn = document.getElementById(mode === "revise" ? "btn-revise-html-api" : "btn-gen-html-api");
  const origTxt = btn.textContent;
  btn.disabled = true;
  btn.textContent = "⏳ AI 排版中...";
  setPetBusy(mode === "revise" ? "AI修改HTML中" : "AI生成邮件HTML", 45, `正在调用 ${state.llm.model} 排版【${styleName}】...`, "排版中");

  try {
    const res = await fetch(`${BRIDGE_URL}/api/llm-email-html`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        ...state.llm,
        mode,
        styleName,
        content: (req ? `额外要求：${req}\n\n` : "") + (plainText || currentHtml),
        currentHtml,
        feedback,
        errors: lastLintErrors,
        availableVars: state.headers,
      }),
    });
    const json = await res.json();
    if (json.usage) { state.lastPromptTokens = json.usage.prompt_tokens || 0; addTokenUsage(json.usage); }
    if (!json.ok) {
      setPetIdle("AI 排版失败");
      alert("生成失败：" + json.error);
    } else {
      setEmailHtml(json.html);
      switchEditorMode("visual");
      const { errors } = runHtmlLintAndRender();
      setPetIdle(errors.length ? `排版完成，但检测到 ${errors.length} 处格式警告` : "HTML 邮件排版完成 ✨");
    }
  } catch (e) {
    setPetIdle("AI 请求失败");
    alert("请求失败：" + e.message);
  } finally {
    btn.disabled = false;
    btn.textContent = origTxt;
  }
}

document.getElementById("btn-gen-html-api").addEventListener("click", () => callEmailHtmlApi("generate"));
document.getElementById("btn-revise-html-api").addEventListener("click", () => callEmailHtmlApi("revise"));

// 所见即所得工具栏
document.querySelectorAll(".editor-toolbar button[data-cmd]").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.execCommand(btn.dataset.cmd, false, null);
    document.getElementById("editor-body").focus();
  });
});
document.getElementById("fore-color").addEventListener("input", (e) => document.execCommand("foreColor", false, e.target.value));
document.getElementById("hilite-color").addEventListener("input", (e) => document.execCommand("hiliteColor", false, e.target.value));
document.getElementById("font-size-select").addEventListener("change", (e) => document.execCommand("fontSize", false, e.target.value));

function insertImageDataUrl(dataUrl) {
  if (editorMode === "source") {
    const src = document.getElementById("editor-source");
    src.value += `\n<img src="${dataUrl}" style="max-width:100%;height:auto;" />`;
  } else {
    const editor = document.getElementById("editor-body");
    editor.focus();
    document.execCommand("insertHTML", false, `<img src="${dataUrl}" style="max-width:100%;height:auto;" />`);
  }
}
document.getElementById("img-file-input").addEventListener("change", (e) => {
  const file = e.target.files[0];
  if (!file) return;
  const reader = new FileReader();
  reader.onload = (ev) => insertImageDataUrl(ev.target.result);
  reader.readAsDataURL(file);
  e.target.value = "";
});
document.getElementById("btn-insert-img-url").addEventListener("click", () => {
  const url = prompt("请输入图片 URL（例如 https://...）:");
  if (url && url.trim()) insertImageDataUrl(url.trim());
});
document.getElementById("editor-body").addEventListener("paste", (e) => {
  const items = e.clipboardData?.items || [];
  for (const item of items) {
    if (item.type.startsWith("image/")) {
      e.preventDefault();
      const file = item.getAsFile();
      const reader = new FileReader();
      reader.onload = (ev) => insertImageDataUrl(ev.target.result);
      reader.readAsDataURL(file);
      break;
    }
  }
});

// 变量胶囊
function renderVarChips() {
  const wrap = document.getElementById("var-chips");
  wrap.innerHTML = "";
  state.headers.forEach((col) => {
    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = "chip";
    chip.textContent = `{${col}}`;
    chip.addEventListener("click", () => {
      if (editorMode === "source") {
        const src = document.getElementById("editor-source");
        const start = src.selectionStart;
        src.value = src.value.slice(0, start) + `{${col}}` + src.value.slice(src.selectionEnd);
        src.focus();
      } else {
        const editor = document.getElementById("editor-body");
        editor.focus();
        document.execCommand("insertText", false, `{${col}}`);
      }
    });
    wrap.appendChild(chip);
  });
}

function applyVars(tpl, rowObj) {
  return tpl.replace(/\{([^{}]+)\}/g, (match, key) => {
    const k = key.trim();
    return Object.prototype.hasOwnProperty.call(rowObj, k) ? rowObj[k] : match;
  });
}

// 导出发件模板
document.getElementById("btn-export-tpl").addEventListener("click", () => {
  const cols = state.headers.length ? state.headers : ["公司", "email", "cc", "联系人"];
  const makeRow = (name, mail, cc) => cols.map((c) => {
    if (c === "email") return mail;
    if (c === "cc") return cc;
    if (c === "公司") return name;
    return "";
  }).join(",");
  const csv = "\uFEFF" + cols.join(",") + "\n"
    + makeRow("示例公司A", "contact-a@example.com", "manager-a@example.com") + "\n"
    + makeRow("示例公司B", "contact-b@example.com", "") + "\n";
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "邮点多_自由填写模板.csv";
  a.click();
});

// 导入收件人表格
document.getElementById("table-file-input").addEventListener("change", async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  const formData = new FormData();
  formData.append("file", file);
  try {
    const res = await fetch(`${BRIDGE_URL}/parse-table`, { method: "POST", body: formData });
    const json = await res.json();
    if (!json.ok) return alert("表格解析失败：" + json.error);
    state.headers = json.headers || [];
    state.rows = json.rows || [];
    await saveState();
    renderTable();
    renderVarChips();
    renderContextMeter();
  } catch (err) {
    alert("上传解析失败，请确认本地后端已启动：" + err.message);
  }
  e.target.value = "";
});

document.getElementById("btn-clear-contacts").addEventListener("click", async () => {
  if (state.rows.length && !confirm("确定清空当前收件人表格吗？")) return;
  state.rows = [];
  await saveState();
  renderTable();
  renderContextMeter();
  updateAgentModeHint();
});

function renderTable() {
  const thead = document.querySelector("#contacts-table thead");
  const tbody = document.querySelector("#contacts-table tbody");
  thead.innerHTML = "<tr>" + state.headers.map((h) => `<th>${h}</th>`).join("") + "</tr>";
  tbody.innerHTML = state.rows
    .slice(0, 200)
    .map((r) => "<tr>" + state.headers.map((h) => `<td>${r[h] || ""}</td>`).join("") + "</tr>")
    .join("");
  const hint = document.getElementById("contacts-preview-hint");
  if (hint) {
    hint.textContent = state.rows.length > 0
      ? `共 ${state.rows.length} 条（可上下/左右滑动，点击右侧展开全部）`
      : "支持 .xlsx / .xls / .csv / .tsv";
  }
}

// 预览首封
document.getElementById("btn-preview").addEventListener("click", () => {
  const sampleRow = state.rows[0] || {};
  const subj = applyVars(document.getElementById("mail-subject").value, sampleRow);
  const html = applyVars(getCurrentEmailHtml(), sampleRow);
  document.getElementById("preview-meta").innerHTML =
    `<b>收件人：</b>${sampleRow.email || "(未导入表格，显示原文)"} &nbsp;|&nbsp; <b>抄送：</b>${sampleRow.cc || "无"}<br><b>主题：</b>${subj}`;
  document.getElementById("preview-content").innerHTML = html;
  document.getElementById("preview-modal").hidden = false;
});
document.getElementById("btn-close-preview").addEventListener("click", () => {
  document.getElementById("preview-modal").hidden = true;
});

// 草稿箱
document.getElementById("btn-save-draft").addEventListener("click", async () => {
  const draft = {
    id: Date.now(),
    subject: document.getElementById("mail-subject").value || "(无主题草稿)",
    html: getCurrentEmailHtml(),
    time: new Date().toLocaleString(),
  };
  state.drafts.unshift(draft);
  await saveState();
  renderDrafts();
  setPetIdle("草稿已保存 📝");
});

function renderDrafts() {
  const el = document.getElementById("drafts-list");
  if (!state.drafts.length) {
    el.innerHTML = `<div class="card" style="color:#64748b">暂无草稿</div>`;
    return;
  }
  el.innerHTML = state.drafts
    .map(
      (d) => `<div class="list-item">
        <div><div class="list-item-title">${d.subject}</div><div class="list-item-meta">${d.time}</div></div>
        <div>
          <button class="btn btn-secondary btn-sm" data-load-draft="${d.id}">继续编辑</button>
          <button class="btn btn-ghost btn-sm" data-del-draft="${d.id}">删除</button>
        </div>
      </div>`
    )
    .join("");
  el.querySelectorAll("[data-load-draft]").forEach((b) =>
    b.addEventListener("click", () => {
      const d = state.drafts.find((x) => String(x.id) === b.dataset.loadDraft);
      if (!d) return;
      document.getElementById("mail-subject").value = d.subject;
      setEmailHtml(d.html);
      switchView("workspace");
    })
  );
  el.querySelectorAll("[data-del-draft]").forEach((b) =>
    b.addEventListener("click", async () => {
      state.drafts = state.drafts.filter((x) => String(x.id) !== b.dataset.delDraft);
      await saveState();
      renderDrafts();
    })
  );
}

// 已发送
document.getElementById("btn-clear-sent").addEventListener("click", async () => {
  state.sent = [];
  await saveState();
  renderSent();
});
function renderSent() {
  const el = document.getElementById("sent-list");
  if (!state.sent.length) {
    el.innerHTML = `<div class="card" style="color:#64748b">暂无发送记录</div>`;
    return;
  }
  el.innerHTML = state.sent
    .map(
      (s) => `<div class="list-item">
        <div>
          <div class="list-item-title">${s.subject}</div>
          <div class="list-item-meta">收件人：${s.to} ｜ 抄送：${s.cc || "无"} ｜ ${s.time}</div>
        </div>
        <span class="${s.ok ? "tag-ok" : "tag-err"}">${s.ok ? "已发送" : "失败: " + s.error}</span>
      </div>`
    )
    .join("");
}

// 邮箱设置保存
document.getElementById("btn-save-settings").addEventListener("click", async () => {
  state.settings = {
    email: document.getElementById("cfg-email").value.trim(),
    senderName: document.getElementById("cfg-sender-name").value.trim(),
    authCode: document.getElementById("cfg-auth").value.trim(),
    interval: document.getElementById("cfg-interval").value === "" ? 10 : Number(document.getElementById("cfg-interval").value),
    smtp: document.getElementById("cfg-smtp").value.trim(),
    imap: document.getElementById("cfg-imap").value.trim(),
  };
  await saveState();
  document.getElementById("drawer-settings").open = false;
  setPetIdle("发件邮箱设置已保存 ✅");
});

function renderSettings() {
  document.getElementById("cfg-email").value = state.settings.email || "";
  document.getElementById("cfg-sender-name").value = state.settings.senderName || "";
  document.getElementById("cfg-auth").value = state.settings.authCode || "";
  document.getElementById("cfg-interval").value = state.settings.interval ?? 3;
  document.getElementById("cfg-smtp").value = state.settings.smtp || "smtp.exmail.qq.com";
  document.getElementById("cfg-imap").value = state.settings.imap || "imap.exmail.qq.com";
}

async function checkBridge() {
  try {
    const res = await fetch(`${BRIDGE_URL}/health`);
    if (res.ok) {
      document.getElementById("bridge-dot").classList.add("online");
      document.getElementById("bridge-status").textContent = "本地服务已就绪";
      return true;
    }
  } catch {}
  document.getElementById("bridge-dot").classList.remove("online");
  document.getElementById("bridge-status").textContent = "本地服务未连接";
  return false;
}

// 批量发送
document.getElementById("btn-send-batch").addEventListener("click", async () => {
  if (!state.rows.length) return alert("请先点击上方「⬆ 导入表格」导入收件人名单！");
  if (!state.settings.email || !state.settings.authCode) {
    document.getElementById("drawer-settings").open = true;
    return alert("请先展开「发件邮箱」填写发件邮箱和客户端专用密码！");
  }
  if (!(await checkBridge())) return alert("请先运行 start_backend 启动本地服务！");

  const subjTpl = document.getElementById("mail-subject").value;
  const htmlTpl = getCurrentEmailHtml();
  const sendBtn = document.getElementById("btn-send-batch");
  sendBtn.disabled = true;
  sendBtn.textContent = "⏳ 发送中...";
  let okCount = 0;
  let failCount = 0;

  setPetBusy("批量发信中", 0, `准备发送 ${state.rows.length} 封邮件...`, "0%");

  for (let i = 0; i < state.rows.length; i++) {
    const row = state.rows[i];
    const to = (row.email || row.Email || row.EMAIL || row["邮箱"] || "").trim();
    const cc = (row.cc || row.CC || row.Cc || row["抄送"] || "").trim();
    const subject = applyVars(subjTpl, row);
    const html = applyVars(htmlTpl, row);

    let ok = false;
    let error = "";
    let messageId = "";
    try {
      const res = await fetch(`${BRIDGE_URL}/send`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...state.settings, to, cc, subject, html }),
      });
      const json = await res.json();
      ok = json.ok;
      error = json.error || "";
      messageId = json.message_id || "";
    } catch (e) {
      error = e.message;
    }

    if (ok) okCount++; else failCount++;
    state.sent.unshift({ to, cc, subject, ok, error, messageId, time: new Date().toLocaleString() });
    const pct = Math.round(((i + 1) / state.rows.length) * 100);
    setPetBusy("批量发信中", pct, `进度 ${i + 1}/${state.rows.length} — ${to} (${ok ? "成功" : "失败"})`, `${pct}%`);
    await saveState();
    renderSent();

    if (i < state.rows.length - 1 && state.settings.interval > 0) {
      await new Promise((r) => setTimeout(r, state.settings.interval * 1000));
    }
  }
  sendBtn.disabled = false;
  sendBtn.textContent = "🚀 开始批量发送";
  setPetIdle(`发信完成！成功 ${okCount} / 失败 ${failCount}`);
  alert(`批量发送完成！\n\n总计：${state.rows.length} 封\n成功：${okCount} 封\n失败：${failCount} 封\n\n可前往左侧「已发送」查看每封明细。`);
});

// 同步收件箱
document.getElementById("btn-refresh-inbox").addEventListener("click", async () => {
  if (!(await checkBridge())) return alert("请先启动本地服务");
  if (!state.settings.email || !state.settings.authCode) {
    switchView("workspace");
    document.getElementById("drawer-settings").open = true;
    return alert("请先填写发件邮箱与客户端专用密码");
  }
  const btn = document.getElementById("btn-refresh-inbox");
  btn.disabled = true;
  btn.textContent = "⏳ 同步中...";
  try {
    const res = await fetch(`${BRIDGE_URL}/inbox`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(state.settings),
    });
    const json = await res.json();
    if (!json.ok) return alert("收件箱读取失败：" + json.error);
    state.inbox = json.messages || [];
    await saveState();
    renderInbox();
    setPetIdle(`收件箱已同步 (${state.inbox.length} 封)`);
  } finally {
    btn.disabled = false;
    btn.textContent = "↻ 同步收件箱";
  }
});

function renderInbox() {
  const el = document.getElementById("inbox-list");
  if (!state.inbox.length) {
    el.innerHTML = `<div class="card" style="color:#64748b">暂无同步邮件，点击右上角「同步收件箱」</div>`;
    return;
  }
  el.innerHTML = state.inbox
    .map(
      (m) => `<div class="list-item">
        <div>
          <div class="list-item-title">${m.subject}</div>
          <div class="list-item-meta">发件人：${m.from} ｜ ${m.date}</div>
        </div>
        ${m.subject.includes("退信") || m.subject.includes("Undelivered") ? `<span class="tag-err">退信提醒</span>` : ""}
      </div>`
    )
    .join("");
}

// ================= 悬浮飞翼小信使「邮宝」 =================
const petBall = document.getElementById("pet-ball");
const petPanel = document.getElementById("pet-panel");
const petBubble = document.getElementById("pet-bubble");
const petBadge = document.getElementById("pet-badge");
let petBusy = false;

const IDLE_LINES = [
  "嗨！我是邮宝，点我看进度和 Token~",
  "写信支持 HTML 源代码 + 格式检查哦 ✨",
  "试试 AI 调研 Agent，自动去重找公司！",
  "传统爬虫支持自由定制词条 + 实时 Console~",
  "挥挥小翅膀，随时准备起飞 🕊️",
];

function setPetBusy(taskName, pct, detail, badgeText) {
  petBusy = true;
  petBall.classList.remove("idle", "wiggle");
  petBall.classList.add("busy");
  petBadge.textContent = badgeText || `${pct}%`;
  petBubble.textContent = `${taskName}: ${badgeText || pct + "%"}`;
  document.getElementById("pet-task-name").textContent = taskName;
  document.getElementById("pet-progress-fill").style.width = `${pct}%`;
  document.getElementById("pet-task-detail").textContent = detail;
}

function setPetIdle(summaryText) {
  petBusy = false;
  petBall.classList.remove("busy");
  petBall.classList.add("idle");
  petBadge.textContent = "空闲";
  if (summaryText) {
    petBubble.textContent = summaryText;
    document.getElementById("pet-task-name").textContent = "已完成";
    document.getElementById("pet-progress-fill").style.width = "100%";
    document.getElementById("pet-task-detail").textContent = summaryText;
  }
}

function addTokenUsage(usage) {
  state.tokens.prompt = (state.tokens.prompt || 0) + (usage.prompt_tokens || 0);
  state.tokens.completion = (state.tokens.completion || 0) + (usage.completion_tokens || 0);
  state.tokens.total = (state.tokens.total || 0) + (usage.total_tokens || 0);
  renderTokens();
  saveState();
}

function renderTokens() {
  document.getElementById("tk-prompt").textContent = state.tokens.prompt || 0;
  document.getElementById("tk-completion").textContent = state.tokens.completion || 0;
  document.getElementById("tk-total").textContent = state.tokens.total || 0;
}

petBall.addEventListener("click", () => {
  petPanel.hidden = !petPanel.hidden;
});
document.getElementById("btn-close-pet").addEventListener("click", () => {
  petPanel.hidden = true;
});
document.getElementById("btn-reset-tokens").addEventListener("click", async () => {
  state.tokens = { prompt: 0, completion: 0, total: 0 };
  await saveState();
  renderTokens();
});

setInterval(() => {
  if (petBusy) return;
  petBubble.textContent = IDLE_LINES[Math.floor(Math.random() * IDLE_LINES.length)];
  petBall.classList.add("wiggle");
  setTimeout(() => petBall.classList.remove("wiggle"), 600);
}, 9000);

// ================= AI 调研 Agent 框架 & 传统爬虫 =================
document.querySelectorAll(".rtab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".rtab").forEach((t) => t.classList.remove("active"));
    document.querySelectorAll(".rtab-panel").forEach((p) => p.classList.remove("active"));
    tab.classList.add("active");
    document.getElementById(`rtab-${tab.dataset.rtab}`).classList.add("active");
  });
});

const MODEL_CTX_PRESETS = {
  "deepseek-chat": 64000,
  "deepseek-reasoner": 64000,
  "gpt-4o-mini": 128000,
  "gpt-4o": 128000,
  "claude-3-5-sonnet-20241022": 200000,
  "qwen-plus": 128000,
  "gemini-2.5-flash": 1000000,
};

function renderLLMConfig() {
  const base = state.llm?.apiBase || "https://api.deepseek.com";
  const model = state.llm?.model || "deepseek-chat";
  const ctxLimit = Number(state.llm?.ctxLimit || MODEL_CTX_PRESETS[model] || 64000);
  document.getElementById("llm-base").value = base;
  document.getElementById("llm-model").value = model;
  document.getElementById("llm-ctx-limit").value = ctxLimit;
  document.getElementById("llm-key").value = state.llm?.apiKey || "";

  const sel = document.getElementById("llm-model-select");
  if (Array.from(sel.options).some((o) => o.value === model)) {
    sel.value = model;
  } else {
    sel.value = "__custom__";
  }
  renderContextMeter();
}

document.getElementById("llm-model-select").addEventListener("change", (e) => {
  const val = e.target.value;
  if (val !== "__custom__") {
    document.getElementById("llm-model").value = val;
    if (MODEL_CTX_PRESETS[val]) {
      document.getElementById("llm-ctx-limit").value = MODEL_CTX_PRESETS[val];
    }
  }
});

document.getElementById("btn-fetch-models").addEventListener("click", async () => {
  const apiBase = document.getElementById("llm-base").value.trim();
  const apiKey = document.getElementById("llm-key").value.trim();
  if (!apiKey) return alert("请先填写 API Key 再拉取可用模型！");
  const btn = document.getElementById("btn-fetch-models");
  btn.disabled = true;
  btn.textContent = "⏳";
  try {
    const res = await fetch(`${BRIDGE_URL}/api/llm-models`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ apiBase, apiKey }),
    });
    const json = await res.json();
    if (!json.ok) return alert("拉取模型失败：" + json.error);
    const sel = document.getElementById("llm-model-select");
    const current = document.getElementById("llm-model").value.trim();
    sel.innerHTML = json.models.map((m) => `<option value="${m}">${m}</option>`).join("") + `<option value="__custom__">自定义模型名称...</option>`;
    if (json.models.includes(current)) {
      sel.value = current;
    } else if (json.models.length) {
      sel.value = json.models[0];
      document.getElementById("llm-model").value = json.models[0];
    }
    setPetIdle(`已拉取 ${json.models.length} 个可用模型 🤖`);
  } catch (e) {
    alert("拉取模型异常：" + e.message);
  } finally {
    btn.disabled = false;
    btn.textContent = "🔄 拉取";
  }
});

document.getElementById("btn-save-llm").addEventListener("click", async () => {
  state.llm = {
    apiBase: document.getElementById("llm-base").value.trim(),
    model: document.getElementById("llm-model").value.trim() || "deepseek-chat",
    apiKey: document.getElementById("llm-key").value.trim(),
    ctxLimit: Number(document.getElementById("llm-ctx-limit").value || 64000),
  };
  await saveState();
  renderContextMeter();
  document.getElementById("drawer-llm-config").open = false;
  setPetIdle(`已切换模型：${state.llm.model}`);
});

function estimateTokens(str) {
  if (!str) return 0;
  let cn = 0;
  let other = 0;
  for (const ch of str) {
    if (ch.charCodeAt(0) > 127) cn++;
    else other++;
  }
  return Math.ceil(cn * 1.5 + other / 4);
}

function getTableCompanyNames(arr) {
  const names = new Set();
  (arr || []).forEach((r) => {
    if (!r || typeof r !== "object") return;
    const c = r["公司"] || r["公司名称"] || r["企业名称"] || Object.values(r)[0] || "";
    if (c && String(c).trim()) names.add(String(c).trim());
  });
  return Array.from(names);
}

function getExistingCompanyNames() {
  const names = new Set(getTableCompanyNames(state.researchRows));
  if (state.includeContactsInDedup !== false) {
    getTableCompanyNames(state.rows).forEach((n) => names.add(n));
  }
  return Array.from(names);
}

function renderContextMeter() {
  const model = state.llm?.model || "deepseek-chat";
  const limit = Math.max(4000, Number(state.llm?.ctxLimit || 64000));
  const validMsgs = (state.agentHistory || []).filter((m) => m.content && !m.content.startsWith("❌"));
  const activeMsgs = validMsgs.slice(-10);

  const researchNames = getTableCompanyNames(state.researchRows);
  const contactNames = getTableCompanyNames(state.rows);
  const refNames = getExistingCompanyNames();

  const chkInc = document.getElementById("chk-include-contacts-dedup");
  if (chkInc) chkInc.checked = state.includeContactsInDedup !== false;

  const refEl = document.getElementById("ctx-table-ref");
  if (refEl) {
    refEl.textContent = `引用名单：结果表 ${researchNames.length} 家 · 发件表 ${contactNames.length} 家（实际注入 ${refNames.length} 家）`;
  }

  let usedTokens = 0;
  if (validMsgs.length > 0) {
    const existingNamesStr = refNames.slice(0, 80).join("、");
    let estUsed = 450 + estimateTokens(existingNamesStr);
    activeMsgs.forEach((m) => (estUsed += estimateTokens(m.content)));
    usedTokens = state.lastPromptTokens > 0 ? Math.max(state.lastPromptTokens, estUsed) : estUsed;
  }

  const usedPct = Math.min(100, (usedTokens / limit) * 100);
  const remainPct = Math.max(0, 100 - usedPct);

  const cls = remainPct < 15 ? "ctx-danger" : remainPct < 35 ? "ctx-warn" : "ctx-ok";
  const barColor = remainPct < 15 ? "#e03131" : remainPct < 35 ? "#f08c00" : "#20c997";

  const modelTag = document.getElementById("ctx-model-tag");
  const msgCount = document.getElementById("ctx-msg-count");
  const balText = document.getElementById("ctx-balance-text");
  const barFill = document.getElementById("ctx-bar-fill");
  const petCtx = document.getElementById("pet-ctx-balance");

  if (modelTag) modelTag.innerHTML = `🧠 当前模型：<strong>${model}</strong>`;
  if (msgCount) msgCount.innerHTML = `有效上下文：<strong>${activeMsgs.length} / 10</strong> 条（共 ${validMsgs.length} 条）`;
  if (balText) balText.innerHTML = `上下文余额：<strong class="${cls}">${remainPct.toFixed(1)}%</strong>（已用 ${usedTokens.toLocaleString()} / ${limit.toLocaleString()} tokens）`;
  if (barFill) {
    barFill.style.width = `${usedPct.toFixed(1)}%`;
    barFill.style.background = barColor;
  }
  if (petCtx) petCtx.textContent = `${remainPct.toFixed(1)}% (${usedTokens.toLocaleString()}/${limit.toLocaleString()})`;
}

document.getElementById("chk-include-contacts-dedup").addEventListener("change", (e) => {
  state.includeContactsInDedup = e.target.checked;
  saveState();
  renderContextMeter();
});

function renderAgentChat() {
  const box = document.getElementById("agent-chat-box");
  if (!state.agentHistory.length) {
    box.innerHTML = `<div class="chat-msg assistant">
      <div class="chat-role">🤖 调研 Agent</div>
      <div class="chat-bubble">你好！当前对话历史已清空。我是你的专属企业调研 Agent，会按上方模式读取当前表格名单（是否包含写信工作台的发件表可通过「含发件表去重」勾选控制）。你可以直接发消息调用 API / 浏览器工具，或导入 JSON/表格文件。</div>
    </div>`;
    renderContextMeter(); // 修复：空对话时也必须刷新上下文指示条与邮宝余额！
    return;
  }
  const totalLen = state.agentHistory.length;
  const activeStart = Math.max(0, totalLen - 10);
  box.innerHTML = state.agentHistory
    .map((m, idx) => {
      const inCtx = idx >= activeStart && !m.content.startsWith("❌");
      const tag = inCtx
        ? `<span class="ctx-tag in">● 在上下文中</span>`
        : `<span class="ctx-tag out">○ 已滑出上下文</span>`;
      const traceHtml = (m.role === "assistant" && Array.isArray(m.toolTrace) && m.toolTrace.length)
        ? buildToolTraceDetailsHtml(m.toolTrace, m.engineMode)
        : "";
      return `<div class="chat-msg ${m.role} ${inCtx ? "" : "out-of-ctx"}">
        <div class="chat-role">${m.role === "user" ? "👤 你" : "🤖 调研 Agent"}${tag}</div>
        <div class="chat-bubble">${escapeHtmlSimple(m.content)}${traceHtml}</div>
      </div>`;
    })
    .join("");
  box.scrollTop = box.scrollHeight;
  renderContextMeter();
}

document.querySelectorAll(".agent-quick").forEach((chip) => {
  chip.addEventListener("click", () => {
    const inp = document.getElementById("agent-input");
    inp.value = chip.dataset.prompt;
    inp.focus();
  });
});

document.getElementById("btn-clear-chat").addEventListener("click", async () => {
  if (typeof activeAgentJobId !== "undefined" && activeAgentJobId) {
    try { await fetch(`${BRIDGE_URL}/api/agent/stop/${activeAgentJobId}`, { method: "POST" }); } catch {}
    if (typeof finishAgentUi === "function") finishAgentUi();
  }
  state.agentHistory = [];
  state.lastPromptTokens = 0;
  lastRawAgentPrompt = "";
  const undoBtn = document.getElementById("btn-undo-polish");
  if (undoBtn) undoBtn.hidden = true;
  await saveState();
  renderAgentChat();
  setPetIdle("对话上下文已清零（表格名单独立保留）");
});

let lastRawAgentPrompt = "";

function normCompanyKey(s) {
  let t = String(s || "").replace(/[\s\(\)（）·\-\_]+/g, "").toLowerCase();
  for (const suf of ["股份有限公司", "有限责任公司", "有限公司", "集团", "科技", "公司"]) {
    if (t.endsWith(suf) && t.length > suf.length + 1) {
      t = t.slice(0, -suf.length);
      break;
    }
  }
  return t;
}

function updateAgentModeHint() {
  const mode = document.getElementById("agent-check-mode").value;
  const bar = document.getElementById("agent-mode-hint");
  const countInp = document.getElementById("agent-count");
  if (!bar) return;
  const map = {
    dedup: { cls: "mode-hint-bar", txt: "当前策略：严格去重 — 只允许新增未出现在表格中的公司，代码层自动拦截重复公司。", disableCount: false },
    verify: { cls: "mode-hint-bar verify", txt: "当前策略：核查/矫正已有 — 严禁新增人数，只会修正或清空已有表格中对应公司的字段。", disableCount: true },
    clean: { cls: "mode-hint-bar clean", txt: "当前策略：删除/清洗表格 — 严禁新增，模型返回的 delete_companies 将直接从下方表格删除。", disableCount: true },
    both: { cls: "mode-hint-bar both", txt: "当前策略：核查 + 删除 + 拓展 — 支持修正字段、删除指定公司并新增新企业。", disableCount: false },
  };
  const info = map[mode] || map.dedup;
  bar.className = info.cls;
  bar.textContent = info.txt;
  if (countInp) countInp.disabled = info.disableCount;
}
document.getElementById("agent-check-mode").addEventListener("change", updateAgentModeHint);

function applyResearchChanges(newHeaders, newRows, options = {}) {
  const {
    overwriteAll = false,        // 爬虫模式：未命中字段也覆盖为空
    overwriteNonEmpty = false,   // Agent verify/clean/both：非空值可修正旧错误字段
    allowAdd = true,             // verify/clean 必须为 false，严禁添加新公司
    deleteCompanies = [],        // 要删除的公司名称列表
  } = options;

  const cleanHeaders = (newHeaders || []).filter((h) => h && h !== "__clear_fields__");
  const headerSet = new Set([...state.researchHeaders, ...cleanHeaders]);
  state.researchHeaders = Array.from(headerSet);

  // 1. 先执行删除操作
  let deleted = 0;
  if (Array.isArray(deleteCompanies) && deleteCompanies.length) {
    const delSet = new Set(deleteCompanies.map((c) => normCompanyKey(c)).filter(Boolean));
    const before = state.researchRows.length;
    state.researchRows = state.researchRows.filter((r) => {
      const k = normCompanyKey(r["公司"] || r["公司名称"] || "");
      return !(k && delSet.has(k));
    });
    deleted = before - state.researchRows.length;
  }

  // 2. 重建索引后执行更新或新增
  const idxMap = new Map();
  state.researchRows.forEach((r, idx) => {
    const key = normCompanyKey(r["公司"] || r["公司名称"] || "");
    if (key) idxMap.set(key, idx);
  });

  let added = 0;
  let updated = 0;
  let skippedNew = 0;

  (newRows || []).forEach((nr) => {
    if (!nr || typeof nr !== "object") return;
    const clearFields = Array.isArray(nr["__clear_fields__"]) ? nr["__clear_fields__"] : [];
    const key = normCompanyKey(nr["公司"] || nr["公司名称"] || "");

    if (key && idxMap.has(key)) {
      const oldIdx = idxMap.get(key);
      const merged = { ...state.researchRows[oldIdx] };
      Object.entries(nr).forEach(([k, v]) => {
        if (k === "__clear_fields__") return;
        if (overwriteAll) {
          merged[k] = v;
        } else if (overwriteNonEmpty) {
          if (v !== "" && v !== undefined && v !== null) merged[k] = v;
        } else if (v && (!merged[k] || k === "备注" || k === "核查状态")) {
          merged[k] = v;
        }
      });
      // 显式清空错误字段
      clearFields.forEach((cf) => {
        if (cf && cf !== "公司" && Object.prototype.hasOwnProperty.call(merged, cf)) {
          merged[cf] = "";
        }
      });
      state.researchRows[oldIdx] = merged;
      updated++;
    } else if (allowAdd) {
      const cleanRow = {};
      Object.entries(nr).forEach(([k, v]) => {
        if (k !== "__clear_fields__") cleanRow[k] = v;
      });
      state.researchRows.push(cleanRow);
      if (key) idxMap.set(key, state.researchRows.length - 1);
      added++;
    } else {
      skippedNew++;
    }
  });
  return { added, updated, deleted, skippedNew };
}

// 兼容旧调用点（爬虫/外部导入）
function mergeResearchRows(newHeaders, newRows, overwriteAll = false) {
  return applyResearchChanges(newHeaders, newRows, { overwriteAll, allowAdd: true });
}

// ✨ LLM 润色提示词
document.getElementById("btn-polish-agent-prompt").addEventListener("click", async () => {
  const input = document.getElementById("agent-input");
  const rawPrompt = input.value.trim();
  if (!rawPrompt) return alert("请先在输入框里写几句你想让模型做的事，再点「✨ 润色提示词」。");
  if (!state.llm?.apiKey) {
    document.getElementById("drawer-llm-config").open = true;
    return alert("请先展开顶部「⚙️ 大模型配置」填写 API Key。");
  }

  const checkMode = document.getElementById("agent-check-mode").value;
  const targetCount = Number(document.getElementById("agent-count").value || 10);
  const customFields = document.getElementById("agent-fields").value.split(/[,，]/).map((s) => s.trim()).filter(Boolean);
  const existingCompanies = getExistingCompanyNames();

  const btn = document.getElementById("btn-polish-agent-prompt");
  const undoBtn = document.getElementById("btn-undo-polish");
  btn.disabled = true;
  btn.textContent = "⏳ 润色中...";
  setPetBusy("LLM 润色提示词", 50, `按 ${checkMode} 模式优化提示词...`, "润色中");

  try {
    const res = await fetch(`${BRIDGE_URL}/api/llm-polish-prompt`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        ...state.llm,
        rawPrompt,
        checkMode,
        targetCount,
        customFields,
        existingCount: existingCompanies.length,
        existingSample: existingCompanies.slice(0, 12),
      }),
    });
    const json = await res.json();
    if (json.usage) addTokenUsage(json.usage);
    if (!json.ok) {
      setPetIdle("润色失败");
      return alert("润色提示词失败：" + json.error);
    }
    lastRawAgentPrompt = rawPrompt;
    input.value = json.polished;
    undoBtn.hidden = false;
    input.focus();
    setPetIdle("提示词已润色 ✨ 请检查后发送");
  } catch (e) {
    setPetIdle("润色异常");
    alert("请求异常：" + e.message);
  } finally {
    btn.disabled = false;
    btn.textContent = "✨ 润色提示词";
  }
});

document.getElementById("btn-undo-polish").addEventListener("click", (e) => {
  if (lastRawAgentPrompt) {
    document.getElementById("agent-input").value = lastRawAgentPrompt;
    e.target.hidden = true;
  }
});

let activeAgentJobId = null;
let agentPollTimer = null;
let lastAgentLogCount = 0;
let appliedSiteUpdateSnap = {};
let availableAgentTools = { playwright: false, static_tools: [], browser_tools: [], all_tools: [] };

function escapeHtmlSimple(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function engineModeLabel(mode) {
  if (mode === "native_tools") return "原生 Function Calling";
  if (mode === "json_react") return "JSON 工具回退";
  if (mode === "pure_llm") return "纯对话模式";
  return "初始化中";
}

function buildToolTraceItemsHtml(traceList) {
  return (traceList || []).map((t) => {
    const cls = t.ok ? "ok" : (t.status === "quota_exceeded" || t.status === "need_login" || t.status === "captcha" ? "warn" : "err");
    const icon = t.ok ? "✅" : (cls === "warn" ? "⚠️" : "❌");
    const argsStr = JSON.stringify(t.args || {});
    return `<div class="tool-trace-item ${cls}">
      <div class="tool-trace-meta">
        <span>${icon} 第${t.step || "?"}步 · <code>${escapeHtmlSimple(t.tool)}</code></span>
        <span class="muted-text">${t.ms || 0}ms</span>
      </div>
      <div class="tool-trace-args">${escapeHtmlSimple(argsStr.length > 160 ? argsStr.slice(0, 160) + "..." : argsStr)}</div>
      <div class="tool-trace-sum">${escapeHtmlSimple(t.summary || "")}</div>
    </div>`;
  }).join("");
}

function buildToolTraceDetailsHtml(traceList, engineMode) {
  const modeTag = engineMode ? ` · ${engineModeLabel(engineMode)}` : "";
  return `<details class="tool-trace-details">
    <summary>🔧 本轮调用了 ${traceList.length} 次工具${modeTag}（点击展开轨迹）</summary>
    <div class="tool-trace-list">${buildToolTraceItemsHtml(traceList)}</div>
  </details>`;
}

function renderAgentToolsConfig() {
  const cfg = state.agentToolsConfig || { enableTools: true, enableWeb: true, enableBrowser: true, maxSteps: 8, pauseOnQuota: false };
  const cAll = document.getElementById("chk-agent-tools");
  const cWeb = document.getElementById("chk-agent-web-tools");
  const cBr = document.getElementById("chk-agent-browser-tools");
  const cSteps = document.getElementById("agent-max-steps");
  const cPQ = document.getElementById("chk-agent-pause-quota");
  if (!cAll) return;
  cAll.checked = cfg.enableTools !== false;
  cWeb.checked = cfg.enableWeb !== false;
  cBr.checked = cfg.enableBrowser !== false;
  cSteps.value = Math.max(1, Math.min(16, Number(cfg.maxSteps || 8)));
  if (cPQ) cPQ.checked = Boolean(cfg.pauseOnQuota);
  cWeb.disabled = !cAll.checked;
  cBr.disabled = !cAll.checked || !availableAgentTools.playwright;
  cSteps.disabled = !cAll.checked;
  if (cPQ) cPQ.disabled = !cAll.checked || !availableAgentTools.playwright;
  updateAgentToolsPill();
}

function updateAgentToolsPill() {
  const pill = document.getElementById("agent-tools-status-pill");
  if (!pill) return;
  const cfg = state.agentToolsConfig || {};
  if (!cfg.enableTools) {
    pill.textContent = "纯 LLM（已关闭工具）";
    pill.style.background = "#f1f5f9";
    pill.style.color = "#475569";
    return;
  }
  const sCount = cfg.enableWeb !== false ? (availableAgentTools.static_tools.length || 2) : 0;
  const bCount = (cfg.enableBrowser !== false && availableAgentTools.playwright) ? (availableAgentTools.browser_tools.length || 6) : 0;
  const total = sCount + bCount;
  if (bCount > 0) {
    pill.textContent = `🔧 工具就绪: ${total} 个 (含 Playwright)`;
    pill.style.background = "#e6fcf5";
    pill.style.color = "#087f5b";
  } else {
    pill.textContent = `🔧 静态工具: ${total} 个` + (availableAgentTools.playwright ? "" : " (未装 Playwright)");
    pill.style.background = "#fff9db";
    pill.style.color = "#8c6d1f";
  }
}

["chk-agent-tools", "chk-agent-web-tools", "chk-agent-browser-tools", "agent-max-steps", "chk-agent-pause-quota"].forEach((id) => {
  const el = document.getElementById(id);
  if (!el) return;
  el.addEventListener("change", () => {
    const pqEl = document.getElementById("chk-agent-pause-quota");
    state.agentToolsConfig = {
      enableTools: document.getElementById("chk-agent-tools").checked,
      enableWeb: document.getElementById("chk-agent-web-tools").checked,
      enableBrowser: document.getElementById("chk-agent-browser-tools").checked,
      maxSteps: Math.max(1, Math.min(16, Number(document.getElementById("agent-max-steps").value || 8))),
      pauseOnQuota: pqEl ? pqEl.checked : false,
    };
    saveState();
    renderAgentToolsConfig();
  });
});

document.getElementById("btn-agent-open-browser").addEventListener("click", async () => {
  const btn = document.getElementById("btn-agent-open-browser");
  btn.disabled = true;
  btn.textContent = "⏳ 打开中...";
  try {
    const firstEnabled = (state.crawlerSites || []).find((s) => s.enabled && s.id !== "bing");
    const targetSiteId = firstEnabled ? firstEnabled.id : "aiqicha";
    const res = await fetch(`${BRIDGE_URL}/api/browser/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ siteId: targetSiteId, customUrl: firstEnabled?.customUrl || "" }),
    });
    const json = await res.json();
    if (!json.ok) {
      alert(`打开浏览器失败：${json.error}`);
    } else {
      appendConsole(`[纯净登录] ${json.message || "已打开纯净浏览器"}`);
      checkBrowserEngine();
      if (json.mode === "native") {
        alert(`已用本机纯净 ${(json.channel || "Chrome").toUpperCase()} 打开浏览器（零调试模式，可安全登录企查查/天眼查/爱企查）。\n\n登录完成后请【关闭该浏览器窗口】以保存 Cookie，再让 Agent 调用浏览器工具。`);
      }
    }
  } catch (e) {
    alert("请求失败：" + e.message);
  } finally {
    btn.disabled = false;
    btn.textContent = "🔑 打开浏览器";
  }
});

function buildSiteQuotasPayload() {
  const out = {};
  (state.crawlerSites || []).forEach((s) => {
    out[s.id] = {
      enabled: Boolean(s.enabled),
      quota: Number(s.quota || 10),
      used: Number(s.used || 0),
      customUrl: s.customUrl || "",
    };
  });
  return out;
}

function applySiteUpdatesDelta(siteUpdates) {
  if (!siteUpdates || typeof siteUpdates !== "object") return;
  let changed = false;
  Object.entries(siteUpdates).forEach(([sid, info]) => {
    const prev = appliedSiteUpdateSnap[sid] || { used_delta: 0, quota_exceeded: false };
    const delta = Number(info.used_delta || 0) - Number(prev.used_delta || 0);
    const site = (state.crawlerSites || []).find((s) => s.id === sid);
    if (site) {
      if (delta > 0) {
        site.used = (site.used || 0) + delta;
        changed = true;
      }
      if (info.quota_exceeded && !prev.quota_exceeded) {
        site.used = site.quota;
        changed = true;
      }
    }
    appliedSiteUpdateSnap[sid] = { used_delta: Number(info.used_delta || 0), quota_exceeded: Boolean(info.quota_exceeded) };
  });
  if (changed) {
    renderCrawlerSites();
    saveState();
  }
}

function renderLiveAgentCard(snap) {
  const box = document.getElementById("agent-chat-box");
  let card = document.getElementById("agent-live-card");
  if (!card) {
    card = document.createElement("div");
    card.id = "agent-live-card";
    card.className = "agent-live-card";
    box.appendChild(card);
  }
  const traceHtml = (snap.tool_trace && snap.tool_trace.length)
    ? `<div class="tool-trace-list">${buildToolTraceItemsHtml(snap.tool_trace)}</div>`
    : `<div class="muted-text" style="margin-top:4px;">等待模型发起工具调用或直接输出结论...</div>`;

  let pauseHtml = "";
  if (snap.status === "paused" && snap.pause_info) {
    pauseHtml = `<div class="agent-pause-box">
      <div>⏸️ <b>需要人工协助（已暂停等待）：</b>${escapeHtmlSimple(snap.pause_info.error)}（请在弹出的浏览器窗口完成登录或滑块验证后再点重试；若确认无误可点跳过）</div>
      <div class="agent-pause-actions">
        <button type="button" class="btn btn-primary btn-xs" id="btn-agent-resume-retry" style="flex:none;">✅ 已完成，重试当前操作</button>
        <button type="button" class="btn btn-secondary btn-xs" id="btn-agent-resume-skip" style="flex:none;">⏭️ 跳过此步继续</button>
        <button type="button" class="btn btn-ghost btn-xs" id="btn-agent-resume-stop" style="flex:none;">⏹ 停止</button>
      </div>
    </div>`;
  }

  card.innerHTML = `
    <div class="agent-live-head">
      <span>${snap.status === "paused" ? "⏸️" : "⚙️"} ${escapeHtmlSimple(snap.current_action || "Agent 执行中...")}</span>
      <span class="engine-pill">${engineModeLabel(snap.engine_mode)} · ${snap.step || 0}/${snap.max_steps || 6} 步</span>
    </div>
    ${pauseHtml}
    ${traceHtml}
  `;
  const bindResume = (id, action) => {
    const b = document.getElementById(id);
    if (b && activeAgentJobId) {
      b.onclick = async () => {
        b.disabled = true;
        await fetch(`${BRIDGE_URL}/api/agent/resume/${activeAgentJobId}`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ action }),
        });
      };
    }
  };
  bindResume("btn-agent-resume-retry", "retry");
  bindResume("btn-agent-resume-skip", "skip");
  bindResume("btn-agent-resume-stop", "stop");
  box.scrollTop = box.scrollHeight;
}

function finishAgentUi() {
  if (agentPollTimer) {
    clearTimeout(agentPollTimer);
    agentPollTimer = null;
  }
  activeAgentJobId = null;
  const card = document.getElementById("agent-live-card");
  if (card) card.remove();
  const btn = document.getElementById("btn-send-agent");
  const stopBtn = document.getElementById("btn-stop-agent");
  if (btn) {
    btn.disabled = false;
    btn.textContent = "🚀 发送给 Agent 执行";
  }
  if (stopBtn) {
    stopBtn.hidden = true;
    stopBtn.disabled = false;
  }
}

document.getElementById("btn-stop-agent").addEventListener("click", async () => {
  if (!activeAgentJobId) return;
  const stopBtn = document.getElementById("btn-stop-agent");
  stopBtn.disabled = true;
  try {
    await fetch(`${BRIDGE_URL}/api/agent/stop/${activeAgentJobId}`, { method: "POST" });
  } catch {}
});

document.getElementById("btn-send-agent").addEventListener("click", async () => {
  const input = document.getElementById("agent-input");
  const text = input.value.trim();
  if (!text) return alert("请输入调研指令");
  if (!state.llm?.apiKey) {
    document.getElementById("drawer-llm-config").open = true;
    return alert("请先展开顶部「⚙️ 大模型配置」填写 API Key，或点击「导出提示词」去其他 LLM 网页端使用。");
  }
  if (activeAgentJobId) return;

  const targetCount = Number(document.getElementById("agent-count").value || 10);
  const checkMode = document.getElementById("agent-check-mode").value;
  const customFields = document.getElementById("agent-fields").value.split(/[,，]/).map((s) => s.trim()).filter(Boolean);
  if ((checkMode === "verify" || checkMode === "clean") && !state.researchRows.length) {
    return alert("当前下方「调研/爬虫结果总表」为空，请先导入表格或完成一轮调研后再进行矫正/清洗/删除。");
  }
  const existingRows = state.researchRows;
  const existingCompanies = (checkMode === "verify" || checkMode === "clean")
    ? state.researchRows.map((r) => String(r["公司"] || r["公司名称"] || "").trim()).filter(Boolean)
    : getExistingCompanyNames();

  const toolsCfg = state.agentToolsConfig || { enableTools: true, enableWeb: true, enableBrowser: true, maxSteps: 6 };

  // 只向后端传纯 role/content 历史，避免附带前端渲染用 toolTrace 膨胀上下文
  const cleanMsgsForApi = state.agentHistory
    .concat([{ role: "user", content: text }])
    .map((m) => ({ role: m.role, content: m.content }));

  state.agentHistory.push({ role: "user", content: text });
  input.value = "";
  document.getElementById("btn-undo-polish").hidden = true;
  renderAgentChat();

  const btn = document.getElementById("btn-send-agent");
  const stopBtn = document.getElementById("btn-stop-agent");
  btn.disabled = true;
  btn.textContent = "⏳ Agent 执行中...";
  stopBtn.hidden = false;
  stopBtn.disabled = false;
  lastAgentLogCount = 0;
  appliedSiteUpdateSnap = {};

  setPetBusy("AI Agent 执行中", 15, `模式: ${checkMode} | 启动工具调用循环...`, "AI中");

  try {
    const startRes = await fetch(`${BRIDGE_URL}/api/agent/start`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        ...state.llm,
        messages: cleanMsgsForApi,
        targetCount,
        existingRows,
        existingCompanies,
        checkMode,
        customFields,
        enableTools: toolsCfg.enableTools !== false,
        enableWebTools: toolsCfg.enableWeb !== false,
        enableBrowserTools: toolsCfg.enableBrowser !== false,
        maxSteps: Number(toolsCfg.maxSteps || 8),
        pauseOnQuota: Boolean(toolsCfg.pauseOnQuota),
        siteQuotas: buildSiteQuotasPayload(),
        customRules: state.crawlerRules || [],
      }),
    });
    const startJson = await startRes.json();
    if (!startJson.ok) {
      state.agentHistory.push({ role: "assistant", content: `❌ 启动失败：${startJson.error}` });
      finishAgentUi();
      await saveState();
      renderAgentChat();
      setPetIdle("Agent 启动失败");
      return;
    }

    activeAgentJobId = startJson.job_id;
    renderLiveAgentCard({ status: "running", step: 0, max_steps: toolsCfg.maxSteps || 6, current_action: "已启动任务，等待模型响应...", engine_mode: "", tool_trace: [] });

    const poll = async () => {
      if (!activeAgentJobId) return;
      try {
        const res = await fetch(`${BRIDGE_URL}/api/agent/status/${activeAgentJobId}`);
        const snap = await res.json();
        if (!snap.ok) {
          state.agentHistory.push({ role: "assistant", content: `❌ 查询任务状态失败：${snap.error}` });
          finishAgentUi();
          await saveState();
          renderAgentChat();
          setPetIdle("Agent 状态异常");
          return;
        }

        if (Array.isArray(snap.logs) && snap.logs.length > lastAgentLogCount) {
          appendConsole(snap.logs.slice(lastAgentLogCount));
          lastAgentLogCount = snap.logs.length;
        }
        applySiteUpdatesDelta(snap.site_updates);

        if (snap.status === "running" || snap.status === "paused") {
          renderLiveAgentCard(snap);
          const pct = Math.min(92, Math.max(12, Math.round(((snap.step || 1) / (snap.max_steps || 6)) * 85)));
          if (snap.status === "paused") {
            setPetBusy("等待登录/验证", pct, snap.pause_info?.error || "请在浏览器窗口完成验证", "暂停");
          } else {
            setPetBusy("Agent 工具执行", pct, snap.current_action || "执行中...", `${snap.step || 0}/${snap.max_steps || 6}`);
          }
          agentPollTimer = setTimeout(poll, 700);
          return;
        }

        const finalRes = snap.result || {};
        if (finalRes.usage) {
          if (finalRes.last_prompt_tokens) state.lastPromptTokens = finalRes.last_prompt_tokens;
          else if (finalRes.usage.prompt_tokens) state.lastPromptTokens = finalRes.usage.prompt_tokens;
          addTokenUsage(finalRes.usage);
        }
        const compactTrace = (finalRes.tool_trace || snap.tool_trace || []).slice(0, 24).map((t) => ({
          step: t.step,
          tool: t.tool,
          args: t.args,
          ok: t.ok,
          status: t.status,
          ms: t.ms,
          summary: String(t.summary || "").slice(0, 180),
        }));

        if (snap.status === "done" && finalRes.ok) {
          const allowAdd = checkMode === "dedup" || checkMode === "both";
          const overwriteNonEmpty = checkMode === "verify" || checkMode === "clean" || checkMode === "both";
          const { added, updated, deleted, skippedNew } = applyResearchChanges(finalRes.headers, finalRes.rows, {
            allowAdd,
            overwriteNonEmpty,
            deleteCompanies: finalRes.delete_companies || [],
          });
          const st = finalRes.stats || {};
          const blockedTotalNew = (st.blocked_new || 0) + skippedNew;
          const parts = [`新增 ${added} 家`, `修正/核查 ${updated} 家`, `删除 ${deleted} 家`];
          if (st.blocked_dup) parts.push(`拦截重复 ${st.blocked_dup} 家`);
          if (blockedTotalNew) parts.push(`拦截越权新增 ${blockedTotalNew} 家`);
          const toolNote = compactTrace.length ? `\n🔧 本轮共调用 ${compactTrace.length} 次工具（${engineModeLabel(finalRes.engine_mode)}）。` : "";
          const u = finalRes.usage || {};
          const tkNote = u.total_tokens ? `\n🪙 本轮 Token：输入 ${(u.prompt_tokens || 0).toLocaleString()} / 输出 ${(u.completion_tokens || 0).toLocaleString()}（共 ${u.total_tokens.toLocaleString()}）` : "";
          const cntNote = (checkMode === "dedup" || checkMode === "both") ? `（目标 ${targetCount} 家，本轮实得 ${added} 家）` : "";
          const summary = `${finalRes.reply}${toolNote}${tkNote}\n\n📊 表格同步（当前共 ${state.researchRows.length} 行）${cntNote}：${parts.join("，")}。`;
          state.agentHistory.push({
            role: "assistant",
            content: summary,
            toolTrace: compactTrace,
            engineMode: finalRes.engine_mode || snap.engine_mode,
          });
          setPetIdle(`完成：+${added} / 改${updated} / 删${deleted}`);
        } else if (snap.status === "stopped") {
          state.agentHistory.push({
            role: "assistant",
            content: "⏹️ 已手动停止本轮 Agent 执行。",
            toolTrace: compactTrace,
            engineMode: snap.engine_mode,
          });
          setPetIdle("Agent 已停止");
        } else {
          state.agentHistory.push({
            role: "assistant",
            content: `❌ 执行失败：${finalRes.error || snap.error || "未知错误"}`,
            toolTrace: compactTrace,
            engineMode: snap.engine_mode,
          });
          setPetIdle("Agent 执行失败");
        }

        finishAgentUi();
        await saveState();
        renderAgentChat();
        renderResearchTable();
      } catch (e) {
        state.agentHistory.push({ role: "assistant", content: `❌ 轮询异常：${e.message}` });
        finishAgentUi();
        await saveState();
        renderAgentChat();
        setPetIdle("Agent 轮询异常");
      }
    };
    agentPollTimer = setTimeout(poll, 450);
  } catch (e) {
    state.agentHistory.push({ role: "assistant", content: `❌ 请求异常：${e.message}` });
    finishAgentUi();
    await saveState();
    renderAgentChat();
    setPetIdle("Agent 请求异常");
  }
});

// 导出调研提示词到外部 LLM 网页端（同步支持 4 种模式和 delete_companies）
document.getElementById("btn-export-agent-prompt").addEventListener("click", () => {
  const userReq = document.getElementById("agent-input").value.trim() || "请按当前模式处理或调研目标企业";
  const targetCount = Number(document.getElementById("agent-count").value || 10);
  const checkMode = document.getElementById("agent-check-mode").value;
  const customFields = document.getElementById("agent-fields").value.split(/[,，]/).map((s) => s.trim()).filter(Boolean);
  const existing = getExistingCompanyNames();
  const slimRows = state.researchRows.slice(0, 50).map((r) => {
    const o = {};
    customFields.forEach((f) => { if (r[f]) o[f] = String(r[f]).slice(0, 60); });
    return o;
  });

  const modeTip = {
    dedup: `【严格去重·只找新公司】目标新增约 ${targetCount} 家，严格避开已有公司，不要修改或删除旧行。`,
    verify: "【核查/矫正已有·严禁新增】只能修正或核查下方已有表格中的公司，严禁添加任何表外新公司；要清空错误字段请填入 clear_fields。",
    clean: "【删除/清洗表格·严禁新增】把需要删除的公司全称放进 delete_companies 数组，严禁新增任何新公司。",
    both: `【核查+删除+拓展】可删除不需要的旧公司，修正错误字段，并补充约 ${targetCount} 家新公司。`,
  }[checkMode] || "";

  const tableBlock = (checkMode === "verify" || checkMode === "clean" || checkMode === "both")
    ? JSON.stringify(slimRows, null, 0)
    : (existing.length ? existing.join("、") : "（暂无）");

  const promptText = `你是专业的 B2B 企业调研与表格管理助手，请按以下要求执行：

【本轮指令】：
${userReq}

【模式约束】：${modeTip}
【当前表格内容（共 ${existing.length} 家）】：
${tableBlock}

【输出格式要求】：
请只输出一个合法 JSON 对象（方便我直接粘贴回软件执行增删改）：
{
  "reply": "简述本轮处理结果",
  "delete_companies": [],
  "companies": [
    {${customFields.map((f) => `"${f}": ""`).join(", ")}, "clear_fields": []}
  ]
}
无法确认真实公开邮箱时 email 留空 ""，严禁编造虚假邮箱。`;

  openPromptModal({
    title: "📋 导出企业调研 / 清洗提示词（去外部 LLM 网页端用）",
    desc: "已根据你选择的模式自动带上约束和现有表格内容。复制到网页端 LLM 运行后，把返回的 JSON 粘贴回「📥 粘贴网页端结果入表」即可执行新增、矫正或删除。",
    text: promptText,
    showConfirm: false,
  });
});

// 粘贴外部网页端 LLM 返回结果（支持 JSON 数组 / JSON 对象 / CSV）并自动去重入表
document.getElementById("btn-import-web-llm").addEventListener("click", () => {
  openPromptModal({
    title: "📥 导入或粘贴 JSON / CSV / Excel 结果入表",
    desc: "可直接点击左下角「📂 选择 JSON / CSV / Excel 文件」，也可直接粘贴网页端 LLM 返回的 JSON（支持对象/数组、```json 包裹、尾逗号）或 CSV 文本。",
    text: "",
    showConfirm: true,
    showFilePicker: true,
    confirmText: "✅ 解析并合并入表",
    onConfirm: async (raw) => {
      const txt = raw.trim();
      if (!txt) return;
      let parsedRows = [];
      let parsedHeaders = [];

      let deleteCompanies = [];
      // 优先尝试解析 JSON 对象（含 reply / delete_companies / companies）
      const cleanTxt = txt
        .replace(/^\uFEFF/, "")
        .replace(/^```(?:json)?\s*/i, "")
        .replace(/\s*```$/, "")
        .replace(/,\s*([}\]])/g, "$1")
        .trim();
      try {
        const obj = JSON.parse(cleanTxt);
        if (obj && typeof obj === "object" && !Array.isArray(obj)) {
          if (Array.isArray(obj.delete_companies)) deleteCompanies = obj.delete_companies.map((x) => String(x).trim()).filter(Boolean);
          const arr = obj.companies || obj.data || obj.results || [];
          if (Array.isArray(arr) && arr.length) {
            const hSet = new Set();
            arr.forEach((o) => Object.keys(o).forEach((k) => { if (k !== "clear_fields") hSet.add(k); }));
            parsedHeaders = Array.from(hSet);
            parsedRows = arr.map((o) => {
              const row = {};
              parsedHeaders.forEach((h) => (row[h] = String(o[h] ?? "").trim()));
              if (Array.isArray(o.clear_fields)) row["__clear_fields__"] = o.clear_fields;
              row["核查状态"] = "网页端导入";
              return row;
            });
            parsedHeaders.push("核查状态");
          }
        }
      } catch {}

      // 回退解析 JSON 数组
      if (!parsedRows.length && !deleteCompanies.length) {
        const arrMatch = cleanTxt.match(/\[[\s\S]*\]/);
        if (arrMatch) {
          try {
            const arr = JSON.parse(arrMatch[0]);
            if (Array.isArray(arr) && arr.length && typeof arr[0] === "object") {
              const hSet = new Set();
              arr.forEach((o) => Object.keys(o).forEach((k) => hSet.add(k)));
              parsedHeaders = Array.from(hSet);
              parsedRows = arr.map((o) => {
                const row = {};
                parsedHeaders.forEach((h) => (row[h] = String(o[h] ?? "").trim()));
                row["核查状态"] = "网页端导入";
                return row;
              });
              parsedHeaders.push("核查状态");
            }
          } catch {}
        }
      }

      // 回退解析 CSV
      if (!parsedRows.length) {
        const lines = txt.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
        if (lines.length >= 2 && lines[0].includes(",")) {
          const splitLine = (l) => l.split(",").map((c) => c.trim().replace(/^"|"$/g, ""));
          parsedHeaders = splitLine(lines[0]);
          parsedRows = lines.slice(1).map((l) => {
            const vals = splitLine(l);
            const row = {};
            parsedHeaders.forEach((h, i) => (row[h] = vals[i] || ""));
            row["核查状态"] = "网页端导入";
            return row;
          });
          parsedHeaders.push("核查状态");
        }
      }

      if (!parsedRows.length && !deleteCompanies.length) return alert("未能识别为有效的 JSON 或 CSV 格式，请检查粘贴内容。");
      const checkMode = document.getElementById("agent-check-mode").value;
      const { added, updated, deleted, skippedNew } = applyResearchChanges(parsedHeaders, parsedRows, {
        allowAdd: checkMode === "dedup" || checkMode === "both",
        overwriteNonEmpty: checkMode !== "dedup",
        deleteCompanies: (checkMode === "clean" || checkMode === "both") ? deleteCompanies : [],
      });
      await saveState();
      renderResearchTable();
      setPetIdle(`网页端结果已同步：+${added} / 改${updated} / 删${deleted}` + (skippedNew ? ` (拦截新增${skippedNew})` : ""));
    },
  });
});

// ================= 传统爬虫（自定义词条 + 空表格导入 + 实时 Console） =================
function updateCrawlerDrawerSummaries() {
  const inp = document.getElementById("crawl-input");
  const companyCount = inp
    ? inp.value.split(/\r?\n/).map((x) => x.trim()).filter(Boolean).length
    : 0;
  const ruleCount = (state.crawlerRules || []).filter((r) => r.field.trim() && r.keywords.trim()).length;
  const s1 = document.getElementById("crawler-search-summary");
  if (s1) s1.textContent = `待爬 ${companyCount} 家 · ${ruleCount} 条词条`;

  const enabledList = (state.crawlerSites || []).filter((s) => s.enabled);
  const s2 = document.getElementById("crawler-sites-summary");
  if (s2) {
    s2.textContent = enabledList.length
      ? `已启用 ${enabledList.length} 个站点（${enabledList.map((s) => s.name.split(" ")[0]).join("→")}）`
      : "未启用任何站点";
  }

  const toggleBtn = document.getElementById("btn-toggle-crawler-drawers");
  const d1 = document.getElementById("drawer-crawler-search");
  const d2 = document.getElementById("drawer-crawler-sites");
  if (toggleBtn && d1 && d2) {
    toggleBtn.textContent = (d1.open || d2.open) ? "↕ 一键收起搜索配置" : "↕ 展开搜索配置";
  }
}

document.getElementById("crawl-input").addEventListener("input", updateCrawlerDrawerSummaries);
["drawer-crawler-search", "drawer-crawler-sites"].forEach((id) => {
  const el = document.getElementById(id);
  if (el) el.addEventListener("toggle", updateCrawlerDrawerSummaries);
});
document.getElementById("btn-toggle-crawler-drawers").addEventListener("click", () => {
  const d1 = document.getElementById("drawer-crawler-search");
  const d2 = document.getElementById("drawer-crawler-sites");
  const shouldClose = (d1 && d1.open) || (d2 && d2.open);
  if (d1) d1.open = !shouldClose;
  if (d2) d2.open = !shouldClose;
  updateCrawlerDrawerSummaries();
});

function renderCrawlerRules() {
  const list = document.getElementById("crawler-rules-list");
  list.innerHTML = "";
  state.crawlerRules.forEach((rule, idx) => {
    const row = document.createElement("div");
    row.className = "rule-row";
    row.innerHTML = `
      <input type="text" value="${escapeHtmlSimple(rule.field)}" placeholder="输出列名" data-rfield="${idx}" />
      <input type="text" value="${escapeHtmlSimple(rule.keywords)}" placeholder="多个模糊词用 | 分隔" data-rkw="${idx}" />
      <button type="button" class="rule-del" data-rdel="${idx}" title="删除词条">✕</button>
    `;
    list.appendChild(row);
  });
  list.querySelectorAll("[data-rfield]").forEach((inp) => {
    inp.addEventListener("input", () => {
      state.crawlerRules[Number(inp.dataset.rfield)].field = inp.value;
      saveState();
      updateCrawlerDrawerSummaries();
    });
  });
  list.querySelectorAll("[data-rkw]").forEach((inp) => {
    inp.addEventListener("input", () => {
      state.crawlerRules[Number(inp.dataset.rkw)].keywords = inp.value;
      saveState();
      updateCrawlerDrawerSummaries();
    });
  });
  list.querySelectorAll("[data-rdel]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.crawlerRules.splice(Number(btn.dataset.rdel), 1);
      saveState();
      renderCrawlerRules();
    });
  });
  updateCrawlerDrawerSummaries();
}

document.getElementById("btn-add-rule").addEventListener("click", () => {
  state.crawlerRules.push({ field: "自定义列", keywords: "模糊词1 | 模糊词2" });
  saveState();
  renderCrawlerRules();
});

document.getElementById("btn-reset-rules").addEventListener("click", () => {
  state.crawlerRules = [
    { field: "email", keywords: "联系我们 | 邮箱 | contact | mailto" },
    { field: "官网", keywords: "官方网站 | 官网" },
    { field: "电话", keywords: "联系电话 | 客服电话 | 热线" },
    { field: "主营产品", keywords: "主营业务 | 核心产品 | 产品中心" },
  ];
  saveState();
  renderCrawlerRules();
  appendConsole("[词条] 已恢复 V3.9 高命中多模糊词条模板。");
});

function appendConsole(lines) {
  const el = document.getElementById("crawler-console");
  const arr = Array.isArray(lines) ? lines : [lines];
  el.textContent += (el.textContent ? "\n" : "") + arr.join("\n");
  el.scrollTop = el.scrollHeight;
}
document.getElementById("btn-clear-console").addEventListener("click", () => {
  document.getElementById("crawler-console").textContent = "";
});
document.getElementById("btn-copy-console").addEventListener("click", async () => {
  await navigator.clipboard.writeText(document.getElementById("crawler-console").textContent);
  alert("Console 日志已复制！");
});

function loadRowsIntoCrawler(rows, sourceLabel, headersHint = []) {
  const validRows = (rows || []).filter((r) => r && typeof r === "object");
  if (!validRows.length) return alert(`${sourceLabel} 中暂无可载入的公司数据。`);
  const hdrs = headersHint.length ? headersHint : Object.keys(validRows[0]);
  const compCol = hdrs.find((h) => h.includes("公司") || h.includes("企业") || h.toLowerCase().includes("company")) || hdrs[0];
  const siteCol = hdrs.find((h) => ["官网", "网站", "website", "url"].includes(String(h).toLowerCase()));

  crawlerImportedRows = validRows;
  crawlerImportedMap = new Map();
  const lines = [];
  validRows.forEach((r) => {
    const comp = String(r[compCol] || "").trim();
    if (!comp) return;
    const site = siteCol ? String(r[siteCol] || "").trim() : "";
    const rowCopy = { ...r };
    if (!rowCopy["公司"]) rowCopy["公司"] = comp;
    crawlerImportedMap.set(normCompanyKey(comp), rowCopy);
    lines.push(site ? `${comp},${site}` : comp);
  });

  if (!lines.length) return alert(`${sourceLabel} 中未找到有效公司名称（识别列：「${compCol}」）。`);
  document.getElementById("crawl-input").value = lines.join("\n");
  document.getElementById("crawler-file-hint").textContent =
    `已从「${sourceLabel}」载入 ${lines.length} 家企业（识别列「${compCol}」${siteCol ? `，已附带「${siteCol}」` : ""}；爬取后保留原列并补全结果）`;
  appendConsole(`[载入列表] 已从「${sourceLabel}」载入 ${lines.length} 家待爬取企业。`);
  updateCrawlerDrawerSummaries();
  return lines.length;
}

document.getElementById("btn-load-from-research").addEventListener("click", () => {
  loadRowsIntoCrawler(state.researchRows, "调研/爬虫结果总表", state.researchHeaders);
});
document.getElementById("btn-load-from-contacts").addEventListener("click", () => {
  loadRowsIntoCrawler(state.rows, "写信工作台发件表格", state.headers);
});

// 导入 Excel/CSV/JSON 到爬虫
document.getElementById("crawler-file-input").addEventListener("change", async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  const formData = new FormData();
  formData.append("file", file);
  try {
    const res = await fetch(`${BRIDGE_URL}/parse-table`, { method: "POST", body: formData });
    const json = await res.json();
    if (!json.ok) return alert("文件解析失败：" + json.error);
    loadRowsIntoCrawler(json.rows || [], file.name, json.headers || []);
  } catch (err) {
    alert("导入失败：" + err.message);
  }
  e.target.value = "";
});

document.getElementById("btn-stop-crawl").addEventListener("click", () => {
  crawlerStopFlag = true;
  appendConsole("[系统] 收到停止指令，将在当前企业抓取完成后停止...");
});

// ================= 多站点选择、登录态与每日额度轮换 =================
async function checkBrowserEngine() {
  const badge = document.getElementById("browser-engine-badge");
  const tip = document.getElementById("browser-install-tip");
  if (!badge) return;
  try {
    try {
      const tRes = await fetch(`${BRIDGE_URL}/api/agent/tools`);
      const tJson = await tRes.json();
      if (tJson.ok) {
        availableAgentTools = tJson;
        renderAgentToolsConfig();
      }
    } catch {}
    const res = await fetch(`${BRIDGE_URL}/api/browser/status`);
    const json = await res.json();
    if (json.native_login_open) {
      badge.textContent = `🔑 纯净登录窗口打开中 (${(json.channel || json.native_browser || "Chrome").toUpperCase()})`;
      badge.style.background = "#fff9db";
      badge.style.color = "#8c6d1f";
      if (tip) tip.textContent = `纯净登录窗口运行中（零调试模式，Cookie 保存于 ${json.profile_dir}）。登录完成后请先关闭该窗口再开始爬取。`;
    } else if (json.playwright) {
      const chTag = json.channel || json.saved_channel || json.native_browser || "Chrome";
      badge.textContent = json.browser_open ? `✅ 浏览器已就绪 (${chTag})` : `✅ Playwright 就绪 (${chTag})`;
      badge.style.background = "#e6fcf5";
      badge.style.color = "#087f5b";
      if (tip) tip.textContent = `已启用「纯净原生登录 + 同内核 Cookie 复用」(${chTag}，目录：${json.profile_dir})。点「🔑 纯净登录」不会触发“请关闭调试模式”，登录完关掉窗口即可爬取。`;
    } else {
      badge.textContent = "⚪ 未装 Playwright（Bing+官网可用）";
      badge.style.background = "#fff9db";
      badge.style.color = "#8c6d1f";
    }
  } catch {
    badge.textContent = "后端未连接";
  }
}

document.getElementById("btn-check-browser").addEventListener("click", checkBrowserEngine);
document.getElementById("btn-close-browser").addEventListener("click", async () => {
  await fetch(`${BRIDGE_URL}/api/browser/close`, { method: "POST" });
  checkBrowserEngine();
  appendConsole("[浏览器] 已关闭登录浏览器窗口（Cookie 已保留）。");
});
document.getElementById("btn-reset-quotas").addEventListener("click", async () => {
  state.crawlerSites.forEach((s) => (s.used = 0));
  state.quotaDate = new Date().toISOString().slice(0, 10);
  await saveState();
  renderCrawlerSites();
  appendConsole("[额度] 已手动重置所有站点的今日已用次数。");
});

function renderCrawlerSites() {
  const wrap = document.getElementById("crawler-sites-list");
  if (!wrap) return;
  wrap.innerHTML = "";
  state.crawlerSites.forEach((site, idx) => {
    const isFull = site.id !== "bing" && site.used >= site.quota;
    const row = document.createElement("div");
    row.className = "site-row";
    row.innerHTML = `
      <input type="checkbox" ${site.enabled ? "checked" : ""} data-senable="${idx}" />
      <div class="site-name-wrap">
        <span class="site-name">${site.name}</span>
        <span class="site-type">${site.type}</span>
      </div>
      <div>
        ${site.id === "custom"
          ? `<input type="text" class="site-custom-url" value="${site.customUrl || ""}" placeholder="URL 模板，如 https://site.com/s?q={company}" data-scustom="${idx}" />`
          : `<span class="muted-text">${site.id === "bing" ? "免登录直接检索官网与公开摘要" : "支持手动登录复用 Cookie 与验证暂停"}</span>`
        }
      </div>
      <div class="site-quota-wrap">
        <span class="${isFull ? "quota-full" : ""}">${site.used}/</span>
        <input type="number" min="1" max="9999" value="${site.quota}" data-squota="${idx}" title="每日免费额度上限" />
        <span>次</span>
      </div>
      <div style="display:flex; gap:4px; justify-content:flex-end;">
        ${site.id !== "bing"
          ? `<button type="button" class="btn btn-secondary btn-xs" data-slogin="${idx}" style="flex:none;" title="使用本机原生 Chrome/Edge 无调试模式打开登录，避免触发调试检测">🔑 纯净登录</button>`
          : `<span class="muted-text" style="font-size:11px;">默认免登</span>`
        }
      </div>
      <div class="site-order-btns">
        <button type="button" data-sup="${idx}" title="上移优先级">↑</button>
        <button type="button" data-sdown="${idx}" title="下移优先级">↓</button>
      </div>
    `;
    wrap.appendChild(row);
  });

  wrap.querySelectorAll("[data-senable]").forEach((el) => {
    el.addEventListener("change", () => {
      state.crawlerSites[Number(el.dataset.senable)].enabled = el.checked;
      saveState();
      updateCrawlerDrawerSummaries();
    });
  });
  wrap.querySelectorAll("[data-squota]").forEach((el) => {
    el.addEventListener("change", () => {
      state.crawlerSites[Number(el.dataset.squota)].quota = Math.max(1, Number(el.value || 10));
      saveState();
      renderCrawlerSites();
    });
  });
  wrap.querySelectorAll("[data-scustom]").forEach((el) => {
    el.addEventListener("input", () => {
      state.crawlerSites[Number(el.dataset.scustom)].customUrl = el.value;
      saveState();
    });
  });
  wrap.querySelectorAll("[data-sup]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const i = Number(btn.dataset.sup);
      if (i <= 0) return;
      [state.crawlerSites[i - 1], state.crawlerSites[i]] = [state.crawlerSites[i], state.crawlerSites[i - 1]];
      saveState();
      renderCrawlerSites();
    });
  });
  wrap.querySelectorAll("[data-sdown]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const i = Number(btn.dataset.sdown);
      if (i >= state.crawlerSites.length - 1) return;
      [state.crawlerSites[i], state.crawlerSites[i + 1]] = [state.crawlerSites[i + 1], state.crawlerSites[i]];
      saveState();
      renderCrawlerSites();
    });
  });
  updateCrawlerDrawerSummaries();
  wrap.querySelectorAll("[data-slogin]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const site = state.crawlerSites[Number(btn.dataset.slogin)];
      btn.disabled = true;
      btn.textContent = "⏳";
      try {
        const res = await fetch(`${BRIDGE_URL}/api/browser/login`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ siteId: site.id, customUrl: site.customUrl || "" }),
        });
        const json = await res.json();
        if (!json.ok) {
          alert(`打开 ${site.name} 登录页失败：${json.error}`);
        } else {
          appendConsole(`[纯净登录] ${json.message || `已打开 ${site.name} 登录窗口`}`);
          checkBrowserEngine();
          if (json.mode === "native") {
            alert(`已用本机纯净 ${(json.channel || "Chrome").toUpperCase()} 打开 ${site.name}（零调试模式，不再拦截登录）。\n\n操作步骤：\n1. 在弹出的浏览器窗口中完成登录；\n2. 登录成功后【关闭该浏览器窗口】（自动保存 Cookie）；\n3. 回到本页面点击「开始按词条批量爬取」即可自动复用登录态。`);
          }
        }
      } catch (e) {
        alert("请求失败：" + e.message);
      } finally {
        btn.disabled = false;
        btn.textContent = "🔑 纯净登录";
      }
    });
  });
}

document.getElementById("btn-run-crawl").addEventListener("click", async () => {
  let rawLines = document.getElementById("crawl-input").value
    .split(/\r?\n/)
    .map((x) => x.trim())
    .filter(Boolean);
  if (!rawLines.length) {
    if (state.researchRows.length && confirm(`目标公司列表为空，是否直接载入下方「结果总表」中的 ${state.researchRows.length} 家公司并开始爬取？`)) {
      loadRowsIntoCrawler(state.researchRows, "调研/爬虫结果总表", state.researchHeaders);
    } else if (state.rows.length && confirm(`是否直接载入「写信工作台」发件表格中的 ${state.rows.length} 家公司并开始爬取？`)) {
      loadRowsIntoCrawler(state.rows, "写信工作台发件表格", state.headers);
    } else {
      return alert("请先输入公司名称，或点上方「载入结果总表 / 载入发件表格 / 导入文件」。");
    }
    rawLines = document.getElementById("crawl-input").value.split(/\r?\n/).map((x) => x.trim()).filter(Boolean);
    if (!rawLines.length) return;
  }

  const validRules = state.crawlerRules.filter((r) => r.field.trim() && r.keywords.trim());
  if (!validRules.length) return alert("请至少保留一条有效的爬虫词条！");

  const enabledSites = state.crawlerSites.filter((s) => s.enabled);
  if (!enabledSites.length) return alert("请至少勾选一个爬取站点（如官网+Bing / 爱企查 / 企查查 / 天眼查）！");

  const autoRotate = document.getElementById("chk-auto-rotate").checked;
  const stopOnEmail = document.getElementById("chk-stop-on-email").checked;
  const jsFbEl = document.getElementById("chk-js-fallback");
  const useJsFallback = jsFbEl ? jsFbEl.checked : false;

  // 如果启用了浏览器站点或 JS 渲染兜底，先检查纯净登录窗口是否仍未关闭
  const needsBrowser = useJsFallback || enabledSites.some((s) => s.id !== "bing");
  if (needsBrowser) {
    try {
      const stRes = await fetch(`${BRIDGE_URL}/api/browser/status`);
      const stJson = await stRes.json();
      if (stJson.native_login_open) {
        const autoClose = confirm(
          "检测到你刚才打开的「纯净登录浏览器窗口」尚未关闭（正在占用 Cookie 目录）。\n\n" +
          "• 点击「确定」：自动关闭该登录窗口并保存 Cookie，随后立即开始爬取\n" +
          "• 点击「取消」：先回去完成登录"
        );
        if (!autoClose) return;
        await fetch(`${BRIDGE_URL}/api/browser/close`, { method: "POST" });
        await checkBrowserEngine();
      }
    } catch {}
  }

  crawlerStopFlag = false;
  const btn = document.getElementById("btn-run-crawl");
  const stopBtn = document.getElementById("btn-stop-crawl");
  btn.disabled = true;
  stopBtn.disabled = false;
  btn.textContent = "⏳ 爬取中...";

  const resultHeaders = ["公司", "email", ...validRules.map((r) => r.field).filter((f) => f !== "email"), "cc", "备注", "核验日志"];
  const uniqueHeaders = Array.from(new Set(resultHeaders));
  appendConsole(`\n========== 启动多站点批量爬虫（${rawLines.length} 家企业，启用站点：${enabledSites.map((s) => s.name).join(" → ")}）==========`);

  for (let i = 0; i < rawLines.length; i++) {
    if (crawlerStopFlag) {
      appendConsole("[系统] 爬虫任务已手动中止。");
      break;
    }
    const parts = rawLines[i].split(/[,，]/);
    const company = (parts[0] || "").trim();
    const url = (parts[1] || "").trim();
    const cKey = normCompanyKey(company);
    const existingMatch = state.researchRows.find((r) => normCompanyKey(r["公司"] || r["公司名称"] || "") === cKey);
    const contactMatch = state.rows.find((r) => normCompanyKey(r["公司"] || r["公司名称"] || "") === cKey);
    const importedMatch = crawlerImportedMap.get(cKey);
    let workingRow = { ...(importedMatch || existingMatch || contactMatch || { 公司: company }) };
    if (!workingRow["公司"]) workingRow["公司"] = company;
    if (url && !workingRow["官网"]) workingRow["官网"] = url;
    let allLogs = [];
    let foundAnyEmail = Boolean((workingRow["email"] || "").trim() && i === -1); // reset per fresh crawl

    const pct = Math.round(((i + 1) / rawLines.length) * 100);
    setPetBusy("多站点爬虫中", pct, `(${i + 1}/${rawLines.length}) ${company}`, `${pct}%`);

    for (let sIdx = 0; sIdx < enabledSites.length; sIdx++) {
      if (crawlerStopFlag) break;
      const site = enabledSites[sIdx];

      if (site.id !== "bing" && site.used >= site.quota) {
        appendConsole(`[额度切换] ${site.name} 今日额度已满（${site.used}/${site.quota}），自动跳过切换下一站点。`);
        if (!autoRotate) break;
        continue;
      }

      let retrySameSite = true;
      while (retrySameSite && !crawlerStopFlag) {
        retrySameSite = false;
        try {
          const res = await fetch(`${BRIDGE_URL}/api/crawl-company`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              company,
              url,
              siteId: site.id,
              customUrlTpl: site.customUrl || "",
              customRules: validRules,
              useJsFallback,
              baseRow: workingRow,
            }),
          });
          const json = await res.json();
          if (json.logs && json.logs.length) {
            appendConsole(json.logs);
            allLogs.push(...json.logs);
          }

          if (json.ok && json.row) {
            site.used = (site.used || 0) + 1;
            workingRow = json.row;
            if ((workingRow["email"] || "").trim()) foundAnyEmail = true;
            renderCrawlerSites();
          } else if (json.status === "quota_exceeded") {
            site.used = site.quota;
            renderCrawlerSites();
            appendConsole(`[额度切换] ${site.name} 触发平台上限，已标记今日用尽并切换下一站点。`);
            if (!autoRotate) sIdx = enabledSites.length;
          } else if (json.status === "anti_debug") {
            appendConsole(`[反调试] ${site.name} 仍触发反调试页：${json.error}`);
            const retry = confirm(
              `[${site.name}] ${json.error}\n\n` +
              `提示：已内置反 disable-devtool 注入；若页面仍被拦截，请确认没有手动按 F12 打开开发者工具，或在浏览器中刷新页面后重试。\n` +
              `• 点击「确定」：重试当前企业\n` +
              `• 点击「取消」：跳过 ${site.name}，自动切换下一站点`
            );
            if (retry) {
              retrySameSite = true;
            } else if (!autoRotate) {
              sIdx = enabledSites.length;
            }
          } else if (json.status === "need_login" || json.status === "captcha") {
            const retry = confirm(
              `[${site.name}] ${json.error}\n\n` +
              `请在弹出的浏览器窗口中手动完成登录或验证。\n` +
              `• 点击「确定」：我已完成，重试当前企业\n` +
              `• 点击「取消」：跳过 ${site.name}，自动切换下一个站点`
            );
            if (retry) {
              retrySameSite = true;
            } else if (!autoRotate) {
              sIdx = enabledSites.length;
            }
          } else {
            appendConsole(`[跳过] ${site.name} 失败：${json.error || "未知错误"}`);
            if (!autoRotate) sIdx = enabledSites.length;
          }
        } catch (e) {
          appendConsole(`[错误] ${company} @ ${site.name} 请求异常: ${e.message}`);
          if (!autoRotate) sIdx = enabledSites.length;
        }
      }

      if (stopOnEmail && foundAnyEmail) {
        break;
      }
    }

    workingRow["核验日志"] = allLogs.join(" | ");
    const rowHeaders = Array.from(new Set([...uniqueHeaders, ...Object.keys(workingRow)]));
    applyResearchChanges(rowHeaders, [workingRow], { overwriteAll: true, allowAdd: true });
    await saveState();
    renderResearchTable();
  }

  btn.disabled = false;
  stopBtn.disabled = true;
  btn.textContent = "🕷️ 开始按词条批量爬取";
  setPetIdle(`多站点爬虫完成，共处理 ${rawLines.length} 家企业`);
});

// ================= 结果总表渲染与 Excel/CSV 导出 =================
function scheduleResearchSave() {
  if (researchSaveTimer) clearTimeout(researchSaveTimer);
  researchSaveTimer = setTimeout(() => {
    saveState();
    renderContextMeter();
  }, 250);
}

function switchToCrawlerAndLoad(rows, label, headersHint = []) {
  const loaded = loadRowsIntoCrawler(rows, label, headersHint);
  if (!loaded) return;
  const crawlerTab = document.querySelector('.rtab[data-rtab="crawler"]');
  if (crawlerTab) crawlerTab.click();
  const panel = document.getElementById("rtab-crawler");
  if (panel) panel.scrollIntoView({ behavior: "smooth", block: "start" });
}

function renderResearchTable() {
  const thead = document.querySelector("#research-table thead");
  const tbody = document.querySelector("#research-table tbody");
  if (!state.researchHeaders || !state.researchHeaders.length) {
    state.researchHeaders = ["公司", "官网", "email", "cc", "联系人", "主营业务", "备注", "核查状态"];
  }
  const headers = state.researchHeaders;
  const rows = state.researchRows || [];
  document.getElementById("research-count").textContent = rows.length;

  thead.innerHTML =
    "<tr>" +
    headers.map((h, hIdx) => {
      const safeH = escapeHtmlSimple(h);
      const delCol = headers.length > 1
        ? `<button type="button" class="col-del-btn" data-del-col="${hIdx}" title="删除列「${safeH}」">×</button>`
        : "";
      return `<th><span class="th-inner"><span>${safeH}</span>${delCol}</span></th>`;
    }).join("") +
    "<th>操作</th></tr>";

  tbody.innerHTML = rows
    .map((r, rIdx) => {
      const tds = headers.map((h, hIdx) => {
        const val = String(r[h] ?? "");
        const safeVal = escapeHtmlSimple(val);
        if (h === "核验日志" && val) {
          return `<td><div class="row-ops-cell"><button type="button" class="log-cell-btn" data-view-log="${rIdx}">🔍 日志</button><button type="button" class="col-del-btn" data-clear-log="${rIdx}" title="清空此条日志">×</button></div></td>`;
        }
        const cls = (h === "公司" || h === "官网" || h === "备注" || h === "主营业务" || h === "核验日志")
          ? "cell-input wide"
          : (h.toLowerCase() === "email" || h === "邮箱" || h === "cc" || h === "电话")
            ? "cell-input mid"
            : "cell-input";
        return `<td class="editable-cell"><input type="text" class="${cls}" value="${safeVal}" title="${safeVal}" data-edit-r="${rIdx}" data-edit-h="${hIdx}" /></td>`;
      }).join("");
      return `<tr>${tds}<td><div class="row-ops-cell"><button type="button" class="row-crawl-btn" data-crawl-row="${rIdx}" title="送去传统爬虫补全此公司">🕷️</button><button type="button" class="row-del-btn" data-del-row="${rIdx}" title="删除此行">🗑️</button></div></td></tr>`;
    })
    .join("");

  // 表头删除列
  thead.querySelectorAll("[data-del-col]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const hIdx = Number(btn.dataset.delCol);
      const colName = state.researchHeaders[hIdx];
      if (!confirm(`确定删除整列「${colName}」吗？（该列数据将被移除）`)) return;
      state.researchHeaders.splice(hIdx, 1);
      state.researchRows.forEach((r) => { delete r[colName]; });
      await saveState();
      renderResearchTable();
      renderContextMeter();
    });
  });

  // 单元格直接编辑（input 实时写入内存 + 防抖保存，不触发全表重绘避免失焦）
  tbody.querySelectorAll(".cell-input").forEach((inp) => {
    inp.addEventListener("input", () => {
      const rIdx = Number(inp.dataset.editR);
      const colName = state.researchHeaders[Number(inp.dataset.editH)];
      if (state.researchRows[rIdx] && colName) {
        state.researchRows[rIdx][colName] = inp.value;
        inp.title = inp.value;
        scheduleResearchSave();
      }
    });
    inp.addEventListener("change", () => {
      saveState();
      renderContextMeter();
      updateAgentModeHint();
    });
  });

  tbody.querySelectorAll("[data-clear-log]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const rIdx = Number(btn.dataset.clearLog);
      if (state.researchRows[rIdx]) state.researchRows[rIdx]["核验日志"] = "";
      await saveState();
      renderResearchTable();
    });
  });

  tbody.querySelectorAll("[data-crawl-row]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const row = state.researchRows[Number(btn.dataset.crawlRow)];
      if (row) switchToCrawlerAndLoad([row], row["公司"] || "单行公司", state.researchHeaders);
    });
  });

  tbody.querySelectorAll("[data-del-row]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const idx = Number(btn.dataset.delRow);
      state.researchRows.splice(idx, 1);
      await saveState();
      renderResearchTable();
      renderContextMeter();
    });
  });

  tbody.querySelectorAll("[data-view-log]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const row = state.researchRows[Number(btn.dataset.viewLog)];
      if (!row) return;
      openPromptModal({
        title: `🔍 爬虫核验日志 — ${row["公司"] || ""}`,
        desc: "以下为该企业爬取过程中的完整 Console 搜索与提取记录，可用于核验邮箱和字段准确性（导出 Excel/CSV 时也会自动包含此列）。",
        text: String(row["核验日志"] || "").split(" | ").join("\n"),
        showConfirm: false,
      });
    });
  });
}

document.getElementById("btn-add-research-row").addEventListener("click", async () => {
  const newRow = {};
  (state.researchHeaders || ["公司", "官网", "email", "cc", "联系人", "主营业务", "备注"]).forEach((h) => {
    newRow[h] = "";
  });
  state.researchRows.push(newRow);
  await saveState();
  renderResearchTable();
  const rIdx = state.researchRows.length - 1;
  const firstInp = document.querySelector(`.cell-input[data-edit-r="${rIdx}"][data-edit-h="0"]`);
  if (firstInp) {
    firstInp.focus();
    firstInp.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }
});

document.getElementById("btn-add-research-col").addEventListener("click", async () => {
  const col = (prompt("请输入新列名（例如：地区、电话、产品线）：") || "").trim();
  if (!col) return;
  if (state.researchHeaders.includes(col)) return alert(`列「${col}」已存在！`);
  state.researchHeaders.push(col);
  state.researchRows.forEach((r) => { r[col] = ""; });
  await saveState();
  renderResearchTable();
});

document.getElementById("btn-send-research-to-crawler").addEventListener("click", () => {
  switchToCrawlerAndLoad(state.researchRows, "调研/爬虫结果总表", state.researchHeaders);
});

document.getElementById("research-file-input").addEventListener("change", async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  const formData = new FormData();
  formData.append("file", file);
  try {
    const res = await fetch(`${BRIDGE_URL}/parse-table`, { method: "POST", body: formData });
    const json = await res.json();
    if (!json.ok) return alert("导入失败：" + json.error);
    const { added, updated, deleted } = applyResearchChanges(json.headers || [], json.rows || [], {
      allowAdd: true,
      overwriteNonEmpty: true,
      deleteCompanies: json.delete_companies || [],
    });
    await saveState();
    renderResearchTable();
    renderContextMeter();
    setPetIdle(`已导入 ${file.name}：+${added} / 改${updated} / 删${deleted}`);
  } catch (err) {
    alert("导入失败：" + err.message);
  }
  e.target.value = "";
});

document.getElementById("btn-clear-research").addEventListener("click", async () => {
  if (state.researchRows.length && !confirm("确定清空调研/爬虫结果总表吗？")) return;
  state.researchRows = [];
  crawlerImportedRows = [];
  crawlerImportedMap = new Map();
  await saveState();
  renderResearchTable();
  renderContextMeter();
  updateAgentModeHint();
  const cCount = getTableCompanyNames(state.rows).length;
  setPetIdle(cCount > 0 ? `结果总表已清空（提示：发件表格仍有 ${cCount} 家）` : "结果总表已清空");
});

document.getElementById("btn-import-to-contacts").addEventListener("click", async () => {
  if (!state.researchRows.length) return alert("当前没有可导入的调研/爬虫结果");
  state.headers = [...state.researchHeaders];
  state.rows = [...state.researchRows];
  await saveState();
  renderTable();
  renderVarChips();
  renderContextMeter();
  switchView("workspace");
  setPetIdle(`已导入 ${state.rows.length} 条至发件表格 📥`);
});

document.getElementById("btn-export-research-csv").addEventListener("click", () => {
  if (!state.researchRows.length) return alert("暂无可导出的数据");
  const headers = state.researchHeaders;
  const lines = [headers.join(",")];
  state.researchRows.forEach((r) => {
    lines.push(headers.map((h) => `"${String(r[h] || "").replace(/"/g, '""')}"`).join(","));
  });
  const blob = new Blob(["\uFEFF" + lines.join("\n")], { type: "text/csv;charset=utf-8;" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "邮点多_调研与爬虫结果.csv";
  a.click();
});

document.getElementById("btn-export-research-xlsx").addEventListener("click", async () => {
  if (!state.researchRows.length) return alert("暂无可导出的数据");
  try {
    const res = await fetch(`${BRIDGE_URL}/api/export-xlsx`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        headers: state.researchHeaders,
        rows: state.researchRows,
        filename: "邮点多_调研与爬虫结果.xlsx",
      }),
    });
    if (!res.ok) return alert("导出 Excel 失败");
    const blob = await res.blob();
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "邮点多_调研与爬虫结果.xlsx";
    a.click();
    setPetIdle("Excel 表格已导出 📊");
  } catch (e) {
    alert("导出 Excel 失败：" + e.message);
  }
});

function renderAll() {
  updateBadges();
  renderVarChips();
  renderTable();
  renderDrafts();
  renderSent();
  renderInbox();
  renderSettings();
  renderLLMConfig();
  renderAgentChat();
  renderCrawlerRules();
  renderCrawlerSites();
  updateAgentModeHint();
  renderAgentToolsConfig();
  renderContextMeter();
  renderResearchTable();
  renderTokens();
}

loadState();
