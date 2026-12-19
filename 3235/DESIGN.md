# 设计 — 3235

## 关键选择
1. **状态是派生值，不落库。** 单元只存生命周期（active/maintenance/disabled），租约与预留独立存表，请求时按优先级推导六态。理由：同一单元换租/续租时不必回写冗余状态，避免状态与租约日期打架。
2. **坐标持久化到空间单元。** plan_x/plan_y/plan_width/plan_height 是楼层平面图数据的一部分，接口原样返回顶层字段 + geometry 对象。理由：AC2 要求可断言坐标；生成坐标会随布局漂移，无法用于渲染。
3. **mock IAM 用可信头，鉴权先于查库。** X-User-Type=employee 才放行，member 直接 403；org/site 从 principal 注入查询。理由：S2-IAM 未交付，但权限语义现在就要可测；生产替换为签名 token 校验，不改路由。

## 风险
1. **多份有效租约/多条预留**：当前取 end_date 最晚的租约、expires_at 最晚的预留；真实数据应加唯一约束/业务校验。已在代码中做确定性选择，未做 DB 唯一约束。
2. **日期时区**：租约按 date 比较，预留按 UTC datetime；PostgreSQL TIMESTAMPTZ 存入 UTC，_as_utc 统一把读取值归一化为 UTC。
3. **IAM 仍是 mock**：X-User-Type 头可被伪造，生产必须由网关校验并剥离外部同名头；本单交付明确标注对接点，不声称已完成真实鉴权。

## 不做
- 不做平面图前端、不做 IAM 本体、不做多数据库兼容（明确只支持 PostgreSQL 16）。
- 不落真实客户/企业数据。


## Rework（2026-12-19，PostgreSQL 16 + Alembic）
- 甲方 rework 要求两项：真实 PostgreSQL 16 测试 + Alembic 迁移，以及移除启动时 create_all。
- 现状：app/db.py 仅创建 PostgreSQL 引擎（psycopg3）；app/main.py 已删除 create_all 与 Base import；schema 唯一来源为 alembic/versions/0001_unified_schema.py（tenants/space_units/leases/reservations + 统一列/索引/FK）。
- app/seed.py 在 tenants 与 space_units 后显式 session.flush()，满足 PostgreSQL 外键约束；tests/conftest.py 要求 TEST_DATABASE_URL 必须为 PostgreSQL，自动执行 alembic upgrade head 并逐测清理后重建种子。
- 验证：PostgreSQL 16.16 干净库 alembic upgrade head → pytest -q = 15 passed；不再有任何 SQLite 测试路径。
