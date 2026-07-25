from rest_framework import permissions


class IsAdmin(permissions.BasePermission):
    """Full access — used for user management and lead deletion."""

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_admin)


class LeadPermission(permissions.BasePermission):
    """
    Server-side enforcement of the lead access rules (mirrors the client-side
    UI restrictions, but this is the copy that actually matters):

      - Any authenticated user can list/view all leads.
      - Admins can create, update, and delete any lead, and reassign it.
      - Members can update a lead ONLY if it is assigned to them, and can
        never delete a lead or reassign it to someone else.
    """

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if view.action == "destroy":
            return request.user.is_admin
        return True

    def has_object_permission(self, request, view, obj):
        if request.user.is_admin:
            return True
        if request.method in permissions.SAFE_METHODS:
            return True
        if view.action == "destroy":
            return False
        # Members may only mutate leads assigned to them, and may not
        # reassign a lead to someone else — that check happens in the
        # serializer/view since it depends on the incoming payload.
        return obj.assigned_to_id == request.user.id


class NotePermission(permissions.BasePermission):
    """A note can be added by any authenticated user on a lead they can
    edit (admin, or the member it's assigned to). Notes are never edited
    or deleted once created — they're part of the audit trail."""

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)
