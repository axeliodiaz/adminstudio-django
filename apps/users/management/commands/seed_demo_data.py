"""Run the demo and FAQ seeds that used to run on every container start.

``scripts/render_start.sh`` used to launch these commands in the background on
every deploy. On the free Render plan the container spins down after ~15
minutes without traffic, so each cold start repeated the whole set and the API
answered 429s or timed out while it ran. They now run on demand (STU-488).

Every step is a management command documented as idempotent: nothing here
deletes or rewrites existing rows, so running it against an already seeded
database only fills what is missing.
"""

from __future__ import annotations

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError

STEPS = (
    ("seed_communications_faq", "FAQ: Comunicaciones"),
    ("seed_branding_faq", "FAQ: Marca"),
    ("seed_people_inventory_faq", "FAQ: People and inventory"),
    ("seed_reports_faq", "FAQ: Reports"),
    ("seed_demo_catalog", "Demo catalog: studios, users, plans, promos"),
    ("seed_coach_demo", "Demo coach calendars, rosters and playlists"),
    ("seed_dashboard_demo", "Demo dashboard history"),
)

STEP_NAMES = tuple(name for name, _ in STEPS)


class Command(BaseCommand):
    help = (
        "Run the demo and FAQ seeds on demand. They no longer run at container "
        "start; see scripts/render_start.sh."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--only",
            nargs="+",
            choices=STEP_NAMES,
            metavar="STEP",
            help="Run only these steps, in the order given on the command line.",
        )
        parser.add_argument(
            "--keep-going",
            action="store_true",
            help="Continue with the next step when one fails, then exit non-zero.",
        )

    def handle(self, *args, **options):
        only = options.get("only") or []
        steps = [(name, label) for name, label in STEPS if not only or name in only]
        if only:
            order = {name: index for index, name in enumerate(only)}
            steps.sort(key=lambda step: order[step[0]])

        failed = []

        for name, label in steps:
            self.stdout.write(f"{label} ({name})...")
            try:
                call_command(name, stdout=self.stdout, stderr=self.stderr)
            except Exception as error:  # noqa: BLE001 - reported below
                if not options["keep_going"]:
                    raise CommandError(f"{name} failed: {error}") from error
                failed.append(name)
                self.stderr.write(self.style.ERROR(f"{name} failed: {error}"))

        if failed:
            raise CommandError("Failed steps: " + ", ".join(failed))

        self.stdout.write(self.style.SUCCESS(f"Done: {len(steps)} step(s)."))
