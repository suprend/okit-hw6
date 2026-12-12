import base64
import struct
from typing import Any, ClassVar

from javaobj.constants import ClassDescFlags
from javaobj.v1.beans import JavaClass, JavaObject, JavaString
from javaobj.v1.core import dumps, loads


def _java_class(
    name: str,
    serial_version_uid: int,
    field_type: str = "",
    superclass: JavaClass | None = None,
) -> JavaClass:
    descriptor = JavaClass()
    descriptor.name = f"java.lang.{name}"
    descriptor.serialVersionUID = serial_version_uid
    descriptor.flags = ClassDescFlags.SC_SERIALIZABLE
    descriptor.superclass = superclass
    if field_type:
        descriptor.fields_names = ["value"]
        descriptor.fields_types = [JavaString(field_type)]
    return descriptor


# ObjectOutputStream class descriptors for session numbers and balance values.
_JAVA_NUMBER = _java_class("Number", -8742448824652078965)
_JAVA_BOXED_TYPES = {
    bool: _java_class("Boolean", -3665804199014368530, "Z"),
    int: _java_class("Long", 4290774380558885855, "J", _JAVA_NUMBER),
    float: _java_class("Double", -9172774392245257468, "D", _JAVA_NUMBER),
}


class _JavaBoxedValue(JavaObject):
    def __init__(self, descriptor: JavaClass, value: bool | int | float) -> None:
        super().__init__()
        self.classdesc = descriptor
        self.value = value


class OperationResponse:
    SUCCEED = 0
    ALREADY_LOGGED = 1
    NOT_LOGGED = 2
    NO_USER_INCORRECT_PASSWORD = 3
    INCORRECT_RESPONSE = 4
    UNDEFINED_ERROR = 5
    INCORRECT_SESSION = 6
    NO_MONEY = 7
    ENCODING_ERROR = 8
    ALREADY_INITIATED = 9
    NULL_ARGUMENT = 10
    CONNECTION_ERROR = 11

    ACCOUNT_MANAGER_RESPONSE: ClassVar["OperationResponse"]
    NO_USER_INCORRECT_PASSWORD_RESPONSE: ClassVar["OperationResponse"]
    UNDEFINED_ERROR_RESPONSE: ClassVar["OperationResponse"]
    NOT_LOGGED_RESPONSE: ClassVar["OperationResponse"]
    INCORRECT_SESSION_RESPONSE: ClassVar["OperationResponse"]
    SUCCEED_RESPONSE: ClassVar["OperationResponse"]
    NO_MONEY_RESPONSE: ClassVar["OperationResponse"]
    ENCODING_ERROR_RESPONSE: ClassVar["OperationResponse"]
    ALREADY_INITIATED_RESPONSE: ClassVar["OperationResponse"]
    NULL_ARGUMENT_EXCEPTION: ClassVar["OperationResponse"]
    CONNECTION_ERROR_RESPONSE: ClassVar["OperationResponse"]

    def __init__(self, code: int, body: Any = None) -> None:
        self.code = code
        self.body = body

    def to_result_string(self) -> str:
        if self.body is None:
            return str(self.code)
        if isinstance(self.body, OperationResponse):
            return f"{self.code}|3|{self.body.to_result_string()}"
        if isinstance(self.body, str):
            return f"{self.code}|1|{self.body}"
        return f"{self.code}|2|{self._response_to_string(self.body)}"

    @classmethod
    def from_string(cls, string: str) -> "OperationResponse":
        code_text, separator, body_text = string.partition("|")
        try:
            code = int(code_text)
            if code < 0:
                return cls(cls.UNDEFINED_ERROR, string)
            if not separator:
                return cls(code)
            mode, separator, payload = body_text.partition("|")
            if separator:
                match int(mode):
                    case 1:
                        return cls(code, payload)
                    case 2:
                        return cls(code, cls._response_from_string(payload))
                    case 3:
                        return cls(code, cls.from_string(payload))
        except (ValueError, RuntimeError):
            return cls(cls.UNDEFINED_ERROR, string)
        return cls(cls.UNDEFINED_ERROR, string)

    @classmethod
    def code_to_error_message(cls, code: int) -> str:
        messages = {
            cls.SUCCEED: "SUCCEED",
            cls.ALREADY_LOGGED: "ALREADY LOGGED OR REGISTERED",
            cls.NOT_LOGGED: "NOT LOGGED",
            cls.NO_USER_INCORRECT_PASSWORD: "INCORRECT PASSWORD OR NO SUCH USER",
            cls.INCORRECT_RESPONSE: "INCORRECT RESPONCE",
            cls.UNDEFINED_ERROR: "UNDEFINED ERROR",
            cls.INCORRECT_SESSION: "INCORRECT SESSION NUMBER",
            cls.NO_MONEY: "NOT ENOUGH MONEYS ON BALANCE",
            cls.ENCODING_ERROR: "ENCODING CANNOT BE MADE",
            cls.ALREADY_INITIATED: "ACCOUNT WAS ALREADY INITIATED",
            cls.NULL_ARGUMENT: "Null argument is prohibited",
            cls.CONNECTION_ERROR: "No connection to server",
        }
        return messages.get(code, f"CODE_{code}")

    def __str__(self) -> str:
        message = self.code_to_error_message(self.code)
        if self.body is None:
            return message
        return f"{message}[{self.body}]"

    @staticmethod
    def _response_to_string(obj: Any) -> str:
        descriptor = _JAVA_BOXED_TYPES.get(type(obj))
        if descriptor is None:
            raise RuntimeError(f"Unsupported Java response body: {type(obj).__name__}")
        boxed = _JavaBoxedValue(descriptor, obj)
        try:
            return base64.b64encode(dumps(boxed)).decode("ascii")
        except (struct.error, OverflowError) as error:
            raise RuntimeError(f"Serialization error: {error}") from error

    @staticmethod
    def _response_from_string(string: str) -> Any:
        try:
            data = base64.b64decode(string, validate=True)
            return loads(data).value
        except Exception as error:
            raise RuntimeError(f"Deserialization error: {error}") from error


OperationResponse.ACCOUNT_MANAGER_RESPONSE = OperationResponse(
    OperationResponse.ALREADY_LOGGED
)
OperationResponse.NO_USER_INCORRECT_PASSWORD_RESPONSE = OperationResponse(
    OperationResponse.NO_USER_INCORRECT_PASSWORD
)
OperationResponse.UNDEFINED_ERROR_RESPONSE = OperationResponse(
    OperationResponse.UNDEFINED_ERROR
)
OperationResponse.NOT_LOGGED_RESPONSE = OperationResponse(OperationResponse.NOT_LOGGED)
OperationResponse.INCORRECT_SESSION_RESPONSE = OperationResponse(
    OperationResponse.INCORRECT_SESSION
)
OperationResponse.SUCCEED_RESPONSE = OperationResponse(OperationResponse.SUCCEED)
OperationResponse.NO_MONEY_RESPONSE = OperationResponse(OperationResponse.NO_MONEY)
OperationResponse.ENCODING_ERROR_RESPONSE = OperationResponse(
    OperationResponse.ENCODING_ERROR
)
OperationResponse.ALREADY_INITIATED_RESPONSE = OperationResponse(
    OperationResponse.ALREADY_INITIATED
)
OperationResponse.NULL_ARGUMENT_EXCEPTION = OperationResponse(
    OperationResponse.NULL_ARGUMENT
)
OperationResponse.CONNECTION_ERROR_RESPONSE = OperationResponse(
    OperationResponse.CONNECTION_ERROR
)
