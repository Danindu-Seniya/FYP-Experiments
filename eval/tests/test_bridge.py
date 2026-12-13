import shutil

import numpy as np
import pytest

from vpl_eval.bridge import apply_transform, cli_path
from vpl_eval.synthetic import make_dataset

needs_cli = pytest.mark.skipif(
    shutil.which("node") is None or not cli_path().exists(),
    reason="TypeScript CLI not built (run npm run build at the repo root)",
)


@needs_cli
def test_identity_round_trips_through_typescript():
    sessions = make_dataset(n_users=2, sessions_per_user=1, n_movements=5)
    out = apply_transform(sessions, "identity", seed=3)
    for a, b in zip(sessions, out, strict=True):
        assert a.session_id == b.session_id and a.user_id == b.user_id
        np.testing.assert_allclose(a.t, b.t)
        np.testing.assert_allclose(a.x, b.x)
        assert list(a.kind) == list(b.kind)


@needs_cli
def test_unknown_transform_is_an_error():
    with pytest.raises(RuntimeError, match="unknown transform"):
        apply_transform(make_dataset(n_users=1, sessions_per_user=1, n_movements=2), "nope")
