# SUMMARY · 项目 3280 字典与标签中心权限

## 1. 交付清单

| # | 交付物 | 路径 | 说明 |
|---|---|---|---|
| 1 | 可运行 repo | `taxonomy-rbac/` | pyproject.toml、requirements.txt、app/（6 模块）、tests/、README.md |
| 2 | 权限矩阵 | `PERMISSION-MATRIX.md` | 矩阵 A（7×5 权限点）+ 矩阵 B（7×8 接口）+ 403 响应契约 |
| 3 | 运行文档 | `README.md` | 运行、测试、环境变量、8 接口表、S2-IAM 对接点、PostgreSQL |
| 4 | 测试结果 | `TEST-RESULTS.txt` | 真实终端输出：`python -m pytest -v` → 86 passed，exit 0 |
| 5 | 摘要 | `SUMMARY.md`（本文件） | 清单、角色设计、AC、缺口 |
| 6 | 理解卡（lead 追加） | `UNDERSTANDING.md` | 8 条理解卡，逐条引用票据原文 |
| 7 | AC 对照（lead 追加） | `AC-MATRIX.md` | AC → 实现/文档位置 → 证据 |
| 8 | 设计说明（lead 追加） | `DESIGN.md` | 3 个关键选择 + 3 个风险 |

代码仓库内容：`app/security.py`（权限目录 + mock IAM + `require`）、`app/routes.py`（8 接口）、`app/models.py`（2 张业务表 + 统一列 mixin）、`app/schemas.py`、`app/db.py`、`app/main.py`、`tests/`（conftest、矩阵测试、行为测试）。

## 2. 角色设计

角色严格来自票据，未新增、未合并、无继承：

| 角色 | 定位 | 权限 | 设计理由 |
|---|---|---|---|
| employee | 所有员工 | read | 票据「taxonomy.read（所有员工）」；只读，是权限基线 |
| operations | 运营 | read + propose | 一线运营最了解业务术语，提提案但不直接改库 |
| member_manager | 会员经理 | read + propose | 会员分层/权益标签的提案方 |
| opportunity_manager | 商机经理 | read + propose | 商机/行业标签的提案方 |
| knowledge_admin | 知识管理员 | read + review + write | 字典治理责任角色：审批提案并直接维护词条 |
| operations_supervisor | 运营主管 | read + write | 运营侧管理者，直接维护但不审批（票据只给 write） |
| system_admin | 系统管理员 | read + import_init | 只负责引导期批量导入；**按票据原文没有 write/review/propose** |

设计刻意不做的：不给 system_admin「超管全权」，不给 knowledge_admin「propose」，不给任何角色隐式继承——票据是按权限点逐字列角色的，多给一个就是与验收依据冲突。

## 3. AC 满足情况（证据索引，详见 AC-MATRIX.md）

| AC | 状态 | 关键证据 |
|---|---|---|
| AC1 权限矩阵覆盖全部 5 个权限点 | ✅ 有证据 | `app/security.py:30-49` 5 个枚举值；`PERMISSION-MATRIX.md` §1/§2/§3；`test_permission_catalog_covers_all_five_points` PASSED |
| AC2 每个角色 × 关键接口都有测试且全部通过 | ✅ 有证据 | 7×8=56 条 `test_role_endpoint_matrix[...]`，`TEST-RESULTS.txt` 中逐条 PASSED；总计 86 passed |
| AC3 无 taxonomy.write 调写接口返回 403 | ✅ 有证据 | 5 个无 write 角色 × 3 写接口 = 15 条 `test_ac3_...` PASSED，且断言 403 前后行数不变 |

自查（对应任务要求的三项）：
1. 5 个权限点全在矩阵中 —— 矩阵 A 的 5 列齐全，枚举集合断言为 5 个字符串。
2. 每个角色 × 关键接口都有测试 —— 56 条用例 id 形如 `employee-read-list` … `system_admin-import-init`，无遗漏。
3. 403 用例真实存在 —— `tests/test_permission_matrix.py:111`，覆盖 POST/PATCH/DELETE 三个写接口。

## 4. 未覆盖项 / 风险（不影响本单 AC）

1. **site 级数据范围**：`site_id` 列已建但未用于过滤，依赖 S2-IAM 的数据范围 claim；接真 IAM 时需在查询加一行 `where`。
2. **审计日志**：未实现；403 与审批结论目前只能从应用日志获取。建议下期加 `audit_event`。
3. **行级/字段级权限**：同组织内 write 角色可改全部词条，未做「只能改自己创建」的规则。
4. **真实 IAM 联调**：本单明确允许 mock；真实 token 校验、角色编码映射需在 S2-IAM 就绪后完成（替换点 `app/security.py:81`）。
5. **Alembic 迁移**：已作为唯一 schema 入口落地（`alembic/versions/0001_unified_schema.py`）；应用不再启动时 `create_all`，测试也通过 Alembic 建表。

## 5. 待确认问题

- **system_admin 是否应有 write**：本交付按票据原文只给 `import_init`（+read）。若客户实际期望「系统管理员可全权维护」，只需在 `ROLE_PERMISSIONS` 中给该角色加 `Permission.WRITE` 并同步矩阵与测试预期——但这会改变 AC3 的用例集合，需甲方确认后执行。
- 审批通过后的词条状态：当前无 draft/active 状态机（创建即生效），票据未要求；若需要先审后发，需加状态字段与状态流转测试。

## 6. 流程说明

- 未提交平台、未调用平台 API、未使用任何 token、未发消息。
- 未自审；按 lead 要求等待独立复核。
