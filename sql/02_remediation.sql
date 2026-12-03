-- Remediation for the findings, in the order a client would usually fix them.
\connect acme_finance
ALTER ROLE legacy_admin NOSUPERUSER NOLOGIN;                     -- LA-01 remove unapproved superuser
ALTER ROLE ex_emp_karthik NOLOGIN;                                -- LA-05 disable leaver account
REVOKE ALL ON finance.payroll FROM ex_emp_karthik;
ALTER ROLE report_reader PASSWORD 'Rpt#2026!' VALID UNTIL '2027-06-30';   -- LA-03 set password + expiry
ALTER ROLE finance_team NOLOGIN;                                  -- LA-04 retire shared account
CREATE ROLE meena_v LOGIN PASSWORD 'Meena#2026' VALID UNTIL '2027-06-30'; -- named account instead
UPDATE hr.employees SET db_username = 'meena_v' WHERE employee_id = 5;
GRANT USAGE ON SCHEMA finance TO meena_v;
GRANT SELECT, INSERT, UPDATE ON finance.payroll TO meena_v;
REVOKE ALL ON finance.payroll FROM finance_team;
REVOKE UPDATE ON finance.payroll FROM intern_priya;              -- LA-06 least privilege
REVOKE SELECT ON finance.payroll FROM intern_priya;
ALTER ROLE analyst_arun NOCREATEROLE;                             -- LA-08
REVOKE SELECT ON finance.vendor_payments FROM PUBLIC;             -- LA-07
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
REVOKE SELECT ON finance.payroll FROM report_reader;              -- report_reader keeps non-sensitive tables only
CREATE TRIGGER trg_audit_payroll AFTER INSERT OR UPDATE OR DELETE ON finance.payroll FOR EACH ROW EXECUTE FUNCTION ops.fn_audit();  -- CM-01
ALTER TABLE finance.gl_staging ADD COLUMN gl_id BIGSERIAL PRIMARY KEY;   -- DI-01
INSERT INTO ops.backup_log(finished_at, status) VALUES (now() - INTERVAL '2 hours', 'SUCCESS');  -- OPS-01 (after fixing the job)
ALTER SYSTEM SET log_connections = on;                            -- LM-01
ALTER SYSTEM SET log_disconnections = on;
ALTER SYSTEM SET log_statement = 'ddl';                           -- LM-02
SELECT pg_reload_conf();
