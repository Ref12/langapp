"""Re-applies A1 taught_after gates to verbs.yaml (after build_inventory.py rewrote it)."""
import yaml
import build_sequence as s

verbs = yaml.safe_load((s.CEFR / "verbs.yaml").read_text(encoding="utf8"))
for v in verbs:
    if v["level"] == "a1":
        v["taught_after"] = s.gate_for(v)
(s.CEFR / "verbs.yaml").write_text("# Every verb with its class; taught_after names the A1 grammar slug (fr.a1.<slug>) that teaches its present (A1 only).\n" +
    "\n".join("- " + yaml.safe_dump(x, default_flow_style=True, allow_unicode=True, sort_keys=False, width=10**6).strip() for x in verbs) + "\n", encoding="utf8")
