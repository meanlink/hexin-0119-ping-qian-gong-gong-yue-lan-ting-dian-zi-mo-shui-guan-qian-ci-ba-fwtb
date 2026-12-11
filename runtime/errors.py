"""Errors a caller can correct at the next request."""


class BusinessError(Exception):
    def __init__(self, message, status=409, *, code="business_rule"):
        super().__init__(message)
        self.status = status
        self.code = code

    def payload(self):
        return {"error": self.code, "detail": str(self)}


class VerificationBlocked(BusinessError):
    """发布被核验单拦下；回滚发布事务后仍须把停发缘由持久化到原单。"""

    def __init__(self, verification, reason):
        super().__init__("Release halted by a late faulty shelf record",
                         409, code="verification_blocked")
        self.verification = verification
        self.reason = reason
