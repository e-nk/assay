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
