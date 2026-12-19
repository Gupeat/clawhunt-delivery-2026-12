# AC-MATRIX · 项目 3280 验收对照

> 验收原文（problem-v1.json `acceptance_criteria`）：
> 1. 权限矩阵覆盖全部 5 个权限点
> 2. 每个角色 × 关键接口组合都有测试且全部通过
> 3. 无 taxonomy.write 权限的角色调用写接口返回 403

## AC1 · 权限矩阵覆盖全部 5 个权限点

| 项 | 内容 |
|---|---|
| 实现位置 | `taxonomy-rbac/app/security.py:30-49`：`Permission` 枚举 5 个值 + `ROLE_PERMISSIONS` 7 角色授权表 |
| 文档位置 | `PERMISSION-MATRIX.md` §1 权限点定义（5 行）、§2 矩阵 A（7×5）、§3 矩阵 B（7×8） |
| 证据 1 | `taxonomy-rbac/tests/test_permission_matrix.py:72` `test_permission_catalog_covers_all_five_points`：断言权限点集合恰为 5 个字符串，且 5 个点都至少被一个角色持有 |
| 证据 2 | `TEST-RESULTS.txt` 中该用例 `PASSED`；矩阵 A 每列至少一个 ✓ |
| 结论 | ✅ 有证据 |

## AC2 · 每个角色 × 关键接口组合都有测试且全部通过

| 项 | 内容 |
|---|---|
| 覆盖口径 | 7 角色 × 8 关键接口 = 56 个组合（口径声明见 `UNDERSTANDING.md` 理解卡 8） |
| 实现位置 | 8 个接口：`app/routes.py:66`(E1)、:87(E2)、:97(E3)、:115(E4)、:160(E5)、:174(E6)、:189(E7)、:201(E8) |
| 测试位置 | `taxonomy-rbac/tests/test_permission_matrix.py:34` 定义 CASES、:58 参数化执行；预期值独立于实现硬编码（防「用实现证明实现」） |
| 证据 | `TEST-RESULTS.txt` 中 `test_role_endpoint_matrix[<role>-<endpoint>]` 共 56 条，全部 PASSED；总计 81 passed、exit code 0 |
| 补充证据 | `test_role_grants_match_ticket`（:84）把票据原文的 7 角色授权逐条与代码比对，防止矩阵文档与代码漂移 |
| 结论 | ✅ 有证据 |

## AC3 · 无 taxonomy.write 权限的角色调用写接口返回 403

| 项 | 内容 |
|---|---|
| 实现位置 | `app/routes.py:160/174/189` 三个写接口均声明 `Depends(require(Permission.WRITE))`；403 由 `app/security.py:94-116` 在路由执行前抛出 |
| 无 write 的角色（5） | employee、operations、member_manager、opportunity_manager、system_admin |
| 写接口（3） | POST `/api/v1/taxonomies`、PATCH `/api/v1/taxonomies/{id}`、DELETE `/api/v1/taxonomies/{id}` |
| 证据 1 | `tests/test_permission_matrix.py:111` `test_ac3_role_without_write_permission_gets_403`：5×3=15 条，覆盖每个无 write 角色 × 每个写接口 |
| 证据 2 | 同一用例断言 403 响应 `detail.missing_permissions == ["taxonomy.write"]`，且**请求前后数据库行数不变**（403 无副作用） |
| 证据 3 | 矩阵测试 56 条中，5 个角色 × E5/E6/E7 的 15 个格子同样断言 403，形成双重覆盖 |
| 证据 4 | `TEST-RESULTS.txt` 中 15 条 `test_ac3...` 与 56 条矩阵用例全部 PASSED |
| 结论 | ✅ 有证据 |

## 交付物对照

| 票据要求 | 交付 | 状态 |
|---|---|---|
| 可运行最小 FastAPI 权限模块 repo（pyproject/requirements、app、tests、README） | `taxonomy-rbac/`（pyproject.toml、requirements.txt、app/、tests/、README.md） | ✅ |
| 5 个权限点 + ≥5 个关键接口，mock IAM，PostgreSQL 16 + Alembic 测试 | 5 个权限点、8 个接口；`app/security.py` mock；alembic 0001_unified_schema；PG16 干净库 86 passed | ✅ |
| 每个角色 × 关键接口测试、403 断言 | 56 + 15 条用例，全部通过 | ✅ |
| PERMISSION-MATRIX.md 角色×权限点×接口 | `PERMISSION-MATRIX.md`（矩阵 A + 矩阵 B） | ✅ |
| README.md 运行/测试/环境变量/接口/对接点 | `README.md` | ✅ |
| TEST-RESULTS.txt 真实 pytest 输出 | `TEST-RESULTS.txt`（真实终端输出 + 命令 + exit code） | ✅ |
| SUMMARY.md 清单/角色设计/AC/风险 | `SUMMARY.md` | ✅ |
| 理解卡 / 设计说明（lead 追加） | `UNDERSTANDING.md`、`DESIGN.md`、本文件 | ✅ |

## 未覆盖项（不影响本单 AC，已登记）

1. **site 级数据范围过滤**：`site_id` 列已存在但未参与查询；依赖 S2-IAM 的数据范围能力（理解卡 6 / DESIGN 风险 1）。
2. **审计日志**：未实现 `audit_event`；DESIGN 风险 3 已给升级路径。
3. **真实 IAM 联调**：本单明确允许 mock，未做真实 token 校验（也不能做：禁止用 token/调平台）。
4. **行级权限**：同组织内 write 角色可改全部条目（DESIGN 风险 2）。
