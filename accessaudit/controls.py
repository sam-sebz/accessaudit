"""Control catalogue. Each control has an ITGC domain, a risk rating, a read-only SQL test and a recommendation.
A control FAILS when its query returns any rows; the rows are the evidence."""
from dataclasses import dataclass

@dataclass
class Control:
    id: str
    domain: str
    title: str
    risk: str            # High / Medium / Low
    sql: str             # read-only; returns offending rows
    recommendation: str

def _list(values):  # SQL array literal from a Python list of names
    return "ARRAY[" + ",".join("'" + v.replace("'", "''") + "'" for v in values) + "]::text[]"

def build_controls(cfg: dict) -> list[Control]:
    approved = _list(cfg["approved_superusers"])
    trusted = _list(cfg["approved_superusers"] + cfg["service_accounts"])
    sensitive = _list(cfg["sensitive_tables"])
    depts = _list(cfg["departments_allowed_to_change_sensitive_data"])
    hr, backup = cfg["hr_table"], cfg["backup_log_table"]
    return [
        Control("LA-01", "Logical access", "Superuser accounts outside the approved list", "High",
            f"SELECT rolname AS account FROM pg_roles WHERE rolsuper AND rolcanlogin AND rolname <> ALL({approved}) ORDER BY 1",
            "Remove SUPERUSER from unapproved accounts; keep superuser access to named, approved DBAs only."),
        Control("LA-02", "Logical access", "Login accounts that leave the organisation but stay active (leavers)", "High",
            f"SELECT e.full_name, e.db_username AS account, e.left_on FROM {hr} e JOIN pg_roles r ON r.rolname = e.db_username "
            f"WHERE e.status = 'LEFT' AND r.rolcanlogin ORDER BY 2",
            "Disable database access on the employee's last working day; link the HR exit process to access removal."),
        Control("LA-03", "Logical access", "Login accounts with no password", "High",
            f"SELECT rolname AS account FROM pg_authid WHERE rolcanlogin AND rolpassword IS NULL AND rolname <> ALL({approved}) ORDER BY 1",
            "Set strong passwords (or certificate / SSO authentication) for every login account."),
        Control("LA-04", "Logical access", "Users without a business need can change sensitive data", "High",
            f"SELECT r.rolname AS account, t.tbl AS sensitive_table, coalesce(e.department, 'not in HR') AS department, "
            f"concat_ws(',', CASE WHEN has_table_privilege(r.oid, t.tbl, 'INSERT') THEN 'INSERT' END, "
            f"CASE WHEN has_table_privilege(r.oid, t.tbl, 'UPDATE') THEN 'UPDATE' END, "
            f"CASE WHEN has_table_privilege(r.oid, t.tbl, 'DELETE') THEN 'DELETE' END) AS write_rights "
            f"FROM pg_roles r CROSS JOIN unnest({sensitive}) AS t(tbl) LEFT JOIN {hr} e ON e.db_username = r.rolname "
            f"WHERE r.rolcanlogin AND NOT r.rolsuper AND r.rolname <> ALL({trusted}) "
            f"AND (has_table_privilege(r.oid, t.tbl, 'INSERT') OR has_table_privilege(r.oid, t.tbl, 'UPDATE') OR has_table_privilege(r.oid, t.tbl, 'DELETE')) "
            f"AND (e.department IS NULL OR e.department <> ALL({depts}) OR e.status = 'LEFT') ORDER BY 1, 2",
            "Apply least privilege: only named users in the owning department get write access; review access quarterly."),
        Control("LA-05", "Logical access", "Shared or generic login accounts", "Medium",
            f"SELECT rolname AS account FROM pg_roles WHERE rolcanlogin AND rolname ~* '{cfg['generic_name_pattern']}' AND rolname <> ALL({trusted}) ORDER BY 1",
            "Replace shared accounts with named personal accounts so every action is traceable to one person."),
        Control("LA-06", "Logical access", "Login accounts not linked to any employee (orphans)", "Medium",
            f"SELECT rolname AS account FROM pg_roles r WHERE rolcanlogin AND rolname <> ALL({trusted}) "
            f"AND NOT EXISTS (SELECT 1 FROM {hr} e WHERE e.db_username = r.rolname) ORDER BY 1",
            "Map every account to an owner in HR records, or disable it."),
        Control("LA-07", "Logical access", "Login accounts with no password expiry", "Medium",
            f"SELECT rolname AS account FROM pg_roles WHERE rolcanlogin AND rolvaliduntil IS NULL AND rolname <> ALL({approved}) ORDER BY 1",
            "Set VALID UNTIL on accounts and enforce periodic password rotation."),
        Control("LA-08", "Logical access", "Non-admin accounts that can create roles or databases", "Medium",
            f"SELECT rolname AS account, rolcreaterole AS can_create_roles, rolcreatedb AS can_create_databases FROM pg_roles "
            f"WHERE rolcanlogin AND NOT rolsuper AND (rolcreaterole OR rolcreatedb) AND rolname <> ALL({trusted}) ORDER BY 1",
            "Restrict CREATEROLE and CREATEDB to administrators; grant through a controlled request process."),
        Control("LA-09", "Logical access", "Privileges granted to PUBLIC (every login)", "Medium",
            f"SELECT n.nspname || '.' || c.relname AS object, a.privilege_type AS privilege FROM pg_class c "
            f"JOIN pg_namespace n ON n.oid = c.relnamespace, aclexplode(c.relacl) a WHERE a.grantee = 0 "
            f"AND n.nspname NOT IN ('pg_catalog','information_schema') "
            f"UNION ALL SELECT 'schema ' || n.nspname, a.privilege_type FROM pg_namespace n, aclexplode(n.nspacl) a "
            f"WHERE a.grantee = 0 AND a.privilege_type = 'CREATE' ORDER BY 1",
            "Revoke privileges from PUBLIC; grant to specific roles instead."),
        Control("CM-01", "Change management", "Sensitive tables without an audit trail of changes", "Medium",
            f"SELECT t.tbl AS sensitive_table FROM unnest({sensitive}) AS t(tbl) WHERE NOT EXISTS "
            f"(SELECT 1 FROM pg_trigger g WHERE g.tgrelid = t.tbl::regclass AND NOT g.tgisinternal) ORDER BY 1",
            "Log every insert, update and delete on sensitive tables (who, when, what) and review the log."),
        Control("DI-01", "Data integrity", "Tables without a primary key", "Low",
            "SELECT n.nspname || '.' || c.relname AS table FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
            "WHERE c.relkind = 'r' AND n.nspname NOT IN ('pg_catalog','information_schema') "
            "AND NOT EXISTS (SELECT 1 FROM pg_constraint k WHERE k.conrelid = c.oid AND k.contype = 'p') ORDER BY 1",
            "Add primary keys so every record is uniquely identifiable and duplicates are prevented."),
        Control("OPS-01", "IT operations", f"No successful backup in the last {cfg['max_hours_since_backup']} hours", "High",
            f"SELECT max(finished_at) AS last_successful_backup FROM {backup} WHERE status = 'SUCCESS' "
            f"HAVING coalesce(max(finished_at), 'epoch') < now() - INTERVAL '{int(cfg['max_hours_since_backup'])} hours'",
            "Fix the failing backup job, alert on failure, and test restores regularly."),
        Control("OPS-02", "IT operations", "Failed backup runs in the last 7 days", "Medium",
            f"SELECT run_id, finished_at, status FROM {backup} WHERE status <> 'SUCCESS' AND finished_at > now() - INTERVAL '7 days' "
            f"AND finished_at > coalesce((SELECT max(finished_at) FROM {backup} WHERE status = 'SUCCESS'), 'epoch') ORDER BY 1",
            "Investigate each failure, record the root cause, and confirm a later backup succeeded."),
        Control("LM-01", "Logging and monitoring", "Connection logging is switched off", "Low",
            "SELECT name AS setting, setting AS value FROM pg_settings WHERE name IN ('log_connections','log_disconnections') AND setting = 'off'",
            "Turn on log_connections and log_disconnections so logins can be traced."),
        Control("LM-02", "Logging and monitoring", "Schema changes are not logged", "Medium",
            "SELECT name AS setting, setting AS value FROM pg_settings WHERE name = 'log_statement' AND setting = 'none'",
            "Set log_statement to 'ddl' (or 'mod') so structure changes leave a trace."),
    ]
