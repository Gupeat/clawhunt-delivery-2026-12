# UNDERSTANDING.md · 项目 3280 理解卡

> 依据：`clawhunt/projects/3280/artifacts/problem-v1.json` 的 `problem` 字段与 `acceptance_criteria`。
> 原则：先理解后实现；每条注明原文依据，并写出「甲方没明说、但验收会看」的部分。

## 理解卡 1 · 交付物是「权限配置 + 矩阵 + 测试」，不是完整字典产品
- 原文：「为字典与标签中心配置权限点……编写权限矩阵并为每个角色 × 关键接口组合写一条权限测试」「交付物：权限点配置、权限矩阵、权限测试」。
- 因此本单不实现字典排序、标签合并、批量打标等业务功能；接口只做到「能承载 5 个权限点」的最小闭环。
- 甲方没明说但会看的：权限点必须是**代码里的唯一事实源**（枚举/常量），矩阵文档从它派生而不是另手写一套；文档与代码不一致即视为未完成。

## 理解卡 2 · 7 个角色按原文逐字授权，不做隐式继承
- 原文：taxonomy.read（所有员工）、taxonomy.propose（运营、会员经理、商机经理）、taxonomy.review（知识管理员）、taxonomy.write（知识管理员、运营主管）、taxonomy.import_init（系统管理员）。
- 严格读法：**system_admin 只有 read + import_init，没有 write/review/propose**；knowledge_admin 也没有 propose。这正是 AC3 的天然反例，也是最容易「想当然」加权限的地方。
- 甲方没明说但会看的：没有「超管自动全权」这种常见假设；角色表必须是扁平的枚举集合，不是层级树。

## 理解卡 3 · 「所有员工」= 7 个角色全覆盖，而不是匿名可读
- 原文：taxonomy.read（所有员工）。
- 因此 7 个角色都授 read；未携带凭据 / 凭据无效返回 401，不是 403，也不是公开读。
- 甲方没明说但会看的：401 与 403 语义分开——没登录 ≠ 权限不足。

## 理解卡 4 · 「关键接口」未给数量，按「5 个权限点各至少 1 个接口」取最小集合
- 原文：5 个权限点各一行；交付要求实现至少 5 个关键接口（lead 转述的任务范围）。
- 本单取 8 个接口：列表/详情（read×2）、提交提案（propose）、审批提案（review）、新建/更新/软删（write×3）、初始化导入（import_init）。8 个接口覆盖 5 个权限点，且每个权限点都有可测的接口入口。
- 甲方没明说但会看的：接口要真的落库（不是只返回 200），否则「权限测试」测的是空气。

## 理解卡 5 · 403 必须发生在副作用之前，并指名缺失权限
- AC3 原文：「无 taxonomy.write 权限的角色调用写接口返回 403」。
- 实现上 403 由 FastAPI 依赖 `require(...)` 在 endpoint 执行前抛出；响应 detail 带 `required_permissions` / `missing_permissions` / `roles`，排障时能直接看到缺哪个点。
- 甲方没明说但会看的：被拒绝的写请求**不能留下数据**（403 后行数不变），以及三个写接口（POST/PATCH/DELETE）都要测，不能只测 POST。

## 理解卡 6 · S2-IAM 未就绪，必须 mock 且收敛到单点替换
- 原文：「依赖 S2-IAM（身份、角色与数据范围）（可先用接口桩或 mock）」「README 写明对接点」。
- mock 只做一件事：Bearer token → Principal(user_id, org_id, roles)。真实 IAM 替换点就是 `app/security.py::get_principal`，其余代码只依赖 Principal 形状。
- 甲方没明说但会看的：mock 不能散落在路由里（否则接真 IAM 要改 N 处）；org_id 从身份来、不从请求体来，避免越权写别的组织。

## 理解卡 7 · 统一技术约定是硬约束，最小 repo 也要逐条体现
- 原文：「Python 3.11+ / FastAPI / SQLAlchemy 2」「业务表统一含 id(UUID)、org_id、site_id、created_at、created_by、updated_at、deleted_at（软删除）」「金额一律以分」「配置与密钥只从环境变量读取」「不得引入向境外发送数据的第三方 SDK」「只用虚构测试数据」「交付物中不出现客户名称」。
- 本单无金额字段，其余逐条落地：Python 3.11+ 语法、SQLAlchemy 2 Declarative、业务表统一列、软删除、`TAXONOMY_DATABASE_URL` 从环境变量读取、无第三方 SDK、测试数据全虚构、交付物不含客户名称。
- 甲方没明说但会看的：rework 已明确要求真实 PostgreSQL 16 测试 + Alembic 迁移并移除启动 create_all——测试与运行时都必须走 PostgreSQL 16，README 给出连接串与迁移命令。

## 理解卡 8 · 验收会真的跑 pytest，证据要能复现且能看出 7×8 覆盖
- 原文：「测试必须用 pytest 可跑」「每个角色 × 关键接口组合都有测试且全部通过」。
- 覆盖口径（本文档定义，后续文档一致引用）：7 角色 × 8 接口 = **56 条参数化用例**；另加 AC3 专项 5 个无 write 角色 × 3 个写接口 = **15 条**；再加配置一致性、401、副作用、软删等行为用例。
- 甲方没明说但会看的：TEST-RESULTS.txt 是终端真实输出（含命令与退出码），用例 id 能直接读出「角色-接口」，而不是「3 个冒烟用例全绿」。

## 范围外 / 明确不做
- 不调平台 API、不用任何 token、不提交、不发消息；不实现 SSO、组织树、数据范围（site 级）过滤（S2-IAM 依赖，README/SUMMARY 标为对接点与风险）；不实现审批通知、审计日志（未在 AC 中）。
