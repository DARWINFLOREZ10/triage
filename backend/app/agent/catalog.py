from enum import StrEnum


class Action(StrEnum):
    RESTART_WORKERS = "restart_workers"
    RESTART_SERVICE = "restart_service"
    ROLLBACK_DEPLOY = "rollback_deploy"
    ROTATE_LOGS = "rotate_logs"
    EXPAND_DISK = "expand_disk"


# Cambian código o infraestructura y son difíciles de revertir.
ADMIN_ONLY = {Action.ROLLBACK_DEPLOY, Action.EXPAND_DISK}

DESCRIPTIONS = {
    Action.RESTART_WORKERS: "Reiniciar los workers del servicio",
    Action.RESTART_SERVICE: "Reiniciar el servicio",
    Action.ROLLBACK_DEPLOY: "Volver a la versión anterior",
    Action.ROTATE_LOGS: "Rotar y comprimir registros antiguos",
    Action.EXPAND_DISK: "Ampliar el volumen de disco",
}
