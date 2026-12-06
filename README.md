# 图书管理系统（数据库原理及应用课程设计）

基于 **Python Flask + openGauss** 的图书管理系统，实现图书、读者、借阅和统计报表的统一管理。系统后端使用国产数据库 **openGauss 3.0.0**，通过存储过程、触发器和数据库定时任务完成借阅校验、库存联动、逾期更新和操作日志记录。

---

## 1. 项目简介

本项目面向校园图书馆日常管理场景，支持三类用户：

- **超级管理员**：管理全部业务数据；
- **普通管理员**：管理图书、读者和借阅业务；
- **读者**：查询图书、查看本人借阅记录。

核心业务包括：

- 图书信息增删改查、分类筛选、模糊搜索；
- 借书、还书、库存自动扣减与恢复；
- 逾期校验、借阅上限校验、库存校验；
- 借阅记录查询；
- 图书、分类、借阅量、逾期情况统计；
- 数据库定时任务自动更新逾期记录。

---

## 2. 技术栈

| 层次 | 技术 |
|---|---|
| 后端 | Python 3.12、Flask 3 |
| 数据库 | openGauss 3.0.0（WSL2 + Docker） |
| 数据库驱动 | psycopg2 |
| 登录与会话 | Flask-Login |
| 表单安全 | Flask-WTF、CSRF Token |
| 密码存储 | PBKDF2-SHA256 |
| 前端 | Jinja2、HTML、CSS |
| 开发工具 | VS Code / PyCharm、Navicat、gsql |

系统结构：

```text
浏览器
  │
  ▼
Flask 应用（路由、权限、表单校验）
  │  psycopg2 参数化 SQL
  ▼
openGauss（表、约束、索引、存储过程、触发器、定时任务）
```

---

## 3. 功能模块

### 3.1 登录与权限

- 用户登录、退出；
- 读者自助注册（自动创建读者记录和读者账号）；
- 密码 PBKDF2-SHA256 哈希校验，不存明文；
- 未登录访问业务页面自动跳转登录页；
- 超级管理员、普通管理员、读者三种角色；
- 管理员页面使用 `role_required` 装饰器控制访问；
- 所有 POST 表单启用 CSRF Token。

### 3.2 读者管理

- 读者列表；
- 按借书证号、姓名、电话查询；
- 按读者类别筛选；
- 新增读者；
- 编辑读者姓名、性别、电话、院系、类别和状态；
- 删除读者：
  - 有借阅历史时改为“注销”，保留历史；
  - 没有借阅历史时物理删除；
- 显示每位读者当前在借数量。

### 3.3 用户管理

仅超级管理员可用：

- 用户列表；
- 新增登录账号；
- 分配角色；
- 读者角色必须关联一个读者；
- 编辑用户名、角色、关联读者、状态；
- 重置密码（留空则保持原密码）；
- 启用、锁定、禁用账号。

### 3.4 读者个人信息

读者登录后可用：

- 查看本人借书证号、姓名、类别、状态；
- 修改本人联系电话和院系；
- 修改密码时必须验证原密码；
- 新密码至少 6 位，且需要两次确认；
- 密码修改成功后自动退出登录。

### 3.5 图书管理

- 图书列表；
- 按书名、作者、ISBN 模糊查询；
- 按分类筛选；
- 新增图书；
- 编辑图书；
- 删除图书：
  - 有未归还记录时禁止删除；
  - 有历史借阅记录时改为“下架”，保留历史；
  - 没有借阅记录时物理删除；
- 读者只能查看“正常”状态的图书。

### 3.6 借阅管理

- 管理员输入读者借书证号，显示读者信息；
- 显示读者类别、可借上限、当前在借数量、逾期数量；
- 借书前校验：
  - 读者是否存在、状态是否正常；
  - 是否有逾期未还；
  - 是否达到最大借阅数量；
  - 图书是否存在、是否下架、库存是否大于 0；
- 借书成功后自动扣减库存，并生成借阅记录；
- 还书时自动计算逾期天数、更新状态、恢复库存；
- 读者可查看本人全部借阅记录。

