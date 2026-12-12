# PERMISSION-MATRIX · 字典与标签中心（项目 3280）

> 角色：7 个 · 权限点：5 个 · 关键接口：8 个
> 代码唯一事实源：`taxonomy-rbac/app/security.py:30-49`（`Permission` + `ROLE_PERMISSIONS`）
> 测试对照：`taxonomy-rbac/tests/test_permission_matrix.py:84` 用票据原文硬编码的同一张表做双向校验。

## 1. 权限点定义（5/5）

| # | 权限点 | 含义 | 授权角色（按票据原文逐字） | 代码位置 |
|---|--------|------|---------------------------|----------|
| P1 | `taxonomy.read` | 查看字典项、标签、提案列表与详情 | 所有员工（7 个角色全覆盖） | app/security.py:31 |
| P2 | `taxonomy.propose` | 提交新增/调整提案，进入待审队列 | operations、member_manager、opportunity_manager | app/security.py:32 |
| P3 | `taxonomy.review` | 审批/驳回待审提案 | knowledge_admin | app/security.py:33 |
| P4 | `taxonomy.write` | 直接新建、修改、软删字典项与标签 | knowledge_admin、operations_supervisor | app/security.py:34 |
| P5 | `taxonomy.import_init` | 初始化批量导入（引导期一次性入口） | system_admin | app/security.py:35 |

**授权原则**：默认拒绝（deny-by-default）；无角色继承/超管全权；一个请求命中多个角色时取并集；未认证（无 Bearer / token 无效）返回 **401**，已认证但缺权限返回 **403**。

## 2. 矩阵 A · 角色 × 权限点

| 角色 \ 权限点 | taxonomy.read | taxonomy.propose | taxonomy.review | taxonomy.write | taxonomy.import_init |
|---|---|---|---|---|---|
| employee（所有员工） | ✓ | — | — | — | — |
| operations（运营） | ✓ | ✓ | — | — | — |
| member_manager（会员经理） | ✓ | ✓ | — | — | — |
| opportunity_manager（商机经理） | ✓ | ✓ | — | — | — |
| knowledge_admin（知识管理员） | ✓ | — | ✓ | ✓ | — |
| operations_supervisor（运营主管） | ✓ | — | — | ✓ | — |
| system_admin（系统管理员） | ✓ | — | — | — | ✓ |

说明（易错点，均按票据原文执行）：
- **system_admin 没有 taxonomy.write / review / propose**，因此它调用写接口必须 403（AC3 的天然反例）。
- **knowledge_admin 没有 taxonomy.propose**：知识管理员走 review/write，提案入口留给运营侧。
- **taxonomy.write 仅 knowledge_admin + operations_supervisor** 两个角色持有。

## 3. 矩阵 B · 角色 × 关键接口（8 个接口，含预期状态码）

| 角色 \ 接口 | E1 GET /taxonomies | E2 GET /taxonomies/{id} | E3 POST /proposals | E4 POST /proposals/{id}/review | E5 POST /taxonomies | E6 PATCH /taxonomies/{id} | E7 DELETE /taxonomies/{id} | E8 POST /import-init |
|---|---|---|---|---|---|---|---|---|
| employee | 200 | 200 | 403 | 403 | 403 | 403 | 403 | 403 |
| operations | 200 | 200 | 201 | 403 | 403 | 403 | 403 | 403 |
| member_manager | 200 | 200 | 201 | 403 | 403 | 403 | 403 | 403 |
| opportunity_manager | 200 | 200 | 201 | 403 | 403 | 403 | 403 | 403 |
| knowledge_admin | 200 | 200 | 403 | 200 | 201 | 200 | 204 | 403 |
| operations_supervisor | 200 | 200 | 403 | 403 | 201 | 200 | 204 | 403 |
| system_admin | 200 | 200 | 403 | 403 | 403 | 403 | 403 | 200 |

- 每个接口至少落地一个权限点：E1/E2→P1，E3→P2，E4→P3，E5/E6/E7→P4，E8→P5。
- 403 单元格全部落在「该角色不持有该接口所需权限点」：覆盖 E3 4 个角色、E4 6 个角色、E5/E6/E7 各 5 个角色、E8 6 个角色。
- 接口实现位置：E1 `app/routes.py:66`、E2 :87、E3 :97、E4 :115、E5 :160、E6 :174、E7 :189、E8 :201。
- 逐格断言：`taxonomy-rbac/tests/test_permission_matrix.py:58`（56 条）；AC3 专项：同文件 :111（15 条，含「403 后数据库行数不变」）。

## 4. 拒绝语义与响应契约

```json
HTTP/1.1 403 Forbidden
{
  "detail": {
    "error": "forbidden",
    "required_permissions": ["taxonomy.write"],
    "missing_permissions": ["taxonomy.write"],
    "roles": ["employee"]
  }
}
```

- 401：`{"detail": {"error": "unauthenticated"}}` + `WWW-Authenticate: Bearer`。
- 403 由 `require()` 依赖在路由函数执行前抛出（`app/security.py:94`），因此不会产生任何写副作用。

## 5. 与测试的对应关系

| 覆盖项 | 用例 | 数量 |
|---|---|---|
| 7 角色 × 8 接口 | `test_role_endpoint_matrix[<role>-<endpoint>]` | 56 |
| 无 write 角色 × 3 写接口（AC3） | `test_ac3_role_without_write_permission_gets_403[...]` | 15 |
| 5 个权限点齐全 | `test_permission_catalog_covers_all_five_points` | 1 |
| 角色授权与票据逐条一致 | `test_role_grants_match_ticket` | 1 |
| 未认证 401 | `test_unauthenticated_read_is_401[...]` | 2 |
| 行为正确性（审批/软删/409/导入） | `tests/test_api.py` | 6 |

真实运行结果见 `TEST-RESULTS.txt`：**81 passed，exit code 0**。
