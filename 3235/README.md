# 3235 · 房态查询接口

会员空间平台 S2-SPACE-010：按楼层返回空间单元/工位的当前占用状态，响应可直接驱动平面图渲染。

## 快速开始

```bash
cd clawhunt/projects/3235/deliverables
python -m venv .venv
.venv/Scripts/pip install -r requirements-dev.txt
# 演示数据默认不灌；本地演示时设置 DEMO_SEED=1
DEMO_SEED=1 .venv/Scripts/uvicorn app.main:app --reload
```

打开 http://127.0.0.1:8000/docs 查看 OpenAPI。

## 认证（本单为 mock）

请求头：

| Header | 必填 | 示例 | 说明 |
|---|---|---|---|
| X-User-Type | 是 | employee | 只有 employee 可访问；member 返回 403 |
| X-Org-Id | 否 | UUID | 当前组织；缺省用演示组织（生产必须由网关注入） |
| X-Site-Id | 否 | UUID | 当前站点；缺省用演示站点（生产必须由网关注入） |
| X-User-Id | 否 | UUID | 当前员工；缺省不绑定，供演示/测试 |

生产环境必须由网关注入并校验这些身份，剥掉客户端自带的同名头；本单不实现 S2-IAM 本体。

## 接口

```bash
curl -H "X-User-Type: employee" \
  -H "X-Org-Id: 11111111-1111-4111-8111-111111111111" \
  -H "X-Site-Id: 22222222-2222-4222-8222-222222222222" \
  -H "X-User-Id: 33333333-3333-4333-8333-333333333333" \
  "http://127.0.0.1:8000/api/space/occupancy-map?floor=3F"
```

响应顶层含 `floor`、`units`、`summary`、`legend`、`generated_at`；每个 unit 同时给顶层坐标和 `geometry` 对象，便于前端直接渲染。详见 INTERFACE.md。

## 状态规则

优先级：`disabled` > `maintenance` > 有效租约（`expiring`/`leased`）> `reserved` > `vacant`。

- `expiring`：有效租约的 end_date 在 [今天, 今天+30 天]；
- `leased`：有效租约超过 30 天；
- 已过期租约不占用单元；
- 维修/停用不返回租户信息。

## 测试

```bash
cd clawhunt/projects/3235/deliverables
PYTHONPATH=".deps;." python -m pytest -q
```

最近一次：15 passed, 1 warning in 0.77s。

## 目录

- `app/`：FastAPI 应用（config/db/models/schemas/auth/seed/main）
- `tests/`：pytest + TestClient
- `UNDERSTANDING.md`、`AC-MATRIX.md`、`DESIGN.md`：理解卡、验收矩阵、设计
- `INTERFACE.md`：接口契约
- `TEST-RESULTS.txt`：真实测试输出
- `GATE-REPORT.md`：G1–G4 门禁记录

## 边界

- SQLite 用于本地演示/测试；生产用 PostgreSQL，并用 Alembic 管理迁移（本单未附迁移脚本）。
- 演示种子只使用虚构企业简称（Acme/Beta/Gamma），不接真实客户库。
- 不实现 IAM、登录页、平面图前端；不包含真实企业/个人信息。
