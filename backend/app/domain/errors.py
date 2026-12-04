class TVError(Exception):
    code = "tv_error"
    default_message = "Erro ao falar com a TV"

    def __init__(self, message: str | None = None) -> None:
        super().__init__(message or self.default_message)


class TVOfflineError(TVError):
    code = "tv_offline"
    default_message = "A TV está desligada ou fora da rede"


class TVPairingRequiredError(TVError):
    code = "pairing_required"
    default_message = "A TV precisa ser pareada de novo"


class TVCommandError(TVError):
    code = "command_failed"
    default_message = "A TV não executou o comando"
