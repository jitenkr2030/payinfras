"""User model + role definitions for PayInfras.

Roles follow §4 User roles of the blueprint:
- platform_admin      Platform Super Admin
- merchant_owner       Merchant Owner
- finance_manager      Finance Manager
- developer            Developer
- operations_manager   Operations Manager
- auditor              Auditor / Read-only User
"""
from __future__ import annotations

import uuid

from django.contrib.auth.models import AbstractUser
from django.db import models


class UserRole(models.TextChoices):
    PLATFORM_ADMIN = "platform_admin", "Platform Super Admin"
    MERCHANT_OWNER = "merchant_owner", "Merchant Owner"
    FINANCE_MANAGER = "finance_manager", "Finance Manager"
    DEVELOPER = "developer", "Developer"
    OPERATIONS_MANAGER = "operations_manager", "Operations Manager"
    AUDITOR = "auditor", "Auditor / Read-only"


READ_ONLY_ROLES = {UserRole.AUDITOR}


class User(AbstractUser):
    """PayInfras user account.

    A user can belong to one or more organizations through OrganizationMember.
    Their role on a specific merchant / organization is resolved at request
    time, not stored on the user row itself, so the same person can be a
    Developer in one org and a Finance Manager in another.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=200, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    mfa_enabled = models.BooleanField(default=False)
    mfa_secret = models.CharField(max_length=64, blank=True)
    is_platform_admin = models.BooleanField(default=False)
    last_active_at = models.DateTimeField(null=True, blank=True)

    # Allow login by email rather than username.
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    class Meta:
        db_table = "users"
        ordering = ["-date_joined"]

    def __str__(self) -> str:
        return self.email
