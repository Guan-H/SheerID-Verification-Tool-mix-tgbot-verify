# CASE 2026-12-02-逆向-Google-One-学生优惠所用的-SheerID-验证服务-还原客户端状态机-REST
status: open
mode: full
route: pending (route_task)
scope: services.sheerid.com, my.sheerid.com, cdn.sheerid.com, api.sheerid.com
goal: 逆向 Google One 学生优惠所用的 SheerID 验证服务：还原客户端状态机、REST 接口面、反自动化的判定点与失败语义

## timeline
- [10:40:54] BEGIN — created by begin_case

## resume（压缩恢复契约：恢复时先 case_status()；压缩前把 1-6 更新到当前）
1. 目标与用户约束：goal + 用户说过的范围/边界（安全相关约束逐字保留，不要转述）
2. 已确认事实：验证过的结论 + 对应 E-id（未验证的猜测不要写进来）
3. 关键参数：命令 / 偏移 / 哈希 / 工具版本 —— 正文只写 E-id，细节留在 evidence/
4. 已排除的路线：试过且失败的路子（同步进 DEAD_ENDS，写明根因）
5. 当前进展：正在做的这一步、做到哪、下一步的最小动作
6. 待办与阻塞：等材料 / 等外部结果 / 等用户技术选择（写明等什么、由谁给）
- [10:43:31] manual_sheerid-client-bundle → E-001 — sheerid-client-bundle
- [10:43:37] manual_sheerid-rest-probe → E-002 — sheerid-rest-probe
- [10:44:00] FINDING F-001 — SheerID 客户配置把不在白名单的 locale 静默降级为 en-US（?locale=ja-JP 无效） [low/verified] (E-001)
- [10:44:06] FINDING F-002 — 身份级风控在个人信息落库瞬间判定，文档从未被读取即拒单 [medium/verified] (E-001, E-002)
- [11:03:53] manual_doc-forensics-separability → E-003 — doc-forensics-separability
