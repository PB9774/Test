class AppError(Exception):
    def __init__(self, status_code: int, code: str, message: str):
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(message)

class UpstreamTimeout(AppError):
    def __init__(self, message="Upstream provider timed out"):
        super().__init__(504, "upstream_timeout", message)

class ProviderFailure(AppError):
    def __init__(self, message="Upstream provider failed"):
        super().__init__(502, "provider_error", message)

class MalformedModelOutput(AppError):
    def __init__(self, message="AI provider returned malformed output"):
        super().__init__(502, "malformed_model_output", message)

class LocalThrottled(AppError):
    def __init__(self, message="Request throttled"):
        super().__init__(429, "rate_limited", message)
