import subprocess
import sys
from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404
from django.shortcuts import redirect, render

from apps.accounts.constants import SUPER_ADMIN_ONLY
from apps.accounts.decorators import role_required
from apps.activitylog.models import ActivityLog
from apps.activitylog.utils import log_activity


from datetime import datetime


@login_required
@role_required(*SUPER_ADMIN_ONLY)
def backup_list(request):
    settings.BACKUP_ROOT.mkdir(parents=True, exist_ok=True)
    backups = sorted(settings.BACKUP_ROOT.glob("*"), key=lambda f: f.stat().st_mtime, reverse=True)

    backup_info = [
        {
            "name": f.name,
            "size_mb": round(f.stat().st_size / (1024 * 1024), 2),
            "modified": datetime.fromtimestamp(f.stat().st_mtime),
        }
        for f in backups if f.is_file()
    ]

    return render(request, "backup/backup_list.html", {"backups": backup_info})


@login_required
@role_required(*SUPER_ADMIN_ONLY)
def trigger_backup(request):
    if request.method == "POST":
        result = subprocess.run(
            [sys.executable, "manage.py", "backup_workspace"],
            cwd=str(settings.BASE_DIR),
            capture_output=True,
            text=True,
        )

        if result.returncode == 0:
            log_activity(actor=request.user, action=ActivityLog.Action.CREATE, description="Triggered manual backup")
            messages.success(request, "Backup completed successfully.")
        else:
            messages.error(request, f"Backup failed: {result.stderr[:300]}")

    return redirect("backup_list")


@login_required
@role_required(*SUPER_ADMIN_ONLY)
def download_backup(request, filename):
    # Basic filename safety check — prevent path traversal (e.g. "../../etc/passwd")
    safe_path = (settings.BACKUP_ROOT / filename).resolve()
    if not str(safe_path).startswith(str(settings.BACKUP_ROOT.resolve())) or not safe_path.exists():
        raise Http404("Backup not found.")

    return FileResponse(safe_path.open("rb"), as_attachment=True, filename=filename)