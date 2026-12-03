import json, os, subprocess, sys, datetime, pathlib

BASE = pathlib.Path(__file__).parent
LOG = BASE / "logs"; LOG.mkdir(exist_ok=True)

db_id = os.environ.get("NOTION_DB_ID", "").strip().replace("-", "")
if len(db_id) != 32:
    sys.exit("NOTION_DB_ID 형식 오류: 하이픈 제외 32자리여야 합니다")

prompt = (BASE / "prompt.md").read_text(encoding="utf-8")
prompt = prompt.replace("{{NOTION_DB_ID}}", db_id)

cmd = [
    "claude", "-p", prompt,
    "--mcp-config", str(BASE / "mcp.json"),
    "--allowedTools", "mcp__firecrawl,mcp__notion",   # 서버 단위로 허용
    "--output-format", "json",
    "--max-turns", "30",                               # 무한 루프 방지
]

stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M")
try:
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=900, encoding="utf-8")
except subprocess.TimeoutExpired:
    (LOG / f"{stamp}_ERROR.txt").write_text("timeout", encoding="utf-8")
    sys.exit(1)

(LOG / f"{stamp}_raw.json").write_text(p.stdout, encoding="utf-8")
if p.stderr:
    (LOG / f"{stamp}_stderr.txt").write_text(p.stderr, encoding="utf-8")

ok = p.returncode == 0
try:
    out = json.loads(p.stdout)
    ok = ok and not out.get("is_error", False)
    print(out.get("result", "")[:2000])          # 완료 보고(저장/건너뜀/실패 표)
except json.JSONDecodeError:
    ok = False

sys.exit(0 if ok else 1)