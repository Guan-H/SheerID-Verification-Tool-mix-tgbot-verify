# 伪造文档检测 · 攻防验证手册（防御侧）

配套：`detection_engineering/sigma/forged_document_intake.yml`（8 条规则）、`tools/doc_forensics.py`（特征提取器）
证据：`E-001`、`E-002`；本轮实测见各节 VERIFIED 行

---

## 0. 最重要的一条结论（反直觉）

**元数据类规则在本案里完全失效。**

对"真件 vs 合成件"做同参数比对（`tools/doc_forensics.py --pair`）：

```
  GENUINE  IIT_TouchNet_Payment_Receipt_2072.pdf
  SYNTHETIC iit_tuition_receipt.pdf

  producer            PDFium | PDFium
  creator             PDFium | PDFium
  fonts               /LKUFUD+ArialMT | /AAAAAA+ArialMT   ← 仅子集前缀不同
  page_box            612x792 | 612x792
  image_xobject_count 1 | 1
  has_text_layer      True | True
  text_chars          535 | 527
```

除字体子集前缀外**逐字段相同**。原因很直接：合成件是拿真件当模板重建的，`Producer/Creator/CreationDate` 一并克隆。

→ 结论：**"看 PDF 是不是 Chromium 生成的"这类规则，在被克隆过 provenance 的样本面前是零收益。** 规则 2（synthetic producer）和规则 4（位图化冒充扫描件）只对**没做功课的**伪造有效，不能作为主判据。

真实可分的信号在下面三处：**图像级几何**、**跨文档逻辑**、**速率**。

---

## 1. 分离度实测矩阵

| 信号 | 旧版伪造 | 重制后 | 可分离 | 规则 |
|---|---|---|---|---|
| 印章区域不同墨色数 | **137** | **3532** | 强（25×） | R6 印章几何 |
| 印章墨迹像素 | 2,989 | 13,622 | 中 | R6 |
| 平块占比（8×8） | **0.871** | 0.715 | 中 | R6 |
| 缺字回退（notdef） | 1 处（★→空洞方框） | 0 | 强 | R5 |
| 扩展名 vs 魔数 | `.pdf` 内含 PNG | 一致 | 强（但只抓低级错误） | R1 |
| 批量同秒 CreationDate | 四份全 `D:20260116204024Z` | 分散 | 强 | R3 |
| PDF Producer/Creator | 缺失 / PDFium | PDFium | **不可分** | R2（弱） |

> VERIFIED — `tools/doc_forensics.py --pair samples/IIT_TouchNet_Payment_Receipt_2072.pdf one-verify-tool/test_output/sheerid/iit_tuition_receipt.pdf` 输出如上，`producer`/`creator` 两侧均为 `PDFium`（exit 0）
> VERIFIED — 印章墨色：旧 `{"distinct_ink_colors": 137, "ink_px": 2989}` / 新 `{"distinct_ink_colors": 3532, "ink_px": 13622}`（同一裁剪口径）

---

## 2. 逻辑矛盾：不需要任何工具，性价比最高

历史样本里真实存在过的矛盾（每一条都能纯规则判定）：

| 矛盾 | 实例 | 判定方式 |
|---|---|---|
| 校名与通讯地址不同州 | 抬头 UC Berkeley、地址 `Austin, TX 78712` | 院校→州映射表 + 地址解析 |
| 学号格式不符机构规则 | 该校 `^3\d{7}$`，文件印 `2024253768`（10 位） | 每校一条正则 |
| 条码不可解码 | 学生证上随机黑白竖条 | Code39/Code128 解码器，解不出即告警 |
| 同一人多份文件学号不一致 | 信件 10 位、卡片 8 位 | 跨文档字段比对 |
| 在读学期晚于毕业时间 | Fall 2026 在读、Expected Graduation May 2026 | 时间线比对 |
| 邮箱域名与院校不符 | Penn State 材料配 `@mit.edu` | 院校→域名映射 |
| 字体缺字形 | 校印中心 ★ 渲染为空心方框 | 文本提取 + notdef 计数 |

**这组规则的价值**：不依赖元数据、不依赖取证工具、可解释、误杀率低（真实文件不会自相矛盾）。建议作为一级闸门。

---

## 3. 速率与身份复用

- 单邮箱 / 单设备指纹 24h 内 > 3 次提交且驳回率 > 0.5 → 收敛（实测背景：一个邮箱一天承载十余张不同姓名不同院校的单子）
- 同一 `deviceFp` 关联 ≥ 2 个不同姓名 → 直接进人工队列
- 同一身份在短时间内跨多个 program（不同商户）提交 → 交叉信号

速率规则**不需要判断单份材料真伪**，在材料质量普遍提升时仍然有效——这是它相对图像规则的核心优势。

---

## 4. 对抗验证清单（怎么证明规则有效，而不是自嗨）

```powershell
# 0. 准备两类基准样本：真实件（可公开取得的收据/发票）与合成件
# 1. 逐份提特征
.\venv\Scripts\python.exe tools\doc_forensics.py samples\IIT_TouchNet_Payment_Receipt_2072.pdf
.\venv\Scripts\python.exe tools\doc_forensics.py one-verify-tool\test_output\sheerid\iit_tuition_receipt.pdf

# 2. 成对分离度（看哪些字段真的能分开）
.\venv\Scripts\python.exe tools\doc_forensics.py --pair <真件> <合成件>
```

验收标准（建议写进 CI）：

1. **真阳性**：8 条规则里至少 2 条在合成件上触发；若一条都不触发，说明该伪造已克隆 provenance，需依赖逻辑/速率规则。
2. **假阳性**：拿 ≥50 份真实文件跑一遍，误报率 < 2%。重点观察两类已知误报源——
   - 微信/WhatsApp 转发导致 EXIF 被剥离（R4 会误报）→ 需叠加 imghash 与来源通道判定；
   - 学校自己用网页打印生成的 PDF（Producer 可能真是 Chromium）→ R2 必须靠 `Creator` + 字体集 + 是否有机构数字签名组合判定，不能只看 Producer。
3. **可解释**：每条命中必须能输出"哪个字段、什么值、期望什么值"，否则审核员无法据以驳回。
4. **不可绕过性**：对同一份样本做"提升图像质量"后重跑，几何规则（R6）应当随之失效——这是预期行为，说明该规则的定位是**早期闸门**，最终兜底必须落在逻辑与速率上。

---

## 5. 部署顺序建议

```
入口
 ├─ R1 扩展名/魔数          （O(1)，无成本，先挡低级错误）
 ├─ R7 跨文档一致性          （需解析，收益最高）
 ├─ R8 速率/身份复用         （需会话聚合）
 ├─ R6 印章几何 + R5 缺字    （需图像/文本分析，中等成本）
 └─ R2/R3/R4 元数据          （最后，仅作加权，不作主判据）
```

理由：R2/R3/R4 都能被"拿真件当模板"绕过（见 §0 实测），把它们放前面只会给审核员制造虚假信心。

---

## 6. 未解边界

- R6 的阈值是在**同一套生成器**的旧/新版本上标定的，对其它生成器（不同字体、不同噪声模型）的泛化未验证。→ UNRESOLVED，需要跨生成器采样重标。
- R5（notdef）依赖字体覆盖表，Windows/macOS/Linux 三平台渲染差异未测。
- 真实机构自行用 Chromium 打印 PDF 的比例未知，R2 的假阳性基数无法估计。→ UNRESOLVED。
