from enum import StrEnum


class Action(StrEnum):
    RESTART_WORKERS = "restart_workers"
    RESTART_SERVICE = "restart_service"
    ROLLBACK_DEPLOY = "rollback_deploy"
    ROTATE_LOGS = "rotate_logs"
    EXPAND_DISK = "expand_disk"


# They change code or infrastructure and are hard to undo.
ADMIN_ONLY = {Action.ROLLBACK_DEPLOY, Action.EXPAND_DISK}

DESCRIPTIONS = {
    Action.RESTART_WORKERS: "Restart the service workers",
    Action.RESTART_SERVICE: "Restart the service",
    Action.ROLLBACK_DEPLOY: "Roll back to the previous version",
    Action.ROTATE_LOGS: "Rotate and compress old logs",
    Action.EXPAND_DISK: "Expand the disk volume",
}
