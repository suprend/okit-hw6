from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse
from ru.hse.client.AccountManager import AccountManager
from ru.hse.client.ApiClient import ApiClient


class Client:
    def __init__(
        self,
        auth_source: IAuthorizationSource | str | None,
        data_source: IAccountDataSource | None,
    ) -> None:
        if isinstance(auth_source, str):
            if data_source is not None:
                raise TypeError("data_source must be None when auth_source is a URL")
            api_client = ApiClient(auth_source)
            auth_source = api_client
            data_source = api_client
        self.account_manager = AccountManager(auth_source, data_source)

    # Для тестов только, не использовать в производственном коде
    def get_account_manager(self) -> AccountManager:
        return self.account_manager

    def register(self, login: str | None, password: str | None) -> Account | None:
        size = len(self.account_manager.get_exceptions())
        account = self.account_manager.register(login, password)
        if account is None:
            self._report_exceptions(
                size,
                (
                    OperationResponse.NULL_ARGUMENT,
                    OperationResponse.ALREADY_INITIATED,
                    OperationResponse.UNDEFINED_ERROR,
                    OperationResponse.CONNECTION_ERROR,
                ),
            )
        return account

    def login(self, login: str | None, password: str | None) -> Account | None:
        size = len(self.account_manager.get_exceptions())
        account = self.account_manager.login(login, password)
        if account is None:
            self._report_exceptions(
                size,
                (
                    OperationResponse.NULL_ARGUMENT,
                    OperationResponse.UNDEFINED_ERROR,
                    OperationResponse.CONNECTION_ERROR,
                    OperationResponse.ALREADY_LOGGED,
                    OperationResponse.NO_USER_INCORRECT_PASSWORD,
                ),
            )
        return account

    def logout(self, account: Account | None) -> bool:
        size = len(self.account_manager.get_exceptions())
        result = self.account_manager.logout(account)
        if not result:
            self._report_exceptions(
                size,
                (
                    OperationResponse.UNDEFINED_ERROR,
                    OperationResponse.NULL_ARGUMENT,
                    OperationResponse.NOT_LOGGED,
                    OperationResponse.INCORRECT_SESSION,
                    OperationResponse.CONNECTION_ERROR,
                ),
            )
        return result

    def _report_exceptions(self, start: int, raised_codes: tuple[int, ...]) -> None:
        for error in self.account_manager.get_exceptions()[start:]:
            if error.response.code in raised_codes:
                raise error
            print(error)

    @staticmethod
    def get_balance(account: Account) -> float:
        return Client._balance_result(account.get_balance())

    @staticmethod
    def withdraw(account: Account, amount: float) -> float:
        return Client._balance_result(account.withdraw(amount))

    @staticmethod
    def deposit(account: Account, amount: float) -> float:
        return Client._balance_result(account.deposit(amount))

    @staticmethod
    def _balance_result(response: OperationResponse) -> float:
        if response.code == OperationResponse.SUCCEED:
            return response.body
        if response.code != OperationResponse.INCORRECT_RESPONSE:
            raise OperationException(response)
        print(response)
        return float("nan")
