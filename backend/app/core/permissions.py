from enum import IntFlag


class Permission(IntFlag):
    """Granular permissions (SPEC section 3.2). Administrators have all of them."""

    READ_ALL = 1
    EDIT_ALL = 2
    EXPORT_CSV = 8


# The other bits of `users.perms` belong to legacy features that are out of scope.
# Plain int: `~` on an IntFlag drops the bits it does not know.
ALL_PERMISSIONS = int(Permission.READ_ALL | Permission.EDIT_ALL | Permission.EXPORT_CSV)
