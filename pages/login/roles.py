# User roles
from django.contrib.auth.decorators import user_passes_test

ADMIN = "ADMIN"
ENUMERATOR = "ENUMERATOR"




def has_role(user, role):
    # Check if user is logged in and has the right role
    return user.is_authenticated and user.groups.filter(name=role).exists()




def role_required(role):
    # Only allow users with this role
    return user_passes_test(lambda user: has_role(user, role))