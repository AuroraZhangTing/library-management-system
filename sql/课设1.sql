-- ============================================================
-- 图书管理系统 01_schema.sql
-- 数据库：openGauss / bookdb
-- 说明：创建 8 张核心表、约束和高频查询索引
-- ============================================================

SET search_path TO public;

DROP TABLE IF EXISTS operation_log CASCADE;
DROP TABLE IF EXISTS borrow CASCADE;
DROP TABLE IF EXISTS sys_user CASCADE;
DROP TABLE IF EXISTS book CASCADE;
DROP TABLE IF EXISTS category CASCADE;
DROP TABLE IF EXISTS reader CASCADE;
DROP TABLE IF EXISTS reader_type CASCADE;
DROP TABLE IF EXISTS sys_role CASCADE;

-- ------------------------------------------------------------
-- 1. 角色表
-- ------------------------------------------------------------
CREATE TABLE sys_role (
  role_id    SERIAL       PRIMARY KEY,
  role_code  VARCHAR(20)  NOT NULL UNIQUE,
  role_name  VARCHAR(50)  NOT NULL,
  remark     VARCHAR(200)
);

-- ------------------------------------------------------------
-- 2. 读者类别表
-- ------------------------------------------------------------
CREATE TABLE reader_type (
  type_id     SERIAL       PRIMARY KEY,
  type_name   VARCHAR(30)  NOT NULL UNIQUE,
  max_borrow  INT          NOT NULL DEFAULT 8,
  max_days    INT          NOT NULL DEFAULT 60,
  CONSTRAINT chk_reader_type_borrow CHECK (max_borrow > 0),
  CONSTRAINT chk_reader_type_days   CHECK (max_days > 0)
);

-- ------------------------------------------------------------
-- 3. 读者表
-- ------------------------------------------------------------
CREATE TABLE reader (
  reader_id   VARCHAR(20)  PRIMARY KEY,
  type_id     INT          NOT NULL,
  name        VARCHAR(50)  NOT NULL,
  gender      VARCHAR(2),
  phone       VARCHAR(20),
  dept        VARCHAR(50),
  status      VARCHAR(10)  NOT NULL DEFAULT '正常',
  created_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_reader_type FOREIGN KEY (type_id)
    REFERENCES reader_type(type_id) ON DELETE RESTRICT,
  CONSTRAINT chk_reader_gender CHECK (gender IN ('男', '女')),
  CONSTRAINT chk_reader_status CHECK (status IN ('正常', '挂失', '注销'))
);

-- ------------------------------------------------------------
-- 4. 图书分类表
-- ------------------------------------------------------------
CREATE TABLE category (
  category_id    SERIAL       PRIMARY KEY,
  category_name  VARCHAR(50)  NOT NULL UNIQUE,
  remark         VARCHAR(200)
);

-- ------------------------------------------------------------
-- 5. 图书表
-- ------------------------------------------------------------
CREATE TABLE book (
  book_id       VARCHAR(20)   PRIMARY KEY,
  isbn          VARCHAR(20)   NOT NULL UNIQUE,
  title         VARCHAR(100)  NOT NULL,
  author        VARCHAR(50),
  publisher     VARCHAR(100),
  publish_date  DATE,
  category_id   INT           NOT NULL,
  price         NUMERIC(10,2) NOT NULL DEFAULT 0,
  stock         INT           NOT NULL DEFAULT 0,
  status        VARCHAR(10)   NOT NULL DEFAULT '正常',
  created_at    TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_book_category FOREIGN KEY (category_id)
    REFERENCES category(category_id) ON DELETE RESTRICT,
  CONSTRAINT chk_book_price CHECK (price >= 0),
  CONSTRAINT chk_book_stock CHECK (stock >= 0),
  CONSTRAINT chk_book_status CHECK (status IN ('正常', '下架'))
);

-- ------------------------------------------------------------
-- 6. 系统用户表
-- ------------------------------------------------------------
CREATE TABLE sys_user (
  user_id         SERIAL       PRIMARY KEY,
  username        VARCHAR(50)  NOT NULL UNIQUE,
  password_hash   VARCHAR(200) NOT NULL,
  role_id         INT          NOT NULL,
  reader_id       VARCHAR(20),
  status          VARCHAR(10)  NOT NULL DEFAULT '正常',
  failed_attempts INT          NOT NULL DEFAULT 0,
  lock_until      TIMESTAMP,
  created_at      TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_user_role FOREIGN KEY (role_id)
    REFERENCES sys_role(role_id) ON DELETE RESTRICT,
  CONSTRAINT fk_user_reader FOREIGN KEY (reader_id)
    REFERENCES reader(reader_id) ON DELETE SET NULL,
  CONSTRAINT chk_user_status CHECK (status IN ('正常', '锁定', '禁用')),
  CONSTRAINT chk_user_failed CHECK (failed_attempts >= 0)
);

-- ------------------------------------------------------------
-- 7. 借阅记录表
-- ------------------------------------------------------------
CREATE TABLE borrow (
  borrow_id     SERIAL       PRIMARY KEY,
  reader_id     VARCHAR(20)  NOT NULL,
  book_id       VARCHAR(20)  NOT NULL,
  borrow_date   DATE         NOT NULL DEFAULT CURRENT_DATE,
  due_date      DATE         NOT NULL,
  return_date   DATE,
  status        VARCHAR(10)  NOT NULL DEFAULT '未归还',
  overdue_days  INT          NOT NULL DEFAULT 0,
  CONSTRAINT fk_borrow_reader FOREIGN KEY (reader_id)
    REFERENCES reader(reader_id) ON DELETE RESTRICT,
  CONSTRAINT fk_borrow_book FOREIGN KEY (book_id)
    REFERENCES book(book_id) ON DELETE RESTRICT,
  CONSTRAINT chk_borrow_due CHECK (due_date >= borrow_date),
  CONSTRAINT chk_borrow_return CHECK (return_date IS NULL OR return_date >= borrow_date),
  CONSTRAINT chk_borrow_status CHECK (status IN ('未归还', '已归还', '逾期')),
  CONSTRAINT chk_borrow_overdue CHECK (overdue_days >= 0)
);

-- ------------------------------------------------------------
-- 8. 操作日志表
-- ------------------------------------------------------------
CREATE TABLE operation_log (
  log_id       SERIAL        PRIMARY KEY,
  user_id      INT,
  action       VARCHAR(50)   NOT NULL,
  target_type  VARCHAR(30),
  target_id    VARCHAR(50),
  detail       VARCHAR(500),
  created_at   TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_log_user FOREIGN KEY (user_id)
    REFERENCES sys_user(user_id) ON DELETE SET NULL
);

-- ------------------------------------------------------------
-- 高频查询索引
-- ------------------------------------------------------------
CREATE INDEX idx_reader_name       ON reader(name);
CREATE INDEX idx_reader_phone      ON reader(phone);
CREATE INDEX idx_book_title        ON book(title);
CREATE INDEX idx_book_author       ON book(author);
CREATE INDEX idx_book_category     ON book(category_id);
CREATE INDEX idx_borrow_reader     ON borrow(reader_id);
CREATE INDEX idx_borrow_book       ON borrow(book_id);
CREATE INDEX idx_borrow_status     ON borrow(status);
CREATE INDEX idx_borrow_due_date   ON borrow(due_date);
CREATE INDEX idx_log_created_at    ON operation_log(created_at);

-- ------------------------------------------------------------
-- 检查表是否创建成功
-- ------------------------------------------------------------
SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'public'
ORDER BY table_name;
