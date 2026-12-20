"""The demo and FAQ seeds run on demand, not at container start (STU-488)."""

from pathlib import Path
from unittest.mock import patch

from django.core.management import CommandError, call_command

from apps.common.management.commands.seed_demo_data import STEP_NAMES

PATCH_TARGET = "apps.common.management.commands.seed_demo_data.call_command"
RENDER_START = Path(__file__).resolve().parents[3] / "scripts" / "render_start.sh"


def run(side_effect=None, **options):
    """Run the command, returning the steps it called and any CommandError."""
    with patch(PATCH_TARGET, side_effect=side_effect) as mocked:
        error = None
        try:
            call_command("seed_demo_data", **options)
        except CommandError as exc:
            error = exc
        called = [call.args[0] for call in mocked.call_args_list]
    return called, error


def test_runs_every_seed_in_order():
    called, error = run()
    assert error is None
    assert called == list(STEP_NAMES)


def test_only_runs_the_requested_steps_in_the_requested_order():
    called, error = run(only=["seed_dashboard_demo", "seed_branding_faq"])
    assert error is None
    assert called == ["seed_dashboard_demo", "seed_branding_faq"]


def test_a_failure_stops_the_run():
    called, error = run(side_effect=[None, CommandError("boom")])
    assert isinstance(error, CommandError)
    assert called == list(STEP_NAMES[:2])


def test_keep_going_runs_every_step_and_reports_the_failures():
    called, error = run(side_effect=CommandError("boom"), keep_going=True)
    assert called == list(STEP_NAMES)
    assert isinstance(error, CommandError)
    assert "seed_communications_faq" in str(error)


def test_render_start_no_longer_runs_the_seeds():
    script = RENDER_START.read_text()
    for name in STEP_NAMES:
        assert name not in script
    assert "seed_demo_data" in script
