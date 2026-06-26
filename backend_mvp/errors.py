from __future__ import annotations


class ApiError(Exception):
    def __init__(self, status: str, code: str, message: str, detail: str):
        super().__init__(detail)
        self.status = status
        self.code = code
        self.message = message
        self.detail = detail
