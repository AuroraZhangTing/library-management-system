-- ============================================================
-- 图书管理系统 02_data.sql
-- 数据库：openGauss / bookdb
-- 说明：插入角色、读者类别、读者、分类、图书、用户和借阅测试数据
-- 测试账号：
--   admin     / admin123     超级管理员
--   librarian / lib123       普通管理员
--   reader1   / reader123    读者（关联 R2024001）
-- 密码均为 PBKDF2-SHA256 哈希，不存明文
-- ============================================================

SET search_path TO public;

-- openGauss 的 PGXC 模式暂不支持 TRUNCATE ... RESTART IDENTITY，
-- 这里用 DELETE 按外键依赖顺序清空；首次执行时表本来就是空的。
DELETE FROM operation_log;
DELETE FROM borrow;
DELETE FROM sys_user;
DELETE FROM book;
DELETE FROM category;
DELETE FROM reader;
DELETE FROM reader_type;
DELETE FROM sys_role;

-- 1. 角色
INSERT INTO sys_role (role_id, role_code, role_name, remark) VALUES
(1, 'super_admin', '超级管理员', '用户、角色、权限及全部业务数据'),
(2, 'admin',       '普通管理员', '图书、读者、借阅业务，无权限分配'),
(3, 'reader',      '读者',       '查询图书、本人借阅记录');

-- 2. 读者类别
INSERT INTO reader_type (type_id, type_name, max_borrow, max_days) VALUES
(1, '教师',   8, 60),
(2, '本科生', 5, 30),
(3, '研究生', 8, 60);

-- 3. 读者
INSERT INTO reader (reader_id, type_id, name, gender, phone, dept, status) VALUES
('R2024001', 1, '张三', '男', '13800000001', '计科学院', '正常'),
('R2024002', 2, '李四', '女', '13800000002', '计科学院', '正常'),
('R2024003', 3, '王五', '男', '13800000003', '数学学院', '正常'),
('R2024004', 2, '赵六', '女', '13800000004', '物理学院', '正常'),
('R2024005', 1, '孙七', '男', '13800000005', '文学院',   '正常'),
('R2024006', 2, '周八', '女', '13800000006', '历史学院', '正常');

-- 4. 图书分类
INSERT INTO category (category_id, category_name, remark) VALUES
(1, '计算机', '计算机与信息技术'),
(2, '数学',   '数学基础课'),
(3, '文学',   '中外文学作品'),
(4, '历史',   '历史类图书'),
(5, '物理',   '物理与科普');

-- 5. 图书（stock 为当前可借库存）
INSERT INTO book
  (book_id, isbn, title, author, publisher, publish_date, category_id, price, stock, status)
VALUES
('B0001', '9787111111111', '数据库系统概论', '王珊',         '高等教育出版社', '2023-01-01', 1, 59.80, 5, '正常'),
('B0002', '9787111111112', '算法导论',       '科尔曼',       '机械工业出版社', '2022-05-01', 1, 128.00, 3, '正常'),
('B0003', '9787111111113', '高等数学',       '同济大学数学系', '高等教育出版社', '2021-06-01', 2, 45.00, 6, '正常'),
('B0004', '9787111111114', '线性代数',       '同济大学数学系', '高等教育出版社', '2020-08-01', 2, 35.00, 4, '正常'),
('B0005', '9787111111115', '红楼梦',         '曹雪芹',       '人民文学出版社', '2019-01-01', 3, 59.70, 2, '正常'),
('B0006', '9787111111116', '活着',           '余华',         '作家出版社',     '2018-05-01', 3, 39.50, 3, '正常'),
('B0007', '9787111111117', '中国通史',       '吕思勉',       '中华书局',       '2017-03-01', 4, 88.00, 1, '正常'),
('B0008', '9787111111118', '时间简史',       '霍金',         '湖南科学技术出版社', '2016-10-01', 5, 45.00, 2, '正常'),
('B0009', '9787111111119', '操作系统',       '刘杰',         '北京大学出版社', '2022-09-01', 1, 45.80, 4, '正常'),
('B0010', '9787111111120', '人工智能',       '唐宇迪',       '北京大学出版社', '2023-02-01', 1, 59.50, 3, '正常');

-- 6. 系统用户
-- 密码哈希由 PBKDF2-SHA256 生成：admin123 / lib123 / reader123
INSERT INTO sys_user
  (username, password_hash, role_id, reader_id, status)
VALUES
('admin',
 'pbkdf2:sha256:600000$89ddcb41701c360b$3392a39d00e90c2e307f29c5657b0f448d6f1c00c4a08852fd8099168fa6f715',
 1, NULL, '正常'),
('librarian',
 'pbkdf2:sha256:600000$3ab4451d02ff6484$5f518a4dfa624b4f788474222d48a78e7b63277cef275655256cc9a726e52eb3',
 2, NULL, '正常'),
('reader1',
 'pbkdf2:sha256:600000$37e444315cf40222$e449716e0c0911a04fbc116ee15911905bd3af838be0b9921034f7dd7485d929',
 3, 'R2024001', '正常');

-- 让 SERIAL 序列跟上手工指定的编号
SELECT setval('sys_role_role_id_seq', (SELECT MAX(role_id) FROM sys_role));
SELECT setval('reader_type_type_id_seq', (SELECT MAX(type_id) FROM reader_type));
SELECT setval('category_category_id_seq', (SELECT MAX(category_id) FROM category));
SELECT setval('sys_user_user_id_seq', (SELECT MAX(user_id) FROM sys_user));
SELECT setval('borrow_borrow_id_seq', (SELECT COALESCE(MAX(borrow_id), 1) FROM borrow));


-- 7. 借阅记录（使用相对日期，保证打开系统时能看到逾期和未还状态）
INSERT INTO borrow
  (reader_id, book_id, borrow_date, due_date, return_date, status, overdue_days)
VALUES
('R2024001', 'B0001', CURRENT_DATE - 66, CURRENT_DATE - 6,  NULL,              '逾期',   6),
('R2024002', 'B0002', CURRENT_DATE - 35, CURRENT_DATE - 5,  CURRENT_DATE - 16, '已归还',   0),
('R2024003', 'B0003', CURRENT_DATE - 20, CURRENT_DATE + 40, NULL,              '未归还', 0),
('R2024004', 'B0005', CURRENT_DATE - 50, CURRENT_DATE - 20, CURRENT_DATE - 25, '已归还',   0);

-- 两本未还图书扣减库存
UPDATE book SET stock = stock - 1 WHERE book_id IN ('B0001', 'B0003');

-- 8. 检查数据
SELECT 'sys_role' AS 表名, COUNT(*) AS 行数 FROM sys_role
UNION ALL SELECT 'reader_type', COUNT(*) FROM reader_type
UNION ALL SELECT 'reader', COUNT(*) FROM reader
UNION ALL SELECT 'category', COUNT(*) FROM category
UNION ALL SELECT 'book', COUNT(*) FROM book
UNION ALL SELECT 'sys_user', COUNT(*) FROM sys_user
UNION ALL SELECT 'borrow', COUNT(*) FROM borrow;
