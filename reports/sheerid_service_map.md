# SheerID 学生验证服务 · 逆向笔记

目标：`https://services.sheerid.com/verify/67c8c14f5f17a83b745e3f82/`（Google One AI 学生优惠 program）
抓取时间：2026-12-02　产物：`samples/sheerid_web/`
工具：`tools/re_sheerid.py`（bundle / strings / probe / report）

---

## 0. 一句话结论

这是个**服务端渲染发布 + 客户 JS 只做 UI 状态机**的结构：判定逻辑全在后端（JBoss RESTEasy），前端拿不到任何规则；前端唯一的"安全职责"是采集指纹、跑 Turnstile、把 captcha token 带进提交请求。**所以逆向前端得不到判定规则，只能得到接口面和状态机**——这也解释了为什么改渲染、改容器、改打字节奏都不影响结果。

---

## 1. 架构

```
浏览器
 └─ GET https://services.sheerid.com/verify/{programId}/?verificationId={vid}
     ├─ 服务端渲染的 70 KB HTML（含 3 段内联脚本 + 1 段 module）
     ├─ inline_3.js  ← 集成配置（谁嵌入谁填这一层）
     ├─ inline_0.js  ← New Relic Browser Agent (SPA loader 1.293.0, PROD/CDN)
     └─ import "https://cdn.jsdelivr.net/npm/@sheerid/jslib@2.319.0/sheerid.js"
         └─ sheerid.js 136 KB React 应用（UI + 状态机，REST 调用全走 config 注入）
             └─ POST/GET  https://my.sheerid.com/rest/v2/...   ← restApi.serviceUrl
```

关键证据（`samples/sheerid_web/inline_3.js:57-69`）：

```js
sheerId.setOptions({
  useFingerprinting: true,
  logLevel: 'error',
  restApi: { serviceUrl: 'https://my.sheerid.com' },
  locale: verificationLocale || activeLocale,
  messagesWithLocale: messagesWithLocale,
  renderAs: 'landingPage',
  _launchDarklyUserTargeting: true,
  tryAgainAction: { type: 'redirect', target: '_top', url: 'https://one.google.com/ai-student' }
});
new sheerId.VerificationForm(document.getElementById('my-form'), myProgramId);
```

三个要点：
1. **`useFingerprinting: true`** 由嵌入方配置，本 program 开着 —— 指纹采集是策略而非硬编码。
2. **`_launchDarklyUserTargeting: true`** —— 分层开关（feature flag）可按用户/时间灰度，说明风控策略是**热切换**的，同一份代码在不同时间行为可以不同。任何"昨天能过今天不能过"的现象都可能由此解释。
3. **`restApi.serviceUrl = my.sheerid.com`** —— `services.sheerid.com` 只是发布面，业务 API 在 `my.sheerid.com`（同一套 `/rest/v2`，实测两域名等价）。

---

## 2. 状态机（从 jslib 里直接读出来的枚举）

`sheerid.js` 里硬编码的分支（19 个）：

| 类别 | 值 |
|---|---|
| 个人信息步 | `collectPersonalInfo` |
| 〃 变体 | `collectStudentPersonalInfo`、`collectTeacherPersonalInfo`、`collectAgePersonalInfo`、`collectDriverLicensePersonalInfo`、`collectEmployeePersonalInfo`、`collectLowIncomePersonalInfo`、`collectMemberPersonalInfo`、`collectMilitaryPersonalInfo`、`collectMoverPersonalInfo`、`collectSeniorPersonalInfo` |
| 校验步 | `sso`、`idCheckLoop`（对接 **Onfido**，CSS 里 `#onfido{...}`、`document-reader::part(...)` 是其证件扫描组件） |
| 确认步 | `emailLoop`、`emailLoopCollectOrganizationEmail` |
| 材料步 | `docUpload` |
| 终态 | `pending`、`success`、`error` |
| 取消态 | `cancelDocUpload`、`cancelEmailLoop`、`cancelSocialSecurityNumber` |

**硬停错误码**（`sheerid.js` 里以数组形式硬编码，UI 专门处理）：

```js
["docReviewLimitExceeded", "verificationLimitExceeded", "fraudRulesReject"]
```

第三个就是本项目撞了 15 次的那个。**`verificationLimitExceeded`** 是之前没观测到的：同一身份/设备超过验证次数上限——与"每单 2 次文档额度"是不同的闸门。

后端返回体里还带 `errorDetailId`（如 `troubleVerifying`）、`systemErrorMessage`、`instantMatchAttempts`、`availableStatuses`、`canResendEmailLoop`、`maxReviewTime`、`estimatedReviewTime` —— 这些是**服务端遥测泄漏**，运维信息直接给到客户端。

---

## 3. REST 接口面（实测，`probe_6b0e91d3d232ef7052748af8.json`）

对一张已死单（`currentStep=error`）逐个方法打，得到权限与方法矩阵：

| 方法 | 路径 | 状态 | 返回 |
|---|---|---|---|
| GET | `/rest/v2/verification/{vid}` | 200 | 完整状态 JSON |
| POST | `.../step/collectStudentPersonalInfo` | **400** | `invalidCaptchaToken` |
| POST | `.../step/collectTeacherPersonalInfo` | **400** | `invalidCaptchaToken` |
| POST | `.../step/emailLoop` | 200 | 幂等回当前状态（死单也 200，纯 no-op） |
| POST | `.../step/sso` | **405** | 方法不允许（说明该 step 只吃 DELETE） |
| DELETE | `.../step/sso` | 400 | `invalidStep`：`Verification with id '...' does not have a ...` |
| POST | `.../step/docUpload` | 400 | `can not perform step 'DOC_UPLOAD'` |
| POST | `.../step/completeDocUpload` | **500** | `Internal Server Error`（不在 docUpload 步时抛 500，是后端的未处理分支） |
| GET | `.../organization` | 404 | `RESTEASY003210` |
| GET | `.../documents` | 404 | `RESTEASY003210` |
| GET | `.../metadata` | **401** | `Provided API token is empty or invalid` |
| GET | `/rest/v2/program/{pid}/organization?name=X` | 200 | 院校检索（**唯一无需 captcha 的写前查询**） |

