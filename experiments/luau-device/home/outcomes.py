"""Outcomes shared by the bridge CLI and imported authors."""


class ClarificationNeeded(Exception):
    """The request needs an explicit card name before an edit can be offered."""
