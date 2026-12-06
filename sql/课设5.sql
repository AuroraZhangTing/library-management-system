-- ============================================================
-- 图书管理系统 课设5.sql
-- 内容：创建 openGauss 数据库定时任务
-- 作用：每天调用 sp_mark_overdue()，自动更新逾期记录
-- 注意：job_id = 1001 只需创建一次，重复执行会提示任务已存在
-- ============================================================

SET search_path TO public;

SELECT pkg_service.job_submit(
  1001,
  'CALL sp_mark_overdue();',
  SYSDATE,
  'sysdate + 1'
);

COMMIT;

-- 查看任务
SELECT job_id,
       dbname,
       job_status,
       next_run_date,
       interval
FROM pg_job
WHERE job_id = 1001;