### 3.7 统计报表

- 图书种类数；
- 馆藏总册数（可借库存 + 当前在借）；
- 当前在借数量；
- 逾期未还数量；
- 分类图书统计；
- 热门图书排行；
- 读者借阅排行；
- 逾期未还明细；
- 数据库定时任务状态。

### 3.8 数据库编程

- 借书存储过程：`sp_borrow_book`；
- 还书存储过程：`sp_return_book`；
- 逾期更新存储过程：`sp_mark_overdue`；
- 借阅日志触发器：`trg_borrow_log`；
- 定时任务：每天调用 `sp_mark_overdue`，任务号 `1001`。

---

## 4. 项目结构

```text
数据库课设/
├─ app.py                 # Flask 入口，注册蓝图和首页
├─ auth.py                # 登录、退出、用户加载、角色装饰器
├─ books.py               # 图书管理蓝图
├─ borrow.py              # 借阅、归还、我的借阅
├─ readers.py             # 读者管理
├─ users.py               # 用户管理（超级管理员）
├─ profile.py             # 读者个人信息、修改密码
├─ stats.py               # 统计报表
├─ security.py            # 密码哈希
├─ db.py                  # openGauss 连接
├─ extensions.py          # Flask-Login、CSRFProtect
├─ requirements.txt       # Python 依赖
├─ .env                   # 数据库连接配置（不提交）
├─ .env.example           # 配置模板
├─ README.md
├─ templates/
│  ├─ base.html
│  ├─ login.html
│  ├─ register.html
│  ├─ index.html
│  ├─ books/
│  │  ├─ list.html
│  │  └─ form.html
│  ├─ borrow/
│  │  ├─ index.html
│  │  └─ my.html
│  ├─ readers/
│  │  ├─ list.html
│  │  └─ form.html
│  ├─ users/
│  │  ├─ list.html
│  │  └─ form.html
│  ├─ profile/
│  │  └─ index.html
│  └─ stats/
│     └─ index.html
└─ sql/
   ├─ 课设1.sql            # 建表、约束、索引
   ├─ 课设2.sql            # 测试数据
   ├─ 课设3.sql            # 存储过程（openGauss Oracle 风格）
   ├─ 课设4.sql            # 借阅日志触发器
   └─ 课设5.sql            # 定时任务（只执行一次）
```

---

## 5. 数据库设计

### 5.1 数据表

| 表名 | 说明 |
|---|---|
| `sys_role` | 角色表 |
| `reader_type` | 读者类别表 |
| `reader` | 读者表 |
| `category` | 图书分类表 |
| `book` | 图书表 |
| `sys_user` | 登录用户表 |
| `borrow` | 借阅记录表 |
| `operation_log` | 操作日志表 |

主要关系：

```text
sys_role 1 ── N sys_user
reader_type 1 ── N reader
category 1 ── N book
reader 1 ── N borrow N ── 1 book
sys_user 1 ── N operation_log
sys_user N ── 1 reader（读者账号关联读者）
```

### 5.2 约束与索引

- 主键：`reader_id`、`book_id`、`borrow_id`、`user_id` 等；
- 外键：读者类别、图书分类、借阅记录、用户角色等；
- 检查约束：
  - 库存不能小于 0；
  - 价格不能小于 0；
  - 性别只能是男/女；
  - 借阅状态只能是 `未归还`、`已归还`、`逾期`；
  - 应还日期不能早于借书日期；
- 索引：
  - `book(title)`、`book(author)`、`book(category_id)`；
  - `borrow(reader_id)`、`borrow(book_id)`、`borrow(status)`、`borrow(due_date)`；
  - `reader(name)`、`reader(phone)`。

### 5.3 数据库对象

| 对象 | 作用 |
|---|---|
| `sp_borrow_book(reader_id, book_id)` | 校验并办理借书，扣减库存 |
| `sp_return_book(borrow_id)` | 办理还书，计算逾期天数，恢复库存 |
| `sp_mark_overdue()` | 批量更新逾期记录 |
| `trg_borrow_log` | 借阅/归还时写 `operation_log` |
| `pg_job` 任务 1001 | 每天调用 `sp_mark_overdue()` |

