"""Teams app: sub-teams within an organization.

Note: organization-wide roles live in apps.organizations.OrganizationMember.
This app models *teams* (sub-groups) within an organization, e.g. the
"Payment Ops" team or the "Checkout" team, and team membership.
"""
default_app_config = "apps.teams.apps.TeamsConfig"
