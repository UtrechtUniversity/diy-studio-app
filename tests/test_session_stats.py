"""Test session telemetry without a GUI or network access."""

from unittest.mock import Mock

from modules.session_stats import SessionStats, session


def test_session_telemetry_is_independent_of_gui(tmp_path, monkeypatch):
    """Only the enabled session should send its counters to its own host."""
    post = Mock(return_value=Mock(status_code=200))
    monkeypatch.setattr(session, "post", post)
    csv_path = tmp_path / "stats.csv"
    csv_path.touch()
    enabled = SessionStats(
        str(csv_path), "studio", True, webhost="https://example.test/app/"
    )
    disabled = SessionStats(
        str(csv_path), "other", False, webhost="https://other.test/"
    )

    disabled.update("recs_total")
    disabled.write()
    assert disabled.recs_total == 0
    post.assert_not_called()

    enabled.update("recs_total")
    enabled.write()
    post.assert_called_once()
    assert post.call_args.args == ("https://example.test/app/receive_stats.php",)
    assert post.call_args.kwargs["json"]["recs_total"] == 1
    assert post.call_args.kwargs["json"]["studio"] == "studio"
