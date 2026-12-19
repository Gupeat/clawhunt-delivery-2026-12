# taxonomy-rbac

字典与标签中心权限模块的最小实现（项目 3280）。5 个权限点、7 个角色、8 个关键接口，mock IAM，pytest 86 条用例。

```bash
pip install -r requirements.txt
export TAXONOMY_DATABASE_URL="postgresql+psycopg://postgres@127.0.0.1:5432/taxonomy"
export TEST_DATABASE_URL="postgresql+psycopg://postgres@127.0.0.1:5432/taxonomy_test"
python -m alembic upgrade head      # 建表；应用启动不再 create_all
python -m pytest -q                 # 86 passed（真实 PostgreSQL 16）
uvicorn app.main:app --port 8000    # 需要带 Bearer tok-<role>
```

- 矩阵与角色设计：`../PERMISSION-MATRIX.md`
- 运行/测试/环境变量/接口/S2-IAM 对接点：`../README.md`
- 设计取舍与风险：`../DESIGN.md`
- 测试证据：`TEST-RESULTS.txt`

环境变量：`TAXONOMY_DATABASE_URL`（PostgreSQL 16 运行时连接串）、`TAXONOMY_TEST_DATABASE_URL` 或 `TEST_DATABASE_URL`（测试必填，必须为 PostgreSQL）。已移除 `TAXONOMY_AUTO_CREATE` 与 SQLite 支持。

结构：`app/security.py` 是全部授权逻辑与 IAM 替换点；`app/routes.py` 是 8 个接口；`tests/` 是 7×8 矩阵 + AC3 专项；`alembic/` 是迁移。
