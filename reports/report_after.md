# Database access review and ITGC report: acme_finance (after)
Generated 2026-12-02 18:42. Controls tested: 15. Findings: 1 (High 0, Medium 1, Low 0).

## Summary

| ID | Domain | Control | Risk | Result |
|---|---|---|---|---|
| LA-06 | Logical access | Login accounts not linked to any employee (orphans) | Medium | FAIL |
| LA-01 | Logical access | Superuser accounts outside the approved list | High | PASS |
| LA-02 | Logical access | Login accounts that leave the organisation but stay active (leavers) | High | PASS |
| LA-03 | Logical access | Login accounts with no password | High | PASS |
| LA-04 | Logical access | Users without a business need can change sensitive data | High | PASS |
| OPS-01 | IT operations | No successful backup in the last 24 hours | High | PASS |
| CM-01 | Change management | Sensitive tables without an audit trail of changes | Medium | PASS |
| LA-05 | Logical access | Shared or generic login accounts | Medium | PASS |
| LA-07 | Logical access | Login accounts with no password expiry | Medium | PASS |
| LA-08 | Logical access | Non-admin accounts that can create roles or databases | Medium | PASS |
| LA-09 | Logical access | Privileges granted to PUBLIC (every login) | Medium | PASS |
| LM-02 | Logging and monitoring | Schema changes are not logged | Medium | PASS |
| OPS-02 | IT operations | Failed backup runs in the last 7 days | Medium | PASS |
| DI-01 | Data integrity | Tables without a primary key | Low | PASS |
| LM-01 | Logging and monitoring | Connection logging is switched off | Low | PASS |

## Findings

### LA-06 (Medium): Login accounts not linked to any employee (orphans)
**Domain:** Logical access

**Evidence:**

| account |
|---|
| report_reader |

**Recommendation:** Map every account to an owner in HR records, or disable it.

