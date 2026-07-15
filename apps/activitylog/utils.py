from .models import ActivityLog


def log_activity(actor, action, description, target_object=None):
    """
    Convenience function for any view to record an audit-worthy action.

    Usage:
        log_activity(
            actor=request.user,
            action=ActivityLog.Action.ROLE_CHANGE,
            description=f"Changed {employee.username}'s role to {new_role}",
            target_object=employee,
        )
    """
    log_entry = ActivityLog(actor=actor, action=action, description=description)
    if target_object is not None:
        log_entry.target_object = target_object
    log_entry.save()
    return log_entry