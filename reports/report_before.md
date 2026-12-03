# Database access review and ITGC report: acme_finance (before)
Generated 2026-12-02 18:42. Controls tested: 15. Findings: 15 (High 5, Medium 8, Low 2).

## Summary

| ID | Domain | Control | Risk | Result |
|---|---|---|---|---|
| LA-01 | Logical access | Superuser accounts outside the approved list | High | FAIL |
| LA-02 | Logical access | Login accounts that leave the organisation but stay active (leavers) | High | FAIL |
| LA-03 | Logical access | Login accounts with no password | High | FAIL |
| LA-04 | Logical access | Users without a business need can change sensitive data | High | FAIL |
| OPS-01 | IT operations | No successful backup in the last 24 hours | High | FAIL |
| CM-01 | Change management | Sensitive tables without an audit trail of changes | Medium | FAIL |
| LA-05 | Logical access | Shared or generic login accounts | Medium | FAIL |
| LA-06 | Logical access | Login accounts not linked to any employee (orphans) | Medium | FAIL |
| LA-07 | Logical access | Login accounts with no password expiry | Medium | FAIL |
| LA-08 | Logical access | Non-admin accounts that can create roles or databases | Medium | FAIL |
| LA-09 | Logical access | Privileges granted to PUBLIC (every login) | Medium | FAIL |
| LM-02 | Logging and monitoring | Schema changes are not logged | Medium | FAIL |
| OPS-02 | IT operations | Failed backup runs in the last 7 days | Medium | FAIL |
| DI-01 | Data integrity | Tables without a primary key | Low | FAIL |
| LM-01 | Logging and monitoring | Connection logging is switched off | Low | FAIL |

## Findings

### LA-01 (High): Superuser accounts outside the approved list
**Domain:** Logical access

**Evidence:**

| account |
|---|
| legacy_admin |

**Recommendation:** Remove SUPERUSER from unapproved accounts; keep superuser access to named, approved DBAs only.

### LA-02 (High): Login accounts that leave the organisation but stay active (leavers)
**Domain:** Logical access

**Evidence:**

| full_name | account | left_on |
|---|---|---|
| Karthik R | ex_emp_karthik | 2026-08-31 |

**Recommendation:** Disable database access on the employee's last working day; link the HR exit process to access removal.

### LA-03 (High): Login accounts with no password
**Domain:** Logical access

**Evidence:**

| account |
|---|
| report_reader |

**Recommendation:** Set strong passwords (or certificate / SSO authentication) for every login account.

### LA-04 (High): Users without a business need can change sensitive data
**Domain:** Logical access

**Evidence:**

| account | sensitive_table | department | write_rights |
|---|---|---|---|
| ex_emp_karthik | finance.payroll | Finance | INSERT,UPDATE,DELETE |
| finance_team | finance.payroll | not in HR | INSERT,UPDATE,DELETE |
| intern_priya | finance.payroll | Marketing | UPDATE |

**Recommendation:** Apply least privilege: only named users in the owning department get write access; review access quarterly.

### OPS-01 (High): No successful backup in the last 24 hours
**Domain:** IT operations

**Evidence:**

| last_successful_backup |
|---|
| 2026-11-26T18:42:24.243868+00:00 |

**Recommendation:** Fix the failing backup job, alert on failure, and test restores regularly.

### CM-01 (Medium): Sensitive tables without an audit trail of changes
**Domain:** Change management

**Evidence:**

| sensitive_table |
|---|
| finance.payroll |

**Recommendation:** Log every insert, update and delete on sensitive tables (who, when, what) and review the log.

### LA-05 (Medium): Shared or generic login accounts
**Domain:** Logical access

**Evidence:**

| account |
|---|
| finance_team |
| legacy_admin |

**Recommendation:** Replace shared accounts with named personal accounts so every action is traceable to one person.

### LA-06 (Medium): Login accounts not linked to any employee (orphans)
**Domain:** Logical access

**Evidence:**

| account |
|---|
| finance_team |
| legacy_admin |
| report_reader |

**Recommendation:** Map every account to an owner in HR records, or disable it.

### LA-07 (Medium): Login accounts with no password expiry
**Domain:** Logical access

**Evidence:**

| account |
|---|
| finance_team |
| legacy_admin |
| report_reader |

**Recommendation:** Set VALID UNTIL on accounts and enforce periodic password rotation.

### LA-08 (Medium): Non-admin accounts that can create roles or databases
**Domain:** Logical access

**Evidence:**

| account | can_create_roles | can_create_databases |
|---|---|---|
| analyst_arun | True | False |

**Recommendation:** Restrict CREATEROLE and CREATEDB to administrators; grant through a controlled request process.

### LA-09 (Medium): Privileges granted to PUBLIC (every login)
**Domain:** Logical access

**Evidence:**

| object | privilege |
|---|---|
| finance.vendor_payments | SELECT |
| schema public | CREATE |

**Recommendation:** Revoke privileges from PUBLIC; grant to specific roles instead.

### LM-02 (Medium): Schema changes are not logged
**Domain:** Logging and monitoring

**Evidence:**

| setting | value |
|---|---|
| log_statement | none |

**Recommendation:** Set log_statement to 'ddl' (or 'mod') so structure changes leave a trace.

### OPS-02 (Medium): Failed backup runs in the last 7 days
**Domain:** IT operations

**Evidence:**

| run_id | finished_at | status |
|---|---|---|
| 2 | 2026-11-27T18:42:24.243868+00:00 | FAILED |
| 3 | 2026-11-28T18:42:24.243868+00:00 | FAILED |

**Recommendation:** Investigate each failure, record the root cause, and confirm a later backup succeeded.

### DI-01 (Low): Tables without a primary key
**Domain:** Data integrity

**Evidence:**

| table |
|---|
| finance.gl_staging |

**Recommendation:** Add primary keys so every record is uniquely identifiable and duplicates are prevented.

### LM-01 (Low): Connection logging is switched off
**Domain:** Logging and monitoring

**Evidence:**

| setting | value |
|---|---|
| log_connections | off |
| log_disconnections | off |

**Recommendation:** Turn on log_connections and log_disconnections so logins can be traced.

