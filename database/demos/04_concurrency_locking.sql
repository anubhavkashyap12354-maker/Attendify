-- ============================================================================
-- DBMS Demo 04: InnoDB Concurrency Control & Row-Level Locking
-- Run Session A and Session B in two separate MySQL Workbench tabs / clients.
-- ============================================================================

USE attendance_planner;

-- Inspect InnoDB isolation level & lock wait timeout
SELECT @@transaction_isolation, @@innodb_lock_wait_timeout;

-- ============================================================================
-- SESSION A (Tab 1): Acquire an exclusive row lock (SELECT ... FOR UPDATE)
-- ============================================================================
/*
SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ;
START TRANSACTION;

-- Locks ONLY the matching attendance row (student_id=1, subject_id=1, 2026-12-01, slot 1)
-- using the unique index uq_attendance_session; other rows remain unlocked.
SELECT attendance_id, student_id, status, remarks
FROM attendance
WHERE student_id = 1
  AND subject_id = 1
  AND attendance_date = '2026-12-01'
  AND session_slot = 1
FOR UPDATE;

-- Inspect active InnoDB locks from a monitoring query (or Session B):
-- SELECT ENGINE_TRANSACTION_ID, OBJECT_NAME, INDEX_NAME, LOCK_TYPE, LOCK_MODE, LOCK_STATUS, LOCK_DATA
-- FROM performance_schema.data_locks;

-- Update while holding the exclusive row lock
UPDATE attendance
SET remarks = 'Verified during row-lock demo'
WHERE student_id = 1
  AND subject_id = 1
  AND attendance_date = '2026-12-01'
  AND session_slot = 1;

-- Keep transaction open briefly while running Session B below, then:
COMMIT;
*/

-- ============================================================================
-- SESSION B (Tab 2): Concurrent reader & writer behavior
-- ============================================================================
/*
SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ;
START TRANSACTION;

-- 1. Consistent non-locking read (MVCC snapshot): succeeds immediately without waiting
SELECT attendance_id, student_id, status, remarks
FROM attendance
WHERE student_id = 1
  AND subject_id = 1
  AND attendance_date = '2026-12-01'
  AND session_slot = 1;

-- 2. Locking read on a DIFFERENT row (student_id=2): succeeds immediately (row-level granularity!)
SELECT attendance_id, student_id, status, remarks
FROM attendance
WHERE student_id = 2
  AND subject_id = 1
  AND attendance_date = '2026-12-01'
  AND session_slot = 1
FOR UPDATE;

-- 3. Locking read/write on the SAME locked row (student_id=1): waits until Session A COMMITs,
--    or uses NOWAIT / SKIP LOCKED to fail fast instead of blocking:
-- SELECT * FROM attendance
-- WHERE student_id = 1 AND subject_id = 1 AND attendance_date = '2026-12-01' AND session_slot = 1
-- FOR UPDATE NOWAIT;

COMMIT;
*/

-- ============================================================================
-- Deadlock Prevention Best Practice
-- Always acquire row locks in ascending primary-key / roll_number order
-- (ORDER BY student_id ASC) inside bulk attendance transactions.
-- ============================================================================
