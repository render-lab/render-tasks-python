"""Explicit task registration and public task exports."""

from ._app import app
from .apply_labels import apply_labels, apply_labels_impl
from .list_new_issues import list_new_issues, list_new_issues_impl

__all__ = ["app", "apply_labels", "apply_labels_impl", "list_new_issues", "list_new_issues_impl"]

from .comment_on_issue import comment_on_issue, comment_on_issue_impl
from .commit_file import commit_file, commit_file_impl
from .commit_files import commit_files, commit_files_impl
from .create_branch import create_branch, create_branch_impl
from .create_issue import create_issue, create_issue_impl
from .delete_branch import delete_branch, delete_branch_impl
from .delete_repository import delete_repository, delete_repository_impl
from .dispatch_workflow import dispatch_workflow, dispatch_workflow_impl
from .ensure_organization_repository import (
    ensure_organization_repository,
    ensure_organization_repository_impl,
)
from .get_branch import get_branch, get_branch_impl
from .get_file_contents import get_file_contents, get_file_contents_impl
from .get_issue import get_issue, get_issue_impl
from .get_pr import get_pr, get_pr_impl
from .get_repository import get_repository, get_repository_impl
from .list_organization_repositories import (
    list_organization_repositories,
    list_organization_repositories_impl,
)
from .list_prs import list_prs, list_prs_impl
from .list_tree import list_tree, list_tree_impl
from .merge_when_green import merge_when_green, merge_when_green_impl
from .open_pr import open_pr, open_pr_impl
from .review_pr import review_pr, review_pr_impl
from .search_code import search_code, search_code_impl
from .search_repositories import search_repositories, search_repositories_impl
from .update_issue import update_issue, update_issue_impl
from .update_repository import update_repository, update_repository_impl

__all__ += [
    "comment_on_issue",
    "comment_on_issue_impl",
    "commit_file",
    "commit_file_impl",
    "commit_files",
    "commit_files_impl",
    "create_branch",
    "create_branch_impl",
    "create_issue",
    "create_issue_impl",
    "delete_branch",
    "delete_branch_impl",
    "delete_repository",
    "delete_repository_impl",
    "dispatch_workflow",
    "dispatch_workflow_impl",
    "ensure_organization_repository",
    "ensure_organization_repository_impl",
    "get_branch",
    "get_branch_impl",
    "get_file_contents",
    "get_file_contents_impl",
    "get_issue",
    "get_issue_impl",
    "get_pr",
    "get_pr_impl",
    "get_repository",
    "get_repository_impl",
    "list_organization_repositories",
    "list_organization_repositories_impl",
    "list_prs",
    "list_prs_impl",
    "list_tree",
    "list_tree_impl",
    "merge_when_green",
    "merge_when_green_impl",
    "open_pr",
    "open_pr_impl",
    "review_pr",
    "review_pr_impl",
    "search_code",
    "search_code_impl",
    "search_repositories",
    "search_repositories_impl",
    "update_issue",
    "update_issue_impl",
    "update_repository",
    "update_repository_impl",
]
