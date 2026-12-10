class NotFound(Exception):
    """The thing asked for doesn't exist. Maps to 404."""


class Conflict(Exception):
    """The request is valid but clashes with current state. Maps to 409."""


class RoleNotFound(NotFound):
    pass


class InvalidRoleState(Conflict):
    pass


class CandidateNotFound(NotFound):
    pass


class NoApprovedRubric(Conflict):
    pass


class ScreeningInProgress(Conflict):
    pass


class ScreeningNotFound(NotFound):
    pass


class Unauthorized(Exception):
    """No valid credentials. Maps to 401."""


class InvalidInvite(Unauthorized):
    pass


class InterviewNotFound(NotFound):
    pass


class InterviewClosed(Conflict):
    pass


class NoPendingQuestion(Conflict):
    pass


class ScoreNotFound(NotFound):
    pass


class NoScreeningYet(Conflict):
    pass


class ReportNotFound(NotFound):
    pass


class Forbidden(Exception):
    """Signed in, but not allowed. Maps to 403."""


class ExampleCVNotFound(NotFound):
    pass


class ExampleCVInProgress(Conflict):
    pass
