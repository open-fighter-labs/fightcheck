"""Self-contained report with escaped user-supplied fields and no scripts."""

from html import escape


def page(data, title="Roster review"):
    sections = []
    for item in data["fighters"]:
        run = item["runtime"]
        sprites = item.get("sprites", {})
        issues = item["errors"] + item["warnings"]
        name = escape(item.get("displayname", item["folder"]))
        status = item["status"]
        match = run["status"]
        if match == "completed":
            score = " / ".join(map(str, run["life"]))
            winner = run["winner"]
            label = name if winner == run["players"][0] else escape(winner or "Draw")
            match = f'{escape(run["finish"])} · {label} · HP {score}'
        else:
            match += " " + escape(run.get("reason", ""))
        details = "".join(f"<li>{escape(s)}</li>" for s in issues)
        engine = "".join(f"<li>{escape(s)}</li>" for s in run.get("warnings", {}))
        numbers = "Sprite coverage unknown"
        if sprites:
            numbers = (f'{sprites["required"]}/63 reactions &nbsp; · &nbsp; '
                       f'{sprites["throw"]}/11 KFM throw sprites')
        sections.append(f"""<article>
          <header><h2>{name}</h2><b class="{status}">{status.upper()}</b></header>
          <p>{numbers}</p><p>IKEMEN GO &nbsp; {match}</p>
          <ul>{details}</ul><details><summary>Build and engine messages</summary>
          <code>{escape(item.get("buildSha256", "Unavailable"))}</code>
          <ul>{engine}</ul></details></article>""")
    summary = data["summary"]
    finished = sum(f["runtime"]["status"] == "completed" for f in data["fighters"])
    caption = "Test new fighters against stock Kung Fu Man first. No CPU round was run."
    if any(f["runtime"]["status"] != "untested" for f in data["fighters"]):
        caption = (f"{finished} of {len(sections)} fighters completed a level 8 round "
                   "against Kung Fu Man. HP lists challenger first.")
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>FightCheck · {escape(title)}</title>
<style>
*{{box-sizing:border-box}}body{{font:16px/1.5 system-ui;background:#101624;color:#eff5ff;
max-width:1080px;margin:4vw auto;padding:0 20px}}h1{{font-size:clamp(34px,6vw,64px);margin:0}}
small,summary,.pass{{color:#78edcd}}b,small{{font: bold 14px monospace;letter-spacing:.08em}}
.warn{{color:#ffcf73}}.fail{{color:#ff9292}}main{{display:grid;gap:16px;
grid-template-columns:repeat(auto-fit,minmax(min(100%,380px),1fr))}}
article{{background:#1b2539;padding:22px;border-radius:12px;border:1px solid #324158;
overflow-wrap:anywhere}}header{{display:flex;align-items:center;justify-content:space-between}}
h2,p{{margin:0 0 8px}}ul{{padding-left:18px;color:#cbd7ee;font-size:14px}}
summary{{cursor:pointer}}code{{font-size:13px}}aside{{padding:18px 0 26px;color:#cbd7ee}}
</style><small>FIGHTCHECK &nbsp; / &nbsp; {escape(data["version"])}</small>
<h1>{escape(title)}</h1>
<strong>{summary.get('pass', 0)} passed · {summary.get('warn', 0)} with warnings ·
{summary.get('fail', 0)} failed</strong>
<aside>Badges cover static checks. {caption} Test the throw and ten-round benchmark separately. Certification is optional.</aside>
<main>{''.join(sections)}</main>
<aside>Missing reactions can affect throws even when a fight ends normally.
Check engine messages separately. MUGEN gameplay and sprite alignment require manual review.</aside></html>"""
