# taxonomy-rbac

字典与标签中心权限模块的最小实现（项目 3280）。5 个权限点、7 个角色、8 个关键接口，mock IAM，pytest 86 条用例。

```bash
pip install -r requirements.txt
python -m pytest -v                 # 86 passed
uvicorn app.main:app --port 8000    # 需要带 Bearer tok-<role>
```

- 矩阵与角色设计：`../PERMISSION-MATRIX.md`
- 运行/测试/环境变量/接口/S2-IAM 对接点：`../README.md`
- 设计取舍与风险：`../DESIGN.md`

环境变量：`TAXONOMY_DATABASE_URL`（默认 SQLite；生产 PostgreSQL）、`TAXONOMY_AUTO_CREATE`（默认 1，生产设 0）。

结构：`app/security.py` 是全部授权逻辑与 IAM 替换点；`app/routes.py` 是 8 个接口；`tests/` 是 7×8 矩阵 + AC3 专项。
