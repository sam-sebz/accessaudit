"""Run read-only queries through psql and return rows as dicts (no third-party driver needed)."""
import json, subprocess

def query(database: str, sql: str) -> list[dict]:
    wrapped = f"SELECT coalesce(json_agg(t), '[]'::json) FROM ({sql}) t"
    out = subprocess.run(["psql", "-X", "-q", "-At", "-v", "ON_ERROR_STOP=1", "-d", database,
                          "-c", "SET default_transaction_read_only = on;", "-c", wrapped],
                         capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip())
    return json.loads(out.stdout.strip())
