-- A small "client" environment to audit: a finance database with typical real-world weaknesses.
-- Everything here is synthetic. Run as a superuser on a TEST server only.
-- Reset server logging to defaults so the environment always starts in the same (weak) state
ALTER SYSTEM RESET log_connections;
ALTER SYSTEM RESET log_disconnections;
ALTER SYSTEM RESET log_statement;
SELECT pg_reload_conf();
DROP DATABASE IF EXISTS acme_finance;
DO $$ DECLARE r TEXT; BEGIN
  FOREACH r IN ARRAY ARRAY['app_service','dba_ravi','legacy_admin','finance_team','intern_priya','analyst_arun','ex_emp_karthik','report_reader','audit_owner','meena_v']
  LOOP IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) THEN EXECUTE format('DROP OWNED BY %I CASCADE', r); EXECUTE format('DROP ROLE %I', r); END IF; END LOOP;
EXCEPTION WHEN others THEN RAISE NOTICE 'cleanup: %', SQLERRM; END $$;
CREATE DATABASE acme_finance;
\connect acme_finance

-- Roles (logins). Weaknesses are deliberate and listed in README.
CREATE ROLE audit_owner NOLOGIN;                                             -- owns audit objects
CREATE ROLE app_service   LOGIN PASSWORD 'Svc#2026!' VALID UNTIL '2027-06-30';
CREATE ROLE dba_ravi      LOGIN SUPERUSER PASSWORD 'Dba#2026!' VALID UNTIL '2027-06-30';  -- approved DBA
CREATE ROLE legacy_admin  LOGIN SUPERUSER PASSWORD 'admin123';               -- unapproved superuser, no expiry
CREATE ROLE finance_team  LOGIN PASSWORD 'Finance@1';                        -- shared/generic account
CREATE ROLE intern_priya  LOGIN PASSWORD 'Intern#26' VALID UNTIL '2027-06-30';
CREATE ROLE analyst_arun  LOGIN CREATEROLE PASSWORD 'Arun#2026' VALID UNTIL '2027-06-30'; -- can create roles
CREATE ROLE ex_emp_karthik LOGIN PASSWORD 'Karthik#25' VALID UNTIL '2027-06-30';      -- left the company
CREATE ROLE report_reader LOGIN;                                             -- login with no password

CREATE SCHEMA finance;
CREATE SCHEMA hr;
CREATE SCHEMA ops;

CREATE TABLE finance.payroll (
  payroll_id SERIAL PRIMARY KEY, employee_id INT NOT NULL, month DATE NOT NULL,
  gross_inr NUMERIC(12,2) NOT NULL CHECK (gross_inr >= 0), bank_account TEXT NOT NULL);
CREATE TABLE finance.vendor_payments (
  payment_id SERIAL PRIMARY KEY, vendor TEXT NOT NULL, amount_inr NUMERIC(12,2) NOT NULL, approved_by TEXT);
CREATE TABLE finance.gl_staging (entry_date DATE, account TEXT, amount_inr NUMERIC(12,2));   -- no primary key

-- HR master: who actually works here (the source of truth for access reviews)
CREATE TABLE hr.employees (
  employee_id INT PRIMARY KEY, full_name TEXT NOT NULL, db_username TEXT UNIQUE,
  department TEXT NOT NULL, status TEXT NOT NULL CHECK (status IN ('ACTIVE','LEFT')), left_on DATE);
INSERT INTO hr.employees VALUES
 (1,'Ravi Kumar','dba_ravi','IT','ACTIVE',NULL),
 (2,'Priya S','intern_priya','Marketing','ACTIVE',NULL),
 (3,'Arun M','analyst_arun','Finance','ACTIVE',NULL),
 (4,'Karthik R','ex_emp_karthik','Finance','LEFT','2026-08-31'),
 (5,'Meena V',NULL,'Finance','ACTIVE',NULL);

-- Operations: backup log written by the backup job
CREATE TABLE ops.backup_log (run_id SERIAL PRIMARY KEY, finished_at TIMESTAMPTZ NOT NULL, status TEXT NOT NULL);
INSERT INTO ops.backup_log(finished_at, status) VALUES
 (now() - INTERVAL '6 days', 'SUCCESS'), (now() - INTERVAL '5 days', 'FAILED'), (now() - INTERVAL '4 days', 'FAILED');

-- Grants (some excessive on purpose)
GRANT USAGE ON SCHEMA finance, hr, ops TO app_service, finance_team, intern_priya, analyst_arun, ex_emp_karthik, report_reader;
GRANT SELECT, INSERT, UPDATE ON finance.vendor_payments TO app_service;
GRANT SELECT, INSERT, UPDATE, DELETE ON finance.payroll TO finance_team, ex_emp_karthik;
GRANT SELECT, UPDATE ON finance.payroll TO intern_priya;           -- Marketing intern can change payroll
GRANT SELECT ON finance.vendor_payments TO PUBLIC;                  -- every login can read payments
GRANT CREATE ON SCHEMA public TO PUBLIC;                             -- anyone can create objects in public
GRANT SELECT ON ALL TABLES IN SCHEMA finance TO report_reader;

-- Audit trail exists for vendor_payments only (payroll has none)
CREATE TABLE ops.audit_log (id BIGSERIAL PRIMARY KEY, table_name TEXT, action TEXT, changed_by TEXT DEFAULT current_user, changed_at TIMESTAMPTZ DEFAULT now(), row_data JSONB);
CREATE FUNCTION ops.fn_audit() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path = ops AS $$
BEGIN INSERT INTO ops.audit_log(table_name, action, row_data) VALUES (TG_TABLE_SCHEMA||'.'||TG_TABLE_NAME, TG_OP, to_jsonb(COALESCE(NEW, OLD))); RETURN COALESCE(NEW, OLD); END $$;
CREATE TRIGGER trg_audit_vendor_payments AFTER INSERT OR UPDATE OR DELETE ON finance.vendor_payments FOR EACH ROW EXECUTE FUNCTION ops.fn_audit();
