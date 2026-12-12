from __future__ import annotations

import base64
from typing import Any, ClassVar

from javaobj import JavaClass, JavaObject, JavaString, dumps, loads


class _JavaNumber(JavaObject):
    value: int | float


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

    NOT_LOGGED_RESPONSE: ClassVar[OperationResponse]
    INCORRECT_SESSION_RESPONSE: ClassVar[OperationResponse]
    CONNECTION_ERROR_RESPONSE: ClassVar[OperationResponse]

    def __init__(self, code: int, body: Any = None):
        self.code = code
        self.body = body

    def to_result_string(self) -> str:
        sb = str(self.code)
        if self.body is not None:
            if isinstance(self.body, OperationResponse):
                sb += "|3|" + self.body.to_result_string()
            elif isinstance(self.body, str):
                sb += "|1|" + self.body
            else:
                sb += "|2|" + self._response_to_string(self.body)
        return sb

    @classmethod
    def from_string(cls, string: str) -> "OperationResponse":
        code_text, separator, body = string.partition("|")
        try:
            code = int(code_text)
            if separator:
                return cls._parse_body(code, body)
            if code >= 0:
                return cls(code)
        except (ValueError, RuntimeError):
            return cls(cls.UNDEFINED_ERROR, body if separator else string)
        return cls(cls.UNDEFINED_ERROR, string)

    @classmethod
    def _parse_body(cls, code: int, body: str) -> OperationResponse:
        mode, _, payload = body.partition("|")
        if mode == "1":
            return cls(code, payload)
        if mode == "2":
            return cls(code, cls._response_from_string(payload))
        if mode == "3":
            return cls(code, cls.from_string(payload))
        return cls(cls.UNDEFINED_ERROR, body)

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
        sb = self.code_to_error_message(self.code)
        if self.body is not None:
            sb += f"[{str(self.body)}]"
        return sb

    @staticmethod
    def _response_to_string(obj: int | float) -> str:
        number = JavaClass()
        number.name = "java.lang.Number"
        number.serialVersionUID = -8742448824652078965
        number.flags = 2
        descriptor = JavaClass()
        descriptor.superclass = number
        descriptor.flags = 2
        descriptor.fields_names = ["value"]
        if isinstance(obj, int):
            descriptor.name = "java.lang.Long"
            descriptor.serialVersionUID = 4290774380558885855
            descriptor.fields_types = [JavaString("J")]
        elif isinstance(obj, float):
            descriptor.name = "java.lang.Double"
            descriptor.serialVersionUID = -9172774392245257468
            descriptor.fields_types = [JavaString("D")]
        else:
            raise RuntimeError("Unsupported response body")
        value = _JavaNumber()
        value.classdesc = descriptor
        value.value = obj
        return base64.b64encode(dumps(value)).decode("ascii")

    @staticmethod
    def _response_from_string(string: str) -> int | float:
        try:
            return loads(base64.b64decode(string, validate=True)).value
        except Exception as error:
            raise RuntimeError("Invalid Java response") from error


OperationResponse.NOT_LOGGED_RESPONSE = OperationResponse(OperationResponse.NOT_LOGGED)
OperationResponse.INCORRECT_SESSION_RESPONSE = OperationResponse(
    OperationResponse.INCORRECT_SESSION
)
OperationResponse.CONNECTION_ERROR_RESPONSE = OperationResponse(
    OperationResponse.CONNECTION_ERROR
)
