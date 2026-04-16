from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db.models import Q
from django.utils import timezone

from profiles.models import Event


class Command(BaseCommand):
    help = (
        "One-time cleanup for old past events that look like test/demo data. "
        "Runs in dry-run mode unless --apply is provided."
    )

    DEFAULT_KEYWORDS = [
        "test",
        "dummy",
        "sample",
        "demo",
        "past event",
        "old meetup",
    ]

    def add_arguments(self, parser):
        parser.add_argument(
            "--apply",
            action="store_true",
            help="Actually delete matched events. Without this flag, the command is dry-run only.",
        )
        parser.add_argument(
            "--older-than-days",
            type=int,
            default=30,
            help="Only consider events created at least this many days ago (default: 30).",
        )
        parser.add_argument(
            "--keyword",
            action="append",
            dest="keywords",
            help="Add extra title/description keyword filters (can be repeated).",
        )

    def handle(self, *args, **options):
        now = timezone.now()
        older_than_days = options["older_than_days"]
        cutoff_created_at = now - timedelta(days=older_than_days)

        keywords = list(self.DEFAULT_KEYWORDS)
        if options.get("keywords"):
            keywords.extend(options["keywords"])

        keyword_filter = Q()
        for keyword in keywords:
            keyword_filter |= Q(title__icontains=keyword)
            keyword_filter |= Q(description__icontains=keyword)

        queryset = Event.objects.filter(
            date__lt=now,
            created_at__lt=cutoff_created_at,
        ).filter(keyword_filter).select_related("cio")

        count = queryset.count()

        if count == 0:
            self.stdout.write(
                self.style.SUCCESS("No matching past test/demo events found.")
            )
            return

        self.stdout.write(
            self.style.WARNING(
                f"Matched {count} candidate event(s) created before {cutoff_created_at:%Y-%m-%d}."
            )
        )

        for event in queryset.order_by("date"):
            self.stdout.write(
                f"- ID={event.id} | {event.title} | {event.date:%Y-%m-%d %H:%M} | CIO={event.cio.name}"
            )

        if not options["apply"]:
            self.stdout.write(
                self.style.WARNING(
                    "Dry run only. Re-run with --apply to delete these events."
                )
            )
            return

        deleted_count, _ = queryset.delete()
        self.stdout.write(
            self.style.SUCCESS(f"Deleted {deleted_count} event record(s).")
        )
