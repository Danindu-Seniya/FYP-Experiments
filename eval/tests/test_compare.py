import json
import shutil

import pytest

from vpl_eval.bridge import cli_path
from vpl_eval.experiments.compare import main, parse_filters


def test_parse_filters_handles_json_params():
    assert parse_filters('identity,resynth:{"duration":"fitts","bowSd":0.1},noise') == [
        ("identity", {}),
        ("resynth", {"duration": "fitts", "bowSd": 0.1}),
        ("noise", {}),
    ]


@pytest.mark.skipif(
    shutil.which("node") is None or not cli_path().exists(), reason="TypeScript CLI not built"
)
def test_compare_writes_json_and_markdown(tmp_path):
    code = main(
        [
            "--dataset",
            "synthetic",
            "--trees",
            "20",
            "--window",
            "10",
            "--filters",
            "identity,resynth",
            "--out",
            str(tmp_path),
        ]
    )
    assert code == 0
    data = json.loads(next(tmp_path.glob("*.json")).read_text())
    assert [r["filter"] for r in data["rows"]] == ["identity", "resynth"]
    assert "| `resynth` |" in next(tmp_path.glob("*.md")).read_text()
