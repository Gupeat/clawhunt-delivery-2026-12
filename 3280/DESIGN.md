# DESIGN · 项目 3280 权限模块

## 关键选择（3 个）

### 选择 1 · 权限点用 `Enum` + 单一 `ROLE_PERMISSIONS` 表，路由用 `require()` 依赖工厂执行
- 做法：5 个权限点是 `Permission(str, Enum)`；7 个角色的授权只有一张 dict（`app/security.py:39`）；每个路由声明 `Depends(require(Permission.X))`，依赖在**路由函数执行前**判定并抛 403。
- 为什么：AC1/AC2 的对象就是「矩阵」本身，矩阵必须是可导入、可断言的代码而不是第二份文档；依赖方式让 403 天然发生在落库之前（AC3 隐含要求），且 403 detail 能带缺失权限点名，排障成本低。
- 放弃的方案：装饰器/中间件 ACL——需要额外解析路径→权限的映射表，等于把矩阵写两遍，且中间件里抛 403 时请求已进入路由栈，容易留下副作用。

### 选择 2 · 把 S2-IAM 收敛为唯一替换点 `get_principal`，身份信息只从 token 来、不从请求体来
- 做法：`app/security.py:81` 的 `get_principal` 做 Bearer token → `Principal(user_id, org_id, roles)`；所有路由只依赖这个形状；`org_id` 来自身份，请求体里没有 org/site 字段。
- 为什么：票据明说 S2-IAM 可先用接口桩/mock，且 README 要写对接点。单点替换 = 接真 IAM 只改一个函数；`org_id` 不落请求体 = 从设计上消除「改 body 越权写别的组织」这一类漏洞。
- 放弃的方案：本地签发/校验 JWT——需要密钥管理，超出本单范围，还会违反「配置/密钥只从环境变量读取」的最小实现边界；OAuth2PasswordBearer 同理（它只解决取 token，不解决角色来源）。

### 选择 3 · 业务表用 mixin 统一 7 个约定列，运行时/测试统一 PostgreSQL 16 + Alembic
- 做法：`ConventionMixin`（id Uuid / org_id / site_id / created_at / created_by / updated_at / deleted_at）在 `app/models.py`；软删除用 `deleted_at IS NULL` 过滤；运行时与测试都走 `postgresql+psycopg://`，测试库由 `TAXONOMY_TEST_DATABASE_URL` / `TEST_DATABASE_URL` 指定，conftest 自动执行 `alembic upgrade head`。
- 为什么：rework 甲方明确要求真实 PostgreSQL 16 测试 + Alembic 迁移并移除启动 create_all；统一 PG 让测试与生产 schema 路径一致，避免 SQLite 掩盖 FK/类型/部分唯一索引差异。
- 放弃的方案：保留 SQLite 测试回退或启动 `create_all`——与甲方 rework 要求冲突，已删除；部分唯一索引用 PG 的 `postgresql_where` 表达。

## 风险（3 个）

### 风险 1 · S2-IAM 真实 claim 与 mock 假设不一致（高）
- 现状：mock 是 token→单角色，org_id 固定；真实 IAM 可能返回多角色、角色命名不同、或带站点级数据范围（site scope）。
- 影响：若角色名不一致，联调时会「全 403」（方向安全但不可用）；若返回 site 范围，当前只按 org_id 过滤，会看到同组织其他站点的字典项。
- 缓解：替换点唯一（`get_principal`）；`Principal` 已按真实 IAM 三要素设计；`site_id` 列已预留，加过滤是一行 `where`。**未在本单实现 site 过滤，已登记为缺口。**

### 风险 2 · 授权只到接口级，未到数据级（中）
- 现状：同组织内任何持有 `taxonomy.write` 的角色可改全部字典项/标签；未做「谁创建的只能改自己的」这类字段级规则。
- 影响：若客户把字典中心当作多团队共享空间，运营主管可覆盖知识管理员维护的条目；审计上无法区分责任。
- 缓解：票据只要求权限点矩阵，未要求行级规则；建议二期补 `reviewed_by/updated_by` 审计字段与按 kind 的写权限细分。

### 风险 3 · 无审计日志，403/写入不可追溯（中）
- 现状：只有 created_by/updated_at，没有「谁在何时被拒绝、谁审批了哪个提案」的独立日志。
- 影响：安全事件复盘只能靠应用日志；审批链（propose→review）的合规证据不足。
- 缓解：403 detail 已结构化，接入统一日志即可采集；建议下期加 `audit_event` 表（actor、permission、resource、result、request_id）。
