# 字典与标签中心 · 权限模块（项目 3280）

最小可运行的 FastAPI 权限模块：实现 `taxonomy.read / propose / review / write / import_init` 5 个权限点与 7 个角色的授权矩阵，附带 8 个关键接口、86 条 pytest 用例和完整矩阵文档。身份层用本地 mock（S2-IAM 未就绪），替换点只有一处。

## 目录

```
deliverables/
├── README.md               # 本文件：运行 / 测试 / 环境变量 / 接口 / IAM 对接
├── PERMISSION-MATRIX.md    # 角色 × 权限点 × 接口 矩阵
├── TEST-RESULTS.txt        # 真实 pytest 输出（86 passed, exit 0）
├── SUMMARY.md              # 交付清单、角色设计、AC、风险
├── UNDERSTANDING.md        # 理解卡（先理解后实现）
├── AC-MATRIX.md            # 逐条 AC → 实现位置 → 证据
├── DESIGN.md               # 3 个关键选择 + 3 个风险
└── taxonomy-rbac/          # 代码仓库
    ├── pyproject.toml
    ├── requirements.txt
    ├── README.md
    ├── app/                # db / models / security / schemas / routes / main
    └── tests/              # conftest + 权限矩阵 + 行为测试
```

## 运行

```bash
cd taxonomy-rbac
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt                     # 或 pip install -e ".[dev]"
export TAXONOMY_DATABASE_URL="postgresql+psycopg://postgres@127.0.0.1:5432/taxonomy"
python -m alembic upgrade head                      # 唯一建表方式：Alembic 迁移
uvicorn app.main:app --reload --port 8000
# 健康检查：GET http://127.0.0.1:8000/healthz
# OpenAPI：http://127.0.0.1:8000/docs
```

运行时要求 PostgreSQL 16 + psycopg3；必须先用 Alembic（`python -m alembic upgrade head`）建表，应用启动不再调用 `create_all`。业务接口需要 `Authorization: Bearer <token>`；公开端点只有 `GET /healthz`、`/docs`、`/openapi.json`。

## 测试

```bash
cd taxonomy-rbac
export TAXONOMY_DATABASE_URL="postgresql+psycopg://postgres@127.0.0.1:5432/taxonomy"
export TEST_DATABASE_URL="postgresql+psycopg://postgres@127.0.0.1:5432/taxonomy_test"
python -m alembic upgrade head
python -m pytest -q
```

真实结果见 `TEST-RESULTS.txt`：**86 passed, 1 warning in 8.25s，exit code 0**（56 条角色×接口矩阵 + 15 条 AC3 专项 + 10 条配置/401/行为用例 + 5 条加固用例）。测试要求真实 PostgreSQL 16，conftest 自动执行 Alembic 迁移并逐测清理重建，不再有 SQLite 回退。

## 环境变量（配置与密钥只从环境变量读取）

| 变量 | 默认值 | 说明 |
|---|---|---|
| `TAXONOMY_DATABASE_URL` | `postgresql+psycopg://postgres@127.0.0.1:5432/taxonomy` | 运行时 PostgreSQL 16 连接串（psycopg3） |
| `TAXONOMY_TEST_DATABASE_URL` / `TEST_DATABASE_URL` | 无（测试必填） | 测试用 PostgreSQL 16 连接串；未设为 postgresql 时测试直接报错 |

本模块不读取任何密钥；真实 IAM 的 client secret 由 S2-IAM 侧管理，不在本仓库出现。

## 权限点与角色（摘要）

| 权限点 | 授权角色 |
|---|---|
| `taxonomy.read` | 全部 7 个角色（所有员工） |
| `taxonomy.propose` | operations、member_manager、opportunity_manager |
| `taxonomy.review` | knowledge_admin |
| `taxonomy.write` | knowledge_admin、operations_supervisor |
| `taxonomy.import_init` | system_admin |

角色：employee、operations、member_manager、opportunity_manager、knowledge_admin、operations_supervisor、system_admin。无角色继承，默认拒绝。逐格结果见 `PERMISSION-MATRIX.md`。

## 关键接口（8 个）

| # | 方法 | 路径 | 权限点 | 成功状态 |
|---|---|---|---|---|
| E1 | GET | `/api/v1/taxonomies` | `taxonomy.read` | 200 |
| E2 | GET | `/api/v1/taxonomies/{term_id}` | `taxonomy.read` | 200 |
| E3 | POST | `/api/v1/taxonomies/proposals` | `taxonomy.propose` | 201 |
| E4 | POST | `/api/v1/taxonomies/proposals/{proposal_id}/review` | `taxonomy.review` | 200 |
| E5 | POST | `/api/v1/taxonomies` | `taxonomy.write` | 201 |
| E6 | PATCH | `/api/v1/taxonomies/{term_id}` | `taxonomy.write` | 200 |
| E7 | DELETE | `/api/v1/taxonomies/{term_id}` | `taxonomy.write` | 204（软删除） |
| E8 | POST | `/api/v1/taxonomies/import-init` | `taxonomy.import_init` | 200 |

