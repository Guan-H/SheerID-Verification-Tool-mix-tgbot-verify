# FINDINGS 2026-12-02-逆向-Google-One-学生优惠所用的-SheerID-验证服务-还原客户端状态机-REST

## SheerID 客户配置把不在白名单的 locale 静默降级为 en-US（?locale=ja-JP 无效）
- severity: low
- status: verified
- confidence: verified
- vuln_class: i18n-misconfiguration
- target: https://services.sheerid.com/verify/67c8c14f5f17a83b745e3f82/
发布页把 locale 白名单硬编码在 inline_3.js:23（46 项），且只含 `ja` 不含 `ja-JP`。inline_3.js:27-36 的逻辑是：`locale` 参数不在白名单就直接丢弃，再取 `programConfigurationLocales[0]` 作为 `activeLocale`，本 program 该值为 `en-US`。因此传 `?locale=ja-JP` 时页面仍按 en-US 渲染，只有 `ja`/`zh`/`zh-CN` 等白名单内的值生效。实际影响：任何依赖 URL locale 做「地区一致性」的策略都会失效——例如本项目 server 端配置 `SHEERID_BROWSER_LOCALE=ja-JP` 却对日本院校申报时，页面语言与 Accept-Language 均为 en-US，形成 locale 与申报地区的矛盾信号；同时后端返回的 verification.locale 是订单创建时的值（实测 `zh`），与页面渲染语言不一致。这是纯读代码才能发现的降级路径，肉眼观察页面语言不会暴露。
evidence: E-001
repro: .\venv\Scripts\python.exe tools\re_sheerid.py bundle; 然后读 samples/sheerid_web/inline_3.js 第 23 行白名单与第 27-36 行 locale 选择逻辑

## 身份级风控在个人信息落库瞬间判定，文档从未被读取即拒单
- severity: medium
- status: verified
- confidence: verified
- vuln_class: anti-automation-timing
- target: https://services.sheerid.com/rest/v2/verification/{vid}/step/collectStudentPersonalInfo
对 15+ 张真实验证单逐张 GET `/rest/v2/verification/{vid}` 并按秒对齐时间戳，得到一致的时序：`collectStudentPersonalInfo` 提交成功 → 同秒内 `updated` 变为该次提交的时间 → 随后（0–60 秒内、多数在数秒内）`errorIds=["fraudRulesReject"]`、`errorDetailId="troubleVerifying"`。判定**早于**邮件确认链接被打开（实测一例：提交 09:13:22 判死，确认链接 09:13:51 才被打开；另一例：判死 17:20:46，确认邮件 17:20:49 才发出），且 `lastResponse.documents` 始终为空数组——文档一次都没有被读取。据此可排除：文档内容/格式/容器、渲染保真度、打字节奏、点确认链接的动作、是否同会话。剩余的未定变量只有提交瞬间可被服务端计算的上下文（邮箱字符串、出口 IP 段、浏览器指纹、姓名+生日组合、Google 账号）。`sheerid.js` 里该错误码与 `docReviewLimitExceeded`、`verificationLimitExceeded` 一起被硬编码为「硬停」集合，UI 不做重试。工程含义：在此类系统上做基于材料的"过审率优化"是无效功，闭环点在身份/网络上下文，不在文档。
evidence: E-001, E-002
repro: .\venv\Scripts\python.exe tools\re_sheerid.py probe --vid <VID>; 读 probe_<VID>.json 的 currentStep/errorIds/updated，与 Gmail 里该 vid 的确认邮件 Date 头逐秒对比
