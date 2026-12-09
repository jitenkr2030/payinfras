"""
Permissions app.

Wraps the role-to-permission matrix described in the blueprint (§4 User
roles, §11 Access / Role-based access control). Permission checks are done
against the resolved OrganizationMember role of the caller.
"""
default_app_config = "apps.permissions.apps.PermissionsConfig"
