from rest_framework.permissions import BasePermission

def get_role(user):
    profile = getattr(user, 'userprofile', None)
    return profile.role if profile else None

class IsOwner(BasePermission):
    message = "Only gym owners can access this."
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated
                    and get_role(request.user) == 'OWNER')


class IsMember(BasePermission):    
    message = "Only members (role USER) can access this."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated
                    and get_role(request.user) == 'USER')


class IsObjectOwner(BasePermission):    
    message = "This object does not belong to you."

    def has_object_permission(self, request, view, obj):
        return obj.user == request.user
