# AccessAudit

An automated **database access review and IT general controls (ITGC) audit** for PostgreSQL. It runs 15 read-only control tests, collects evidence, rates each finding by risk, and writes a findings report with recommendations: the same work a technology risk or IT audit team does in a user access review.

It is defensive: the tool only reads catalogue and configuration data, and every query runs in a **read-only transaction** (a test proves writes are refused).

## Controls tested

| ID | ITGC domain | Control | Risk |
|---|---|---|---|
| LA-01 | Logical access | Superuser accounts outside the approved list | High |
| LA-02 | Logical access | Leavers (status LEFT in HR) whose login is still active | High |
| LA-03 | Logical access | Login accounts with no password | High |
| LA-04 | Logical access | Users without a business need who can change sensitive data | High |
| LA-05 | Logical access | Shared or generic accounts | Medium |
| LA-06 | Logical access | Accounts not linked to any employee (orphans) | Medium |
| LA-07 | Logical access | Accounts with no password expiry | Medium |
| LA-08 | Logical access | Non-admin accounts that can create roles or databases | Medium |
| LA-09 | Logical access | Privileges granted to PUBLIC | Medium |
| CM-01 | Change management | Sensitive tables without an audit trail | Medium |
| DI-01 | Data integrity | Tables without a primary key | Low |
| OPS-01 | IT operations | No successful backup within the allowed window | High |
| OPS-02 | IT operations | Failed backups not followed by a success | Medium |
| LM-01 | Logging and monitoring | Connection logging off | Low |
| LM-02 | Logging and monitoring | Schema changes not logged | Medium |

The access review compares database accounts against the **HR employee list**, which is how leavers, orphan accounts and segregation-of-duties issues are found in real audits. Approved superusers, service accounts, sensitive tables and the departments allowed to change them are set in `config.json`.

## Results

The repo includes a synthetic "client" finance database (`sql/01_client_environment.sql`) with typical weaknesses, and a remediation script (`sql/02_remediation.sql`).

| Run | Controls | Findings | High | Medium | Low |
|---|---:|---:|---:|---:|---:|
| Before remediation | 15 | 15 | 5 | 8 | 2 |
| After remediation | 15 | 1 | 0 | 1 | 0 |

The one remaining finding is real: `report_reader` is still not linked to a named owner in HR, so it is reported as residual risk for the client to assign. Full reports: `reports/report_before.md`, `reports/report_after.md`.

Example finding (from the "before" report):

| account | sensitive_table | department | write_rights |
|---|---|---|---|
| ex_emp_karthik | finance.payroll | Finance | INSERT,UPDATE,DELETE |
| finance_team | finance.payroll | not in HR | INSERT,UPDATE,DELETE |
| intern_priya | finance.payroll | Marketing | UPDATE |

## Run it

```bash
# needs PostgreSQL 14+ (a TEST server; the setup script creates roles) and Python 3.10+; no Python packages needed
export PGHOST=... PGPORT=... PGUSER=postgres
psql -d postgres -f sql/01_client_environment.sql     # build the weak client environment
python3 -m accessaudit config.json before             # audit -> reports/report_before.md
psql -d postgres -f sql/02_remediation.sql            # apply fixes
python3 -m accessaudit config.json after              # re-audit -> reports/report_after.md
python3 -m unittest -v                                # 8 end-to-end tests
```

## Design notes

- **Why compare against HR data?** A database alone cannot tell you someone has left the company. Joining accounts to the HR list finds leavers, orphan accounts and people in the wrong department, the most common access findings in audits.
- **Why use `has_table_privilege` instead of reading grants directly?** It answers "can this user actually do this?", including rights inherited from roles and PUBLIC, which is what matters for risk.
- **Why read-only transactions?** An audit tool must never change the system it audits; the test `test_audit_tool_cannot_modify_the_database` proves writes are refused.
- **Why risk ratings?** Clients fix High findings first. Ratings follow impact: unauthorised change to financial data or no recoverable backup is High; missing logging is Lower.
- **Limitations:** PostgreSQL only; checks the database layer, not the application or operating system; risk ratings are a simple fixed scale, not a full risk model.
