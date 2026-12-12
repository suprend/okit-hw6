"""Static references for external API and javaobj serialization (not executed)."""

from javaobj.v1.beans import JavaClass, JavaObject

from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationResponse import OperationResponse
from ru.hse.client.ApiClient import ApiClient
from ru.hse.client.Client import Client

# Public methods for callers outside the src/ analysis boundary.
IAuthorizationSource.ping
ApiClient.ping
Client.get_account_manager

# Named public response aliases retained for compatibility.
OperationResponse.ACCOUNT_MANAGER_RESPONSE
OperationResponse.NO_USER_INCORRECT_PASSWORD_RESPONSE
OperationResponse.UNDEFINED_ERROR_RESPONSE
OperationResponse.SUCCEED_RESPONSE
OperationResponse.NO_MONEY_RESPONSE
OperationResponse.ENCODING_ERROR_RESPONSE
OperationResponse.ALREADY_INITIATED_RESPONSE
OperationResponse.NULL_ARGUMENT_EXCEPTION

# Fields read by javaobj's marshaller when encoding the wire representation.
JavaClass.serialVersionUID
JavaClass.flags
JavaClass.fields_names
JavaClass.fields_types
JavaObject.classdesc
