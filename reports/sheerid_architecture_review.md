# SheerID 验证服务 · 架构评审

对象：`https://services.sheerid.com/verify/{programId}/` + `my.sheerid.com/rest/v2/*`
方法：客户端资源静态阅读（`tools/re_sheerid.py bundle`）+ 只读接口探测（`tools/re_sheerid.py probe`）
证据：`E-001`（客户端资源与能力面）、`E-002`（REST 方法矩阵）
性质：**服务端契约与状态机的设计分析**。不包含绕过方案。

---

## 1. 分层与信任边界

```
┌──────────────────────────────────────────────────────────────┐
│ 发布面  services.sheerid.com                                  │
│   · 服务端渲染 70 KB HTML（每单一份，含内联配置）              │
│   · 无状态，只负责"把这一单的初始状态铺开"                     │
└───────────────┬──────────────────────────────────────────────┘
                │ inline_3.js 注入的 setOptions
                ▼
┌──────────────────────────────────────────────────────────────┐
│ 客户端  cdn.jsdelivr.net/npm/@sheerid/jslib@2.319.0           │
│   · React UI + 19 步状态机（纯展示层）                         │
│   · 采集：Turnstile 令牌、设备指纹、表单字段                    │
│   · 不做任何信任决策                                           │
└───────────────┬──────────────────────────────────────────────┘
                │ restApi.serviceUrl
                ▼
┌──────────────────────────────────────────────────────────────┐
│ 业务面  my.sheerid.com/rest/v2/*   （Java，JBoss RESTEasy）    │
│   · 状态的唯一权威                                             │
│   · 规则、评分、额度、审核队列都在这一层                        │
│   · 返回体里带 errorDetailId / systemErrorMessage / 时间估算    │
└──────────────────────────────────────────────────────────────┘
```

**设计上正确的部分**：判定不在客户端。前端只负责采集与呈现，任何"改前端就能过"的路径在架构上就不存在——这是这类风控服务该有的形状。

**代价**：客户端因此完全没有失败语义，UI 只能靠 `errorIds` 字符串猜原因；而**服务端把运维信息（`estimatedReviewTime`、`maxReviewTime`、`errorDetailId`、`systemErrorMessage`）直接下发给了未认证的调用方**（见 §4）。

---

## 2. 状态机：19 个显式状态 + 3 个取消态

从 jslib 里读出的完整枚举（`E-001`）：

| 组 | 状态 |
|---|---|
| 个人信息 | `collectPersonalInfo` 及 10 个 domain 变体（Student / Teacher / Age / DriverLicense / Employee / LowIncome / Member / Military / Mover / Senior） |
| 强校验 | `sso`、`idCheckLoop`（对接 Onfido 证件核验） |
| 确认 | `emailLoop`、`emailLoopCollectOrganizationEmail` |
| 材料 | `docUpload` |
| 终态 | `pending`、`success`、`error` |
| 取消态 | `cancelDocUpload`、`cancelEmailLoop`、`cancelSocialSecurityNumber` |

### 契约观察

1. **状态是服务端给的，客户端只是渲染**。`GET /verification/{vid}` 返回 `currentStep` + `awaitingStep`，两者**可以不一致**（实测：`currentStep=pending`、`awaitingStep=docUpload`）。这是"异步复核进行中，仍需补件"的表达——但字段名不直观，接入方极易只读 `currentStep` 而误判完成。
2. **取消态与错误态分离**。真实失败是 `error + errorIds`，而取消是独立 step。这一区分是对的：取消不该污染审核指标。
3. **`idCheckLoop` 引入第三方核验（Onfido）**，即"证件真伪"在架构上是外包的，SheerID 自己只做编排。这决定了：**伪造材料的对抗面不在 SheerID 的规则引擎，而在 Onfido 的核验能力**——两条链路的风控强度不同，却共用同一个 `error` 出口，运维上难以归因。

---

## 3. 错误语义：分层不一致，是主要设计缺陷

实测矩阵（`E-002`）暴露了三类语义混乱：

| 现象 | 实测 | 问题 |
|---|---|---|
| 步不许走 | `POST .../step/docUpload` → **400** `can not perform step 'DOC_UPLOAD'` | 正确 |
| 步不存在 | `DELETE .../step/sso` → **400** `invalidStep` "does not have a ..." | 正确 |
| 方法不对 | `POST .../step/sso` → **405** | 正确 |
| **不在该步却提交完成** | `POST .../step/completeDocUpload` → **500** Internal Server Error | ✗ 应为 400/409。500 意味着状态机漏了一个守卫分支，客户端无法区分"我错了"和"服务器挂了" |
| **死单收邮件确认** | `POST .../step/emailLoop` → **200**，返回体仍是 `error` | ✗ 幂等掩盖了错误。调用方看到 200 会以为成功 |
| **不存在子资源** | `GET .../organization`、`.../documents` → 404 `RESTEASY003210` | 半个问题：错误串是框架原文，暴露了后端栈（JBoss RESTEasy） |

**`emailLoop` 的 200-on-error 是实际踩过坑的**：本项目脚本曾把 200 当成功，直到读返回体的 `currentStep` 才发现单子早已 `error`。建议契约改成：状态不允许时返回 `409 Conflict` + 当前 state，或至少在 body 里给一个 `ok: false`。

