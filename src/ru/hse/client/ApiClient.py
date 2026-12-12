import socket
from urllib.parse import urlsplit

import requests

from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationResponse import OperationResponse

_CONNECT_TIMEOUT = 3.05
_READ_TIMEOUT = 10.0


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
        """Check TCP reachability on the API port, with at least one attempt."""
        try:
            url = urlsplit(self.connection_uri)
            port = url.port or (443 if url.scheme == "https" else 80)
        except ValueError:
            return False
        for _ in range(max(1, retry_count)):
            try:
                with socket.create_connection((host, port), timeout=_CONNECT_TIMEOUT):
                    return True
            except OSError:
                continue
        return False

    def login(self, login: str, password: str) -> OperationResponse:
        return self._post("/login", {"login": login, "password": password})

    def logout(self, login: str, active_session: int) -> OperationResponse:
        return self._post(
            "/account/logout", {"login": login, "session": active_session}
        )
