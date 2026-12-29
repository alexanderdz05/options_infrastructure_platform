class FQEError(Exception):
    """
    Raised when the FQE API returns a non-200 response.
    Carries the HTTP status code and message so researchers can catch and handle API errors cleanly
    """

    def __init__(self, status_code: int, message: str) -> None:
        self.status_code = status_code
        self.message = message
        super().__init__(f"FQE API error {status_code}: {message}")