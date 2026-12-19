# 3235 门禁报告

- 任务：【S2-SPACE-010】房态查询接口
- 日期：2026-12-12
- 结论：G1/G2/G3 通过，G4 独立复核 PASS（0 Blocker / 0 Major / 4 Minor，终审）；未提交平台。

## G1 理解与遮盖
- UNDERSTANDING.md 有 8 条理解卡，每条引用原单/AC 依据。
- 未使用真实客户数据；种子为虚构 Acme/Beta/Gamma；未出现真实企业名。
- 未包含密钥、token、webhook secret。
- 结论：PASS。

## G2 AC 全覆盖
- AC1/AC2/AC3 在 AC-MATRIX.md 有实现位置和真实测试证据。
- 测试命令：export PYTHONPATH=".deps;." && python -m pytest -q（本机解释器路径已脱敏，断言与结果未改）
- 结果：15 passed, 1 warning in 0.77s（warning 为 Starlette/httpx 测试客户端弃用提示，不影响接口）。
- 隐式验收另有六态、楼层过滤、401/403、org/site 范围、未来租约、30/31 天边界、空楼层、排序、summary 计数、geometry 宽高、非法 user id 400；本轮补维修/停用覆盖租约、软删单元排除、过期预留不占用 3 个用例（M-03）。
- 结论：PASS。

## G3 一致性
- README/INTERFACE 的响应字段与 app/schemas.py、app/main.py 基本一致；已知 Minor：顶层 site_id 未在文档枚举、legend 空格、样例 id 为占位符（见 REVIEW-FINAL M-02）。
- 状态优先级与 _effective_status 一致。
- 测试种子与文档示例一致。
- 结论：PASS。

## G4 独立复核
- 由独立 reviewer 子 agent 执行，写手未自审。
- 首轮复核：PASS，0 Blocker / 0 Major / 9 Minor；已修复 8 个 Minor，保留 1 个 backlog。
- 终审：review-3235b 与写手及上一轮复核分离，PASS，0 Blocker / 0 Major / 4 Minor；独立复跑 12 passed, 1 warning in 0.71s（addendum 复核后 15 passed），另在交付物外跑 57 条黑盒断言全过；AC1/AC2/AC3 全部核验。
- 终审 4 Minor：M-01 Alembic/统一列（backlog）；M-02 文档漂移（backlog）；M-03 隐式行为测试覆盖缺口（本轮已补 3 个测试）；M-04 模块导入 create_all 生成空 occupancy.db（backlog）。
- Addendum：review-delta 与写手/原复核分离，PASS，0 Blocker / 0 Major / 3 Minor；实测 15 passed, 1 warning in 0.72–0.79s；M-03 关闭。M-delta-1 API 字段级断言已补（维修/停用覆盖租约后 tenant_short_name/lease_end_date 为空）；M-delta-2 本包已补 GATE-REPORT.md；M-delta-3 提交元数据 SHA 已更新。
- 结论：PASS；Minor 不阻塞，测试与断言未改动。

## 提交
- 未提交平台；等待用户当轮批准。
- 交付形式：代码目录 + README/INTERFACE/测试 + 平台 solution_text；PR 链接如需 GitHub 发布，另行确认。


## Rework 验证（2026-12-19）
- 甲方仅要求：真实 PostgreSQL 16 测试 + Alembic 迁移、移除启动时 create_all。
- app/db.py 删除 SQLite 分支与 StaticPool，默认 DATABASE_URL=postgresql+psycopg://postgres@127.0.0.1:5432/occupancy；app/main.py 删除 Base.metadata.create_all；app/models.py 补齐 Tenant.site_id/created_by/deleted_at、Lease/Reservation.created_by/deleted_at；app/seed.py 在 tenants、space_units 后显式 flush 以满足 PG 外键。
- 新增 alembic.ini、alembic/env.py、alembic/versions/0001_unified_schema.py；tests/conftest.py 强制 PostgreSQL TEST_DATABASE_URL，自动 alembic upgrade head 并 TRUNCATE 后 seed。
- 环境：PostgreSQL 16.16（本地临时端口 55432）、Python 3.12.14、SQLAlchemy 2.1.10、alembic 1.20.1、psycopg 3.3.10、pytest 9.2.0。
- 干净库复验：DROP SCHEMA public CASCADE; CREATE SCHEMA public; → alembic upgrade head → pytest -q = **15 passed, 1 warning in 1.82s**（exit 0）；表：alembic_version、leases、reservations、space_units、tenants。
- 说明：此前 2026-12-12 的 SQLite 测试记录（0.77s/0.72–0.79s）为 rework 前历史，不再作为本轮验收依据。
