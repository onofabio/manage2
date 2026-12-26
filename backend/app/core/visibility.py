from sqlalchemy import ColumnElement, func

from app.core.permissions import Permission
from app.models.customer import Customer
from app.models.user import User


def assigned_to(username: str) -> ColumnElement[bool]:
    """True when `username` is among the comma-separated assigned users of a company."""
    return (
        func.find_in_set(username, func.replace(func.coalesce(Customer.assigned_user, ""), " ", ""))
        > 0
    )


def company_visibility(user: User) -> ColumnElement[bool] | None:
    """FR-AUTH-01: without READ_ALL a user only sees the companies assigned to them.

    Returns the condition to add to the query, or None when the user sees everything.
    """
    if user.has_permission(Permission.READ_ALL):
        return None
    return assigned_to(user.username)


def can_view_company(user: User, company: Customer) -> bool:
    """FR-AUTH-01 for a single company."""
    return user.has_permission(Permission.READ_ALL) or user.username in company.assigned_users


def can_edit_company(user: User, company: Customer) -> bool:
    """FR-AUTH-02: admin, EDIT_ALL, or among the assigned users."""
    return user.has_permission(Permission.EDIT_ALL) or user.username in company.assigned_users


def _may_delete(user: User) -> bool:
    return user.is_administrator or user.is_superadmin or not user.only_admin_can_delete


def can_delete_company_records(user: User, company: Customer) -> bool:
    """FR-AUTH-03: edit rights, and admin rights when "only admin can delete" is on."""
    return can_edit_company(user, company) and _may_delete(user)


def can_view_contact(user: User, company: Customer | None) -> bool:
    """FR-AUTH-01: a contact follows its company; without one it needs READ_ALL."""
    if company is None:
        return user.has_permission(Permission.READ_ALL)
    return can_view_company(user, company)


def can_edit_contact(user: User, company: Customer | None) -> bool:
    """FR-AUTH-02: a contact follows its company; without one it needs EDIT_ALL."""
    if company is None:
        return user.has_permission(Permission.EDIT_ALL)
    return can_edit_company(user, company)


def can_delete_contact(user: User, company: Customer | None) -> bool:
    """FR-AUTH-03, same rule as the records of a company."""
    return can_edit_contact(user, company) and _may_delete(user)
