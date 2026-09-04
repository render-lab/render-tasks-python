"""Explicit task registration and public task exports."""

from ._app import app
from .apply_labels import apply_labels, apply_labels_impl
from .list_new_issues import list_new_issues, list_new_issues_impl

__all__ = ["app", "apply_labels", "apply_labels_impl", "list_new_issues", "list_new_issues_impl"]
