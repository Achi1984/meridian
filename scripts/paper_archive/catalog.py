"""Public paper data only. Map bot IDs to workflow, artifact and allowed member names."""

GRID = "btc-grid-paper"
SCALP = "btc-scalp-paper"
STABLE = "top100-runner-stable-ab"
VOLUME = "v12-volume176"
REVERSAL = tuple(
    "v12-" + coin + "-" + horizon
    for coin in ("algo", "icp", "ena", "ltc", "etc")
    for horizon in (("paper", "120", "240", "480") if coin in ("algo", "icp")
                    else ("240", "480"))
) + ("v12-portfolio-5000", "v12-corr-5000")

ARTIFACTS = {
    GRID: {"btc-grid-paper.yml": {"btc-grid-comparison": ["report.json"],
                                  "fixed-grid-buy-pause": ["fixed-grid-buy-pause.json"]}},
    SCALP: {"btc-scalp-paper.yml": {"btc-scalp-paper": ["replay.json"]}},
    STABLE: {"top100-runner-paper.yml": {}},
    VOLUME: {"volume176.yml": {"lab180-*": ["state.json", "Dashboard.md", "base"]}},
}
for branch in REVERSAL:
    workflow = branch.removeprefix("v12-")
    snapshot = workflow.removesuffix("-paper") + "-snapshot"
    members = {snapshot: ["state.json", "events.json", "previous"]}
    if workflow == "icp-paper":
        members["icp-matrix"] = ["prior", "forward.json"]
    if workflow == "algo-paper":
        members.update({"algo-book-early": ["evidence.json"], "algo-book-late": ["evidence.json"]})
    ARTIFACTS[branch] = {workflow + ".yml": members}
