-- ============================================================================
-- DBMS Demo 03: ACID Transactions (Atomicity, Consistency, Isolation, Durability)
-- ============================================================================

USE attendance_planner;

-- ----------------------------------------------------------------------------
-- Demo A: Atomic Bulk Session Marking with SAVEPOINT and ROLLBACK TO
-- ----------------------------------------------------------------------------
START TRANSACTION;

-- Mark slot 2 for CS501 on 2026-12-12 for two students
INSERT INTO attendance (student_id, subject_id, marked_by_faculty_id, attendance_date, session_slot, status, remarks)
VALUES
    (1, 1, 1, '2026-12-12', 2, 'PRESENT', 'ACID demo valid row 1'),
    (2, 1, 1, '2026-12-12', 2, 'PRESENT', 'ACID demo valid row 2')
ON DUPLICATE KEY UPDATE status = VALUES(status), remarks = VALUES(remarks);

SAVEPOINT after_valid_batch;

-- Insert a third row that we decide to undo using SAVEPOINT (partial rollback)
INSERT INTO attendance (student_id, subject_id, marked_by_faculty_id, attendance_date, session_slot, status, remarks)
VALUES
    (3, 1, 1, '2026-12-12', 2, 'ABSENT', 'Accidental mark - rolled back to savepoint')
ON DUPLICATE KEY UPDATE status = VALUES(status), remarks = VALUES(remarks);

ROLLBACK TO SAVEPOINT after_valid_batch;

-- Commit only the valid rows before the savepoint (Durability once committed)
COMMIT;

-- Verify committed state
SELECT student_id, subject_id, attendance_date, session_slot, status, remarks
FROM attendance
WHERE attendance_date = '2026-12-12' AND subject_id = 1 AND session_slot = 2;

-- Clean up demo rows inside a transaction so sample dataset remains clean
START TRANSACTION;
DELETE FROM attendance
WHERE attendance_date = '2026-12-12' AND subject_id = 1 AND session_slot = 2;
COMMIT;

-- ----------------------------------------------------------------------------
-- Demo B: Consistency & Atomicity Rollback on Constraint Violation
-- Uncomment the invalid INSERT inside a transaction to observe rollback behavior:
--
-- START TRANSACTION;
-- INSERT INTO attendance (student_id, subject_id, marked_by_faculty_id, attendance_date, session_slot, status)
-- VALUES (1, 1, 1, '2026-12-13', 1, 'PRESENT');
-- -- Invalid session_slot = 99 violates CHECK (session_slot BETWEEN 1 AND 8):
-- INSERT INTO attendance (student_id, subject_id, marked_by_faculty_id, attendance_date, session_slot, status)
-- VALUES (2, 1, 1, '2026-12-13', 99, 'PRESENT');
-- ROLLBACK; -- Ensures row 1 is also undone so partial session writes never persist
-- ----------------------------------------------------------------------------
