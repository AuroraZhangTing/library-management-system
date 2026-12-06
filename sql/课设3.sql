-- ============================================================
-- 图书管理系统 03_program_og.sql
-- 适用：openGauss A 兼容模式
-- 说明：openGauss 的过程体使用 Oracle 风格，以单独一行 / 结束。
-- 执行方式：不要用 Navicat 查询窗口逐段执行，使用 gsql -f 整个文件执行。
-- ============================================================

SET search_path TO public;

-- ------------------------------------------------------------
-- 1. 借书存储过程
-- ------------------------------------------------------------
CREATE OR REPLACE PROCEDURE sp_borrow_book(
  p_reader_id IN VARCHAR2,
  p_book_id   IN VARCHAR2
)
AS
  v_reader_cnt    INT;
  v_reader_status VARCHAR2(10);
  v_max_borrow    INT;
  v_max_days      INT;
  v_unreturned    INT;
  v_overdue       INT;
  v_book_cnt      INT;
  v_book_status   VARCHAR2(10);
  v_stock         INT;
BEGIN
  SELECT COUNT(*) INTO v_reader_cnt
  FROM reader
  WHERE reader_id = p_reader_id;

  IF v_reader_cnt = 0 THEN
    RAISE EXCEPTION '借书失败：读者不存在';
  END IF;

  SELECT r.status, rt.max_borrow, rt.max_days
    INTO v_reader_status, v_max_borrow, v_max_days
  FROM reader r
  JOIN reader_type rt ON r.type_id = rt.type_id
  WHERE r.reader_id = p_reader_id;

  IF v_reader_status <> '正常' THEN
    RAISE EXCEPTION '借书失败：读者状态不正常';
  END IF;

  SELECT COUNT(*) INTO v_overdue
  FROM borrow
  WHERE reader_id = p_reader_id
    AND return_date IS NULL
    AND due_date < CURRENT_DATE;

  IF v_overdue > 0 THEN
    RAISE EXCEPTION '借书失败：存在逾期未还图书';
  END IF;

  SELECT COUNT(*) INTO v_unreturned
  FROM borrow
  WHERE reader_id = p_reader_id
    AND return_date IS NULL;

  IF v_unreturned >= v_max_borrow THEN
    RAISE EXCEPTION '借书失败：已达到最大借阅数量';
  END IF;

  SELECT COUNT(*) INTO v_book_cnt
  FROM book
  WHERE book_id = p_book_id;

  IF v_book_cnt = 0 THEN
    RAISE EXCEPTION '借书失败：图书不存在';
  END IF;

  SELECT status, stock
    INTO v_book_status, v_stock
  FROM book
  WHERE book_id = p_book_id;

  IF v_book_status <> '正常' THEN
    RAISE EXCEPTION '借书失败：图书已下架';
  END IF;

  IF v_stock <= 0 THEN
    RAISE EXCEPTION '借书失败：库存不足';
  END IF;

  INSERT INTO borrow
    (reader_id, book_id, borrow_date, due_date, return_date, status, overdue_days)
  VALUES
    (p_reader_id, p_book_id, CURRENT_DATE, CURRENT_DATE + v_max_days, NULL, '未归还', 0);

  UPDATE book
  SET stock = stock - 1
  WHERE book_id = p_book_id;

  NULL;
END;
/

-- ------------------------------------------------------------
-- 2. 还书存储过程
-- ------------------------------------------------------------
CREATE OR REPLACE PROCEDURE sp_return_book(
  p_borrow_id IN INT
)
AS
  v_cnt         INT;
  v_book_id     VARCHAR2(20);
  v_due_date    DATE;
  v_return_date DATE;
  v_overdue     INT;
BEGIN
  SELECT COUNT(*) INTO v_cnt
  FROM borrow
  WHERE borrow_id = p_borrow_id;

  IF v_cnt = 0 THEN
    RAISE EXCEPTION '还书失败：借阅记录不存在';
  END IF;

  SELECT book_id, due_date, return_date
    INTO v_book_id, v_due_date, v_return_date
  FROM borrow
  WHERE borrow_id = p_borrow_id
  FOR UPDATE;

  IF v_return_date IS NOT NULL THEN
    RAISE EXCEPTION '还书失败：该记录已经归还';
  END IF;

  v_overdue := GREATEST(CURRENT_DATE - v_due_date, 0);

  UPDATE borrow
  SET return_date = CURRENT_DATE,
      status = CASE WHEN v_overdue > 0 THEN '逾期' ELSE '已归还' END,
      overdue_days = v_overdue
  WHERE borrow_id = p_borrow_id;

  UPDATE book
  SET stock = stock + 1
  WHERE book_id = v_book_id;

  NULL;
END;
/

-- ------------------------------------------------------------
-- 3. 批量更新逾期记录
-- ------------------------------------------------------------
CREATE OR REPLACE PROCEDURE sp_mark_overdue()
AS
BEGIN
  UPDATE borrow
  SET status = '逾期',
      overdue_days = CURRENT_DATE - due_date
  WHERE return_date IS NULL
    AND due_date < CURRENT_DATE;

  NULL;
END;
/