> openGauss A 兼容模式下，存储过程使用 Oracle 风格：`AS ... BEGIN ... END; /`，不要使用 `$$ LANGUAGE plpgsql`。

---

## 6. 环境准备

### 6.1 启动 openGauss

在 Ubuntu/WSL2 终端：

```bash
sudo service docker start
docker ps
```

如果容器没有运行：

```bash
docker start opengauss
```

确认端口：

```bash
docker ps
```

应看到：

```text
0.0.0.0:5432->5432/tcp
```

### 6.2 创建数据库

使用 Navicat 连接：

| 配置项 | 值 |
|---|---|
| 类型 | PostgreSQL |
| 主机 | `127.0.0.1` |
| 端口 | `5432` |
| 初始数据库 | `postgres` |
| 用户名 | `gaussdb` |
| 密码 | `OpenGauss@123` |

执行：

```sql
CREATE DATABASE bookdb;
```

---

## 7. 初始化数据库

在 `bookdb` 中按顺序执行：

```text
课设1.sql  → 建表、约束、索引
课设2.sql  → 插入测试数据
课设3.sql  → 创建存储过程
课设4.sql  → 创建触发器
课设5.sql  → 创建定时任务（只执行一次）
```

注意：

- `课设1.sql` 会先 `DROP TABLE`，**会清空现有数据**；
- `课设2.sql` 会先删除旧数据再插入，**会重置测试数据**；
- `课设3.sql`、`课设4.sql` 可以重复执行；
- `课设5.sql` 的 job_id 是 `1001`，**已经创建过就不要重复执行**；
- `课设3.sql` 使用 Oracle 风格过程体，执行时建议整段运行，不要只运行单行。

如果使用 `gsql`：

```bash
docker cp /mnt/d/数据库课设/sql/课设3.sql opengauss:/tmp/课设3.sql
docker exec -it opengauss bash
su - omm
gsql -d bookdb -f /tmp/课设3.sql
```

触发器同理：

```bash
gsql -d bookdb -f /tmp/课设4.sql
```

---

## 8. 启动 Flask

在 Windows PowerShell：

