import os
import shutil
import subprocess
from datetime import datetime, timedelta

from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Backs up the PostgreSQL database and media files, and prunes backups older than BACKUP_RETENTION_DAYS."

    def handle(self, *args, **options):
        settings.BACKUP_ROOT.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        self.stdout.write("Starting backup...")
        db_backup_path = self._backup_database(timestamp)
        media_backup_path = self._backup_media(timestamp)
        self._prune_old_backups()

        self.stdout.write(self.style.SUCCESS(f"Database backup: {db_backup_path}"))
        self.stdout.write(self.style.SUCCESS(f"Media backup: {media_backup_path}"))
        self.stdout.write(self.style.SUCCESS("Backup completed successfully."))

    def _backup_database(self, timestamp):
        db_settings = settings.DATABASES["default"]
        filename = f"db_backup_{timestamp}.sql"
        filepath = settings.BACKUP_ROOT / filename

        env = os.environ.copy()
        env["PGPASSWORD"] = db_settings["PASSWORD"]

        command = [
            "pg_dump",
            "-h", db_settings["HOST"],
            "-p", str(db_settings["PORT"]),
            "-U", db_settings["USER"],
            "-F", "p",  # plain SQL format — human-readable, easy to restore with psql
            "-f", str(filepath),
            db_settings["NAME"],
        ]

        result = subprocess.run(command, env=env, capture_output=True, text=True)

        if result.returncode != 0:
            self.stderr.write(self.style.ERROR(f"pg_dump failed: {result.stderr}"))
            raise RuntimeError("Database backup failed. Is PostgreSQL's bin folder on your PATH?")

        return filepath

    def _backup_media(self, timestamp):
        filename_base = f"media_backup_{timestamp}"
        archive_path = settings.BACKUP_ROOT / filename_base

        if settings.MEDIA_ROOT.exists():
            shutil.make_archive(str(archive_path), "zip", root_dir=settings.MEDIA_ROOT)
            return f"{archive_path}.zip"
        else:
            self.stdout.write(self.style.WARNING("No media folder found — skipping media backup."))
            return None

    def _prune_old_backups(self):
        cutoff = datetime.now() - timedelta(days=settings.BACKUP_RETENTION_DAYS)
        deleted_count = 0

        for backup_file in settings.BACKUP_ROOT.glob("*"):
            if backup_file.is_file():
                file_mtime = datetime.fromtimestamp(backup_file.stat().st_mtime)
                if file_mtime < cutoff:
                    backup_file.unlink()
                    deleted_count += 1

        if deleted_count:
            self.stdout.write(f"Pruned {deleted_count} backup(s) older than {settings.BACKUP_RETENTION_DAYS} days.")