# 设计 — 3235

## 关键选择
1. **状态是派生值，不落库。** 单元只存生命周期（active/maintenance/disabled），租约与预留独立存表，请求时按优先级推导六态。理由：同一单元换租/续租时不必回写冗余状态，避免状态与租约日期打架。
2. **坐标持久化到空间单元。** plan_x/plan_y/plan_width/plan_height 是楼层平面图数据的一部分，接口原样返回顶层字段 + geometry 对象。理由：AC2 要求可断言坐标；生成坐标会随布局漂移，无法用于渲染。
3. **mock IAM 用可信头，鉴权先于查库。** X-User-Type=employee 才放行，member 直接 403；org/site 从 principal 注入查询。理由：S2-IAM 未交付，但权限语义现在就要可测；生产替换为签名 token 校验，不改路由。

## 风险
1. **多份有效租约/多条预留**：当前取 end_date 最晚的租约、expires_at 最晚的预留；真实数据应加唯一约束/业务校验。已在代码中做确定性选择，未做 DB 唯一约束。
2. **日期时区**：租约按 date 比较，预留按 UTC datetime；SQLite 会丢 tzinfo，已在 _as_utc 归一化；PostgreSQL 部署需保持 UTC 写入。
3. **IAM 仍是 mock**：X-User-Type 头可被伪造，生产必须由网关校验并剥离外部同名头；本单交付明确标注对接点，不声称已完成真实鉴权。

## 不做
- 不做平面图前端、不做 IAM 本体、不做 Alembic 迁移（本单为独立接口；README 写明生产用 Alembic 建表）。
- 不落真实客户/企业数据。