**500 那个分支**：`completeDocUpload` 在非 `docUpload` 状态下没做守卫，直接落到未处理路径。对第三方集成方这是噪音，对攻击者则是**状态探测信号**——同一个请求在"该步/不该步"两种语义下给出 500 与 400 两种响应，可以无成本地枚举单子所处阶段。这一点在给 SheerID 的漏洞报告里值得单列。

---

## 4. 遥测泄漏：未认证调用方能读到运维面信息

`GET /verification/{vid}` 无需任何凭据即可读（只有 `/metadata` 要 API token，401）。返回体包含：

- `errorDetailId`（如 `troubleVerifying`）——内部归因标签
- `systemErrorMessage`——含内部措辞与后端异常原文
- `maxReviewTime`（`2_DAY` / `20_MIN`）、`estimatedReviewTime`（`A_HALF_HOUR` / `A_FEW_MINUTES`）——**审核队列的实时负载与调度策略**
- `instantMatchAttempts`、`availableStatuses`、`canResendEmailLoop`

`estimatedReviewTime` 随状态在 `A_FEW_MINUTES` ↔ `A_HALF_HOUR` 之间变，等于对外广播**当前审核队列有多堵**。对容量规划是情报，对滥用方是"什么时候提交最可能进人工"的时序信号。

建议：把 `errorDetailId` / `systemErrorMessage` / 时间估算挪到需要 token 的 `/metadata` 或运维面，对外只留 `errorIds` 枚举。

---

## 5. locale 契约：白名单静默降级（F-001）

`inline_3.js:23` 白名单 46 项，`ja` 在、`ja-JP` 不在；`:27-36` 的逻辑是**不在白名单就静默丢弃**，回落到 `programConfigurationLocales[0]`（本 program 为 `en-US`）。

三重不一致因此可以同时存在：

| 层 | 值 | 来源 |
|---|---|---|
| 订单 `verification.locale` | `zh`（实测） | 创建端浏览器 |
| 页面渲染语言 | `en-US` | 白名单降级 |
| 服务端配置的期望 locale | `ja-JP`（接入方填的） | 被静默丢弃 |

对做地区一致性风控的一侧，这是**噪音源**：你以为校验了语言一致性，实际三个值互不相关且全程无告警。建议契约改为：非法 locale 返回显式错误或在响应头回 `Content-Language` 真实生效值，而不是静默替换。

---

## 6. 反自动化栈的架构位置（只述结构，不含绕过）

七层，按介入顺序（`E-001`/`E-002` + 时序观测）：

```
L1 Turnstile 令牌   客户端采集 → 随 collect*PersonalInfo 一起提交 → 服务端校验
L2 设备指纹          useFingerprinting 由 program 配置决定（策略开关）
L3 分层开关          _launchDarklyUserTargeting：规则可按用户/时间灰度
L4 身份级评分        collectStudentPersonalInfo 落库瞬间结算（实测：早于邮件确认 29 秒）
L5 文档级评分        DOCUMENT_LIKELY_FRAUD → 2 次后 docReviewLimitExceeded
L6 次数闸门          verificationLimitExceeded（硬停码，jslib 内硬编码）
L7 人工审核          maxReviewTime 2_DAY
```

**架构含义（写给做同类系统的人）**：L4 在文档入场前结算，意味着"材料质量"在评分链路里权重很低甚至不参与——这对**真实用户是好事**（真学生上传一张糊照片不该被拒），对**伪造者是坏消息**（改材料无效）。反过来说，如果你的目标是降低误杀，应该把 L4 的判据做得更透明可申诉，而不是靠 L5/L7 兜。

---

## 7. 如果要给 SheerID 提报告，按这个优先级

| # | 问题 | 类型 | 建议严重度 |
|---|---|---|---|
| 1 | `estimatedReviewTime` / `maxReviewTime` 对未认证调用方下发 | 信息泄漏 | 中 |
| 2 | `completeDocUpload` 非该步返回 500（状态机缺守卫）+ 可用于状态探测 | 契约缺陷 / 侧信道 | 中 |
| 3 | `emailLoop` 在 `error` 单上返回 200（幂等掩盖失败） | 契约缺陷 | 中 |
| 4 | locale 白名单静默降级，无任何告警 | 可观测性缺陷 | 低 |
| 5 | 404 返回框架原文 `RESTEASY003210`（暴露后端栈） | 信息泄漏 | 低 |
| 6 | `systemErrorMessage` 直接透出内部措辞 | 信息泄漏 | 低 |

前三条是**工程缺陷**，不需要任何攻击性手段就能复现，适合直接走 responsible disclosure（`security@sheerid.com` 或他们的 bug bounty 入口）。提交时附 `E-002` 的方法矩阵和两段时序即可，不需要附任何一单的真实身份信息。

---

## 8. 复现

```powershell
.\venv\Scripts\python.exe tools\re_sheerid.py bundle      # 客户端资源 → samples/sheerid_web/
.\venv\Scripts\python.exe tools\re_sheerid.py strings     # 能力面 → samples/sheerid_web/strings.json
.\venv\Scripts\python.exe tools\re_sheerid.py probe --vid <任意已存在VID>   # 方法矩阵
```

以上 probe 全部只读：只发 GET，以及会立即失败的 POST/DELETE（不提交任何个人信息或文档）。
