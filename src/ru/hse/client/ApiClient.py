import re
from ipaddress import ip_address
from os import getenv
from os import name as OS_NAME
from pathlib import Path
from shutil import which
from subprocess import DEVNULL, TimeoutExpired, run  # nosec B404

import requests

from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationResponse import OperationResponse

_CONNECT_TIMEOUT = 3.05
_READ_TIMEOUT = 10.0
_PING_TIMEOUT = 3.0
_DNS_LABEL = re.compile(
    r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", re.IGNORECASE | re.ASCII
)


def _ping_target(host: str) -> str | None:
    if "\0" in host:
        return None
    try:
        return str(ip_address(host))
    except ValueError:
        try:
            name = host.encode("idna").decode("ascii")
        except UnicodeError:
            return None
    dns_name = name.removesuffix(".")
    if len(dns_name) <= 253 and all(
        _DNS_LABEL.fullmatch(label) for label in dns_name.split(".")
    ):
        return name
    return None


def _ping_program() -> Path | None:
    if OS_NAME == "nt":
        system_root = getenv("SystemRoot")
        if system_root is None:
            return None
        program = Path(system_root) / "System32" / "PING.EXE"
        return program if program.is_absolute() and program.is_file() else None
    program = which("ping")
    return Path(program).resolve() if program else None


def _ping_once(command: list[str]) -> bool:
    try:
        result = run(  # nosec B603
            command,
            shell=False,
            stdin=DEVNULL,
            stdout=DEVNULL,
            stderr=DEVNULL,
            timeout=_PING_TIMEOUT,
            check=False,
        )
    except (OSError, TimeoutExpired):
        return False
    return result.returncode == 0


class ApiClient(IAccountDataSource, IAuthorizationSource):
    def __init__(self, url: str) -> None:
        self.connection_uri = url

    def _post(self, path: str, data: dict[str, str | int | float]) -> OperationResponse:
        try:
            response = requests.post(
                f"{self.connection_uri}{path}",
                json=data,
                headers={"Content-Type": "application/json"},
                timeout=(_CONNECT_TIMEOUT, _READ_TIMEOUT),
            )
            response.raise_for_status()
            return OperationResponse.from_string(response.text)
        except (requests.ConnectionError, requests.Timeout) as error:
            return OperationResponse(OperationResponse.CONNECTION_ERROR, str(error))
        except (requests.RequestException, ValueError) as error:
            return OperationResponse(OperationResponse.UNDEFINED_ERROR, str(error))

    def withdraw(self, login: str, session: int, balance: float) -> OperationResponse:
        return self._post(
            "/account/withdraw", {"login": login, "session": session, "amount": balance}
        )

    def deposit(
        self,
        login: str,
        session: int,
        balance: float | None = None,
        *,
        amount: float | None = None,
    ) -> OperationResponse:
        """Deposit using the interface's balance or the client's amount keyword."""
        if amount is not None:
            if balance is not None:
                raise TypeError("Specify balance or amount once")
            balance = amount
        if balance is None:
            raise TypeError("Deposit amount is required")
        return self._post(
            "/account/deposit", {"login": login, "session": session, "amount": balance}
        )

    def get_balance(self, login: str, session: int) -> OperationResponse:
        return self._post("/account/balance", {"login": login, "session": session})

    def register(self, login: str, password: str) -> OperationResponse:
        return self._post("/register", {"login": login, "password": password})

    def ping(self, host: str, retry_count: int) -> bool:
        target = _ping_target(host)
        if target is None:
            return False
        executable = _ping_program()
        if executable is None:
            return False
        count_flag = "/n" if OS_NAME == "nt" else "-c"
        command = [str(executable), count_flag, "1", target]
        return any(_ping_once(command) for _ in range(max(1, retry_count)))

    def login(self, login: str, password: str) -> OperationResponse:
        return self._post("/login", {"login": login, "password": password})

    def logout(self, login: str, active_session: int) -> OperationResponse:
        return self._post(
            "/account/logout", {"login": login, "session": active_session}
        )