补充接口：`GET /healthz`（无需认证，运维探活）。

请求/响应示例（employee 读列表）：

```bash
curl -H "Authorization: Bearer tok-employee" http://127.0.0.1:8000/api/v1/taxonomies
# 200 [{"id":"...","org_id":"...","code":"member-tier","name":"会员等级","kind":"dict",...}]
```

被拒绝时返回 403，且 detail 指名缺失权限：

```json
{"detail": {"error": "forbidden", "required_permissions": ["taxonomy.write"], "missing_permissions": ["taxonomy.write"], "roles": ["employee"]}}
```

## 本地 mock IAM（开发用）

| Token | 角色 | 说明 |
|---|---|---|
| `tok-employee` | employee | 所有员工的基线角色 |
| `tok-operations` | operations | 可读、可提提案 |
| `tok-member_manager` | member_manager | 可读、可提提案 |
| `tok-opportunity_manager` | opportunity_manager | 可读、可提提案 |
| `tok-knowledge_admin` | knowledge_admin | 可审、可写 |
| `tok-operations_supervisor` | operations_supervisor | 可写 |
| `tok-system_admin` | system_admin | 初始化导入 + 只读（无 write） |

Token 是**假值**，不是密钥；mock 只在开发/测试使用。

## 与 S2-IAM 对接点

唯一替换点：`taxonomy-rbac/app/security.py:81` 的 `get_principal()`。

- 输入：请求头 `Authorization: Bearer <access_token>`。
- 输出（本模块只依赖这个形状，`app/security.py:51`）：

  ```python
  Principal(
      user_id: str,              # IAM subject（JWT sub / 用户 id）
      org_id: uuid.UUID,         # 租户/组织 id，来自 token claim，绝不从请求体取
      roles: frozenset[Role],    # IAM 角色 claim 映射到本模块 7 个 Role
  )
  ```

- 对接步骤：
  1. 用 S2-IAM 的 token introspection（或本地校验其公钥 JWT）替换 `get_principal` 函数体；
  2. 把 IAM 的角色编码映射到 `Role` 枚举（映射层建议放 IAM 侧或给本模块加映射表，**不要**改 `ROLE_PERMISSIONS`）；
  3. 若 IAM 提供站点级数据范围，先给 `Principal` 增加 `site_ids: frozenset[uuid.UUID]`，再在 `app/routes.py` 的查询里加 `TaxonomyTerm.site_id.in_(principal.site_ids)`（`site_id` 列已存在，当前未启用）；
  4. 401 语义保持：无 token / token 无效 → 401；有身份但缺权限 → 403 由 `require()` 统一抛出。
- 本模块**不**实现登录、SSO、用户/角色管理、数据范围计算——这些属于 S2-IAM。

## 数据与技术约定

- Python 3.11+、FastAPI、SQLAlchemy 2；业务表统一含 `id(UUID), org_id, site_id, created_at, created_by, updated_at, deleted_at`（软删除）。
- 测试数据全部虚构（如「会员等级」「行业新标签」），不含任何真实客户/个人信息；交付物中不出现客户名称。
- 无第三方数据 SDK，无外呼网络请求。
- 运行时/测试统一要求 PostgreSQL 16 + psycopg3；schema 只由 Alembic 管理（alembic upgrade head），应用启动不调用 create_all，已移除 TAXONOMY_AUTO_CREATE。

## 已知边界（生产上线前必读）

本单按任务书交付的是权限模型与接口，以下能力明确不在本单范围，不应当作已实现：

- 审计日志：当前没有 audit_event 表，写操作只落业务表；若客户要求追责/合规审计，生产上线前必须补“谁在何时改了哪条 term”的追加写日志（建议独立表，不对业务表做 UPDATE）。
- 真实 IAM 联调：当前 get_principal() 只认开发用 mock token；生产必须替换为 S2-IAM token introspection 或签名 JWT 校验，否则客户端可伪造角色。
- site 级数据范围：Principal 目前只有 org_id，没有 site_ids；任务单未要求站点级隔离，若客户要求，需先扩展 Principal 再在查询加 site 过滤。
- 行级权限：当前只做接口级 RBAC，不做“同角色只能看自己创建的数据”。

上述缺口不影响本单 5 权限点 × 7 角色 × 8 接口的 AC1–AC3 验收，但会影响生产安全与审计。详见 DESIGN.md 风险与 SUMMARY.md 未覆盖项。
