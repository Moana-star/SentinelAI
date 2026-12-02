from __future__ import annotations

import time
from uuid import UUID

from django.core.management.base import BaseCommand, CommandError

from api.detection_worker import (
    claim_next_run,
    fail_detection_run,
    process_detection_run,
)


class Command(BaseCommand):
    help = (
        "Process queued SentinelAI research runs outside HTTP requests. "
        "Run this command from a worker process after installing ml[explain]."
    )

    def add_arguments(self, parser):
        parser.add_argument("--run-id", help="Process only this queued run UUID.")
        parser.add_argument(
            "--max-runs", type=int, default=1,
            help="Maximum queued runs to claim in one-shot mode (1-100); ignored with --watch.",
        )
        parser.add_argument(
            "--poll-interval", type=float, default=5.0,
            help="Seconds to wait between empty queue checks when --watch is enabled.",
        )
        parser.add_argument(
            "--watch", action="store_true",
            help="Keep polling after the queue becomes empty.",
        )

    def handle(self, *args, **options):
        run_id = options["run_id"]
        if run_id:
            try:
                UUID(run_id)
            except ValueError as exc:
                raise CommandError("--run-id must be a valid UUID.") from exc
        max_runs = options["max_runs"]
        poll_interval = options["poll_interval"]
        if not 1 <= max_runs <= 100:
            raise CommandError("--max-runs must be between 1 and 100.")
        if poll_interval < 0.5:
            raise CommandError("--poll-interval must be at least 0.5 seconds.")

        processed = 0
        failures = 0
        while options["watch"] or processed < max_runs:
            run = claim_next_run(run_id=run_id)
            if run is None:
                if options["watch"] and not run_id:
                    time.sleep(poll_interval)
                    continue
                break

            self.stdout.write(f"Processing run {run.pk} for dataset {run.dataset.name}…")
            try:
                result = process_detection_run(run)
            except Exception as error:
                fail_detection_run(run, error)
                failures += 1
                self.stderr.write(
                    self.style.ERROR(
                        f"Run {run.pk} failed ({type(error).__name__}): {str(error)[:300]}"
                    )
                )
            else:
                self.stdout.write(self.style.SUCCESS(
                    f"Run {result['run_id']} completed: "
                    f"{result['rows_processed']} held-out rows evaluated; "
                    f"{result['alerts_created']} explainable alerts stored."
                ))
            processed += 1
            if run_id:
                break

        if processed == 0:
            self.stdout.write("No queued SentinelAI runs were available.")
        else:
            self.stdout.write(f"Worker finished after processing {processed} run(s).")
        if failures:
            raise CommandError(f"{failures} detection run(s) failed. Review their persisted worker error summaries.")
