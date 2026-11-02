"""Public, stable error codes shared by acquisition, jobs and API responses."""
class WrappedError(Exception):
    def __init__(self, message, code='INTERNAL_ERROR'):
        super().__init__(message)
        self.code = code

    def as_dict(self):
        return {'code': self.code, 'message': str(self)}


class ScrapeError(WrappedError):
    def __init__(self, message, code='LETTERBOXD_CHANGED'):
        super().__init__(message, code)


def error_payload(code, message):
    return {'code': code, 'message': message}
