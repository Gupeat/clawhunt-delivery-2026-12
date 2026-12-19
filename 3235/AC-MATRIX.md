# AC 矩阵 — 3235

| AC | 原文 | 实现 | 证据 |
|---|---|---|---|
| AC1 | 30 天内到期的工位状态返回 expiring（测试通过） | app/main.py::_effective_status 计算有效租约 end_date；tests/test_occupancy_map.py::test_expiring_workstation_and_floor_plan_coordinates | pytest 用例真实断言 3F-A01.status == "expiring" |
| AC2 | 接口响应包含平面图坐标（测试断言） | app/models.py SpaceUnit.plan_x/plan_y/plan_width/plan_height；app/schemas.py UnitOut.x/y/width/height + geometry；app/main.py 映射 | pytest 遍历所有 units，断言 x/y 为数值且 geometry 与顶层坐标一致 |
| AC3 | 会员身份访问返回 403（测试通过） | app/auth.py::current_principal 对非 employee 抛 403；app/main.py 路由 Depends | pytest test_member_identity_returns_403，断言 403 |

## 隐式验收（原单语义）
| 项 | 实现 | 证据 |
|---|---|---|
| 六种状态 | app/main.py::_effective_status + seed | test_all_six_statuses_and_summary |
| 楼层过滤 | SpaceUnit.floor 查询 | test_floor_filter_returns_only_requested_floor |
| 租户简称只给员工 | auth + response | test_expiring... 断言 leased 单元有短名；member 403 |
| org/site 范围 | principal + where | test_org_scope_is_enforced + test_site_scope_is_enforced |
| 缺身份 | 401 | test_missing_identity_returns_401 |
| 坐标来自楼层图 | 持久化列，不动态生成 | model/README/INTERFACE |
| 未来租约不占用 | _effective_status 检查 start_date <= today；查询同样过滤 | test_future_lease_does_not_occupy_unit |
| 30/31 天边界 | expiring 含第 30 天，+31 为 leased | test_expiring_boundary_is_thirty_days |
| 空楼层 | 200 + units=[] + summary 全 0 | test_empty_floor_returns_empty_list |
| 稳定排序 | 按 code 升序 | test_units_are_code_ordered |
| site 范围 | 非本 site 返回空 | test_site_scope_is_enforced |
| 非法 user id | 400，不 500 | test_invalid_user_id_returns_400 |
| summary 计数 | 六态计数之和等于 total，且计数精确 | test_all_six_statuses_and_summary |
| 维修/停用覆盖租约 | lifecycle 优先，且不返回租户/到期 | test_maintenance_and_disabled_override_lease_and_hide_tenant |
| 软删单元排除 | deleted_at 非空不返回 | test_soft_deleted_unit_is_excluded |
| 过期预留不占用 | expires_at 已过不算 reserved | test_expired_reservation_does_not_mark_reserved |
| geometry 宽高 | geometry.width/height 与顶层一致 | test_expiring_workstation_and_floor_plan_coordinates |


## Rework 验收（2026-12-19，PostgreSQL 16 + Alembic）
| 甲方 rework 要求 | 实现 | 证据 |
|---|---|---|
| 真实 PostgreSQL 16 测试（不用 SQLite） | tests/conftest.py 强制 TEST_DATABASE_URL 为 postgresql+psycopg；session fixture 跑 alembic upgrade head；每测 TRUNCATE + seed_demo | PostgreSQL 16.16 干净库：pytest -q → **15 passed, 1 warning in 1.82s**；日志 TEST-RESULTS.txt |
| 使用 Alembic 迁移管理 schema | alembic.ini、alembic/env.py、alembic/versions/0001_unified_schema.py；迁移创建 tenants/space_units/leases/reservations 及索引/外键 | alembic upgrade head 成功；information_schema.tables 返回 alembic_version、leases、reservations、space_units、tenants |
| 移除应用启动时 create_all | app/main.py 删除 Base.metadata.create_all 和 Base import；app/db.py 仅创建 PostgreSQL 引擎 | 启动/导入不建表；源码运行路径无 create_all |
