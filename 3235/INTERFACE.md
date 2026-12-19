# 接口契约 · 房态查询

## GET /api/space/occupancy-map

按楼层返回空间单元/工位当前状态和平面图坐标。

### Query

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| floor | string | 是 | 楼层，如 `3F`；只返回该楼层 |

### Headers

`X-User-Type: employee` 必填；`X-Org-Id`、`X-Site-Id`、`X-User-Id` 在演示中可省略，省略时用演示组织/站点；生产必须由网关注入并校验。

### 200 Response

```json
{
  "floor": "3F",
  "units": [
    {
      "id": "b0000000-0000-4000-8000-000000000001",
      "code": "3F-A01",
      "floor": "3F",
      "kind": "workstation",
      "status": "expiring",
      "x": 12.0,
      "y": 18.0,
      "width": 80.0,
      "height": 60.0,
      "geometry": {"x": 12.0, "y": 18.0, "width": 80.0, "height": 60.0},
      "tenant_short_name": "Acme",
      "lease_end_date": "2026-12-22",
      "reservation_expires_at": null
    }
  ],
  "summary": {
    "total": 1,
    "by_status": {
      "vacant": 0, "reserved": 0, "leased": 0,
      "expiring": 1, "maintenance": 0, "disabled": 0
    }
  },
  "legend": {
    "vacant": "空置", "reserved": "预留", "leased": "已租",
    "expiring": "30天内到期", "maintenance": "维修", "disabled": "停用"
  },
  "generated_at": "2026-12-12T04:00:00+00:00"
}
```

### 字段语义

- `status`：六态之一；优先级 disabled > maintenance > 有效租约（expiring/leased）> reserved > vacant。
- `expiring`：有效租约 end_date 在 [今天, 今天+30 天]；边界含第 30 天。
- `leased`：有效租约超过 30 天。
- `tenant_short_name`：只在 expiring/leased 且租户存在时返回；维修/停用/空置/预留为 null。
- `lease_end_date`：租约结束日（DATE），只在有效租约时返回。
- `reservation_expires_at`：预留过期时间（UTC ISO8601），只在有效 reserved 时返回。
- `x/y/width/height`：来自楼层平面图数据的持久化坐标；`geometry` 与顶层值一致。
- `summary.total` 等于 `units.length`；`by_status` 六个键始终存在，计数之和等于 total。
- `generated_at`：响应生成时间（UTC）。

### 错误

| 状态码 | 场景 |
|---|---|
| 401 | 缺少身份头 |
| 403 | 非 employee（如 member） |
| 400 | 身份/范围头格式非法 |
| 422 | 缺少/非法 floor |

### 约定

- 只读接口，不修改任何数据。
- 查询按 org_id + site_id + floor 限定，不跨组织/站点。
- 排序按 `code` 稳定排序。
- 平面图坐标由甲方数据提供；本接口不推断、不生成坐标。
