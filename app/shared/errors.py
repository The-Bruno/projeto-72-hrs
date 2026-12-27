"""Utilitários compartilhados · errors."""

class DomainError(Exception):

    def __init__(self, status, code, message, data=None):
        self.status, self.code, self.message, self.data = (status, code, message, data)
        super().__init__(message)

def require(condition, status, code, message):
    if not condition:
        raise DomainError(status, code, message)