```powershell
cd D:\数据库课设
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

如果 PowerShell 禁止执行脚本：

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

不激活虚拟环境也可以：

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

浏览器访问：

```text
http://127.0.0.1:5000
```

健康检查：

```text
http://127.0.0.1:5000/health
```

正常返回：

```json
{"status": "ok", "database": "bookdb"}
```

---

## 9. 配置说明

`.env` 示例：

```ini
DB_HOST=127.0.0.1
DB_PORT=5432
DB_NAME=bookdb
DB_USER=gaussdb
DB_PASSWORD=OpenGauss@123
SECRET_KEY=换成一串随机字符
```

生成随机 `SECRET_KEY`：

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

如果 Windows 连接 WSL 的 `127.0.0.1:5432` 失败，可在 Ubuntu 执行：

```bash
hostname -I
```

把 `.env` 中的 `DB_HOST` 改成 WSL 的 IP，例如：

```ini
DB_HOST=172.24.123.45
```

修改后重启 Flask。

---

## 10. 测试账号

| 用户名 | 密码 | 角色 |
|---|---|---|
| `admin` | `admin123` | 超级管理员 |
| `librarian` | `lib123` | 普通管理员 |
| `reader1` | `reader123` | 读者（关联 R2024001） |

测试读者：

| 借书证号 | 姓名 | 说明 |
|---|---|---|
| `R2024001` | 张三 | 有逾期记录，借书会被拦截 |
| `R2024002` | 李四 | 正常读者 |
| `R2024003` | 王五 | 有未归还记录，可测试还书 |
| `R2024004` | 赵六 | 正常读者 |
| `R2024005` | 孙七 | 可测试正常借书 |
| `R2024006` | 周八 | 正常读者 |

---

## 11. 页面路由

| 路由 | 说明 | 权限 |
|---|---|---|
| `/login` | 登录 | 公开 |
| `/register` | 读者注册 | 公开 |
| `/logout` | 退出 | 登录用户 |
| `/` | 首页统计卡片 | 登录用户 |
| `/books/` | 图书列表与搜索 | 登录用户 |
| `/books/add` | 新增图书 | 管理员 |
| `/books/<book_id>/edit` | 编辑图书 | 管理员 |
| `/books/<book_id>/delete` | 删除/下架图书 | 管理员 |
| `/readers/` | 读者管理 | 管理员 |
| `/readers/add` | 新增读者 | 管理员 |
| `/readers/<reader_id>/edit` | 编辑读者 | 管理员 |
| `/readers/<reader_id>/delete` | 删除/注销读者 | 管理员 |
| `/users/` | 用户管理 | 超级管理员 |
| `/users/add` | 新增用户 | 超级管理员 |
| `/users/<user_id>/edit` | 编辑用户 | 超级管理员 |
| `/profile/` | 个人信息 | 读者 |
| `/profile/password` | 修改密码 | 读者 |
| `/borrow/` | 借阅管理 | 管理员 |
| `/borrow/my` | 我的借阅 | 读者 |
| `/stats/` | 统计报表 + 定时任务 | 管理员 |
| `/health` | 健康检查 | 公开 |

---

## 12. 常见问题

### 12.1 `Connection refused`（127.0.0.1:5432）

openGauss 容器没启动：

```bash
wsl
sudo service docker start
docker start opengauss
docker ps
```

Windows 测试端口：

```powershell
Test-NetConnection 127.0.0.1 -Port 5432
```

### 12.2 `CSRF token is missing`

页面是加 CSRF 之前打开的，或 Flask 没重启。  
按 `Ctrl+F5` 强制刷新；仍然报错就重启 Flask：

```powershell
.\.venv\Scripts\python.exe app.py
```

### 12.3 `subprogram body is not ended correctly`

说明使用了 PostgreSQL 风格的 `$$ LANGUAGE plpgsql` 创建存储过程。  
openGauss A 兼容模式请使用 `课设3.sql` 的 Oracle 风格写法。

### 12.4 定时任务看不到

定时任务是数据库后台任务，不在首页。  
登录管理员后进入“统计报表”，页面底部有“定时任务”表格；也可以查：

```sql
SELECT job_id, dbname, job_status, next_run_date, interval
FROM pg_job
WHERE job_id = 1001;
```

### 12.5 密码登录失败

确认 `sys_user.password_hash` 是脚本中的 PBKDF2 哈希，并且 `.env` 连接的是 `bookdb`。  
测试账号密码区分大小写。

---

## 13. 安全说明

- 密码使用 PBKDF2-SHA256 哈希存储；
- 数据库访问全部使用参数化 SQL；
- 业务页面登录后才能访问；
- 管理员页面按角色校验；
- 所有 POST 表单启用 CSRF Token；
- 借书、还书通过存储过程在数据库层校验，避免应用层绕过；
- `.env` 不提交到版本库。

---

## 14. 已知简化

- 连续登录失败锁定为可选功能，暂未实现；
- 罚款、预约、续借等功能未实现；
- 统计报表以表格为主，未接入图表库。

课程设计任务允许结合自身技术基础适当取舍，以上功能可在后续扩展。

---

## 15. 后续可扩展

- 用户管理、读者管理页面；
- 读者自助修改资料和密码；
- 连续登录失败 5 次锁定 30 分钟；
- 罚款计算与缴纳；
- 图书预约、续借；
- Chart.js 图表统计；
- 导出 Excel/PDF；
- 操作日志查询页面。

---

## 16. 说明

本项目为《数据库原理及应用》课程设计作品，数据库选用国产数据库 **openGauss**，重点体现：

- 关系模型与完整性约束；
- 多表连接、聚合、子查询；
- 存储过程与异常处理；
- 触发器与日志；
- 数据库定时任务；
- 事务与库存联动；
- Flask 分层开发与权限控制。
