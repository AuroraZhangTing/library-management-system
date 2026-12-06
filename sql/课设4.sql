-- ============================================================
-- 图书管理系统 04_trigger.sql
-- 数据库：openGauss / bookdb
-- 内容：借阅日志触发器
-- 执行方式：建议使用 gsql -f 整个文件执行
-- ============================================================

SET search_path TO public;

CREATE OR REPLACE FUNCTION fn_borrow_log()
RETURNS TRIGGER
AS $$
BEGIN
  IF TG_OP = 'INSERT' THEN
    INSERT INTO operation_log
      (user_id, action, target_type, target_id, detail)
    VALUES
      (NULL, '借阅', 'borrow', NEW.borrow_id::text,
       '读者 ' || NEW.reader_id || ' 借阅图书 ' || NEW.book_id);

  ELSIF TG_OP = 'UPDATE'
        AND OLD.return_date IS NULL
        AND NEW.return_date IS NOT NULL THEN
    INSERT INTO operation_log
      (user_id, action, target_type, target_id, detail)
    VALUES
      (NULL, '归还', 'borrow', NEW.borrow_id::text,
       '借阅记录 ' || NEW.borrow_id || ' 已归还，状态 ' || NEW.status);
  END IF;

  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_borrow_log ON borrow;

CREATE TRIGGER trg_borrow_log
AFTER INSERT OR UPDATE ON borrow
FOR EACH ROW
EXECUTE PROCEDURE fn_borrow_log();

-- 检查触发器
SELECT tgname
FROM pg_trigger
WHERE tgname = 'trg_borrow_log';