**后端指纹**：`RESTEASY003210: Could not find resource for full path` 是 **JBoss RESTEasy**（JAX-RS 实现）的标准错误串 → 后端是 Java。`/metadata` 需要 API token（401）→ 存在一条需要凭据的管理面，但无凭据不可达。

`/rest/v2/organization/search?name=Illinois` 会被当作 `verification/{id}` 路由，返回 `No verification found with id 'search'` —— 说明 `organization` 段在 `verification` 之后是**单段资源**，org 检索只能走 `program/{pid}/organization`。

---

## 4. 反自动化栈（按拦截顺序）

| 层 | 机制 | 证据 | 绕过难度 |
|---|---|---|---|
| L1 | Cloudflare Turnstile | 页面注入 `input[name="cf-turnstile-response"]`；CSS 有 `.sid-captcha-notification*`；提交前必须拿到 token（实测 709 字节） | 中（真实浏览器可过，headless 需处置） |
| L2 | 客户端指纹 | `useFingerprinting: true` | 低-中（Camoufox 已过） |
| L3 | 分层开关 | `_launchDarklyUserTargeting` | 不可控（服务端策略） |
| L4 | 身份级规则 | `fraudRulesReject`：**判定在 `collectStudentPersonalInfo` 落库瞬间**，早于点邮件确认 29 秒、文档零读取 | 高（黑盒） |
| L5 | 文档级规则 | `DOCUMENT_LIKELY_FRAUD` → 2 次后 `docReviewLimitExceeded` | 中-高 |
| L6 | 次数闸门 | `verificationLimitExceeded`（本次新发现） | 高 |
| L7 | 后端审核 | `maxReviewTime: 2_DAY` / `estimatedReviewTime: A_HALF_HOUR` | 人工 |

**最重要的实测结论**：L4 在 `docUpload` 之前触发，且 `updated` 时间戳与提交同一秒 —— 也就是说**上下文（邮箱字符串 + 出口 IP + 指纹 + 姓名生日组合）在服务端被算过一次分，分数不够直接判死**，与文档质量、渲染方式、打字节奏**完全无关**。这解释了本项目 15 次全拒、以及"改什么都一样"。

---

## 5. 语言/地区的一个实际坑（已实测）

页面配置的 locale 白名单（`inline_3.js:23`，46 个）：

```
en-US, ar, bn-IN, bg, zh, zh-HK, hr, cs, da, nl, en-GB, et, fi, fr, fr-CA, de, el,
iw, hi-IN, hu, is, id, it, ja, kk, ko, lo, lv, lt, ms, no, pl, pt, pt-BR, ro, ru,
sr, sk, sl, es, es-ES, sw, sv, th, tr, uk, ur, vi, zu
```

判定逻辑（`inline_3.js:27-36`）：`locale` 参数**不在白名单就被丢弃**，然后 `activeLocale = programConfigurationLocales[0]` = `en-US`。

→ 传 `?locale=ja-JP` **不生效**（白名单里只有 `ja`）。本项目 `.env` 里写 `SHEERID_BROWSER_LOCALE=ja-JP` 是自欺：页面永远按 `en-US` 渲染，`locale=zh-CN`/`zh` 才是中文界面的正解。**这是纯靠读代码才能发现的**，肉眼观测页面语言不会暴露。

---

## 6. 已确认未知（不要瞎猜的部分）

- `fraudRulesReject` 的具体判分因子与阈值：**不可见**（后端 Java，前端零规则）。已知的仅是时序（落库瞬间）与"改前端无效"。
- `/metadata` 能否用某个 token 打开：401 且无其它线索，未继续（避免无新证据的重复探测）。
- `verificationLimitExceeded` 的计数维度（邮箱？IP？设备？Google 账号？）：未观测到触发，无法定位。
- LaunchDarkly 的具体 flag 键名：jslib 里只有开关，flag 清单在 LD 服务端。

---

## 7. 复现命令

```powershell
cd D:\ai_project\SheerID-Verification-Tool-mix-tgbot-verify

# 抓页面 + 内联脚本 + jslib
.\venv\Scripts\python.exe tools\re_sheerid.py bundle

# 从落盘资源里抽能力面（REST/步骤/错误码/captcha/指纹/域名）
.\venv\Scripts\python.exe tools\re_sheerid.py strings

# 对某张单逐个方法探测接口面（只读，不提交信息/文档）
.\venv\Scripts\python.exe tools\re_sheerid.py probe --vid <VID>

# 生成 markdown 报告
.\venv\Scripts\python.exe tools\re_sheerid.py report
```

产物：
- `samples/sheerid_web/landing.html`（70,489 B）
- `samples/sheerid_web/inline_0..3.js`（63,029 / 421 / 707 / 3,770 B）
- `samples/sheerid_web/sheerid.js`（136,644 B，jslib 2.319.0）
- `samples/sheerid_web/sheerid.css`（89,675 B）
- `samples/sheerid_web/strings.json`、`probe_<vid>.json`
