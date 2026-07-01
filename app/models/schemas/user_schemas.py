"""
Pydantic schemas for user-related requests and responses.
"""
from datetime import datetime
from uuid import UUID
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.utils.validators import validate_plan


VALID_ACCOUNT_STATUSES = {"active", "locked", "suspended", "deleted"}


class UserBase(BaseModel):
    email: str
    tipo_plano: str

    @field_validator("tipo_plano")
    @classmethod
    def validate_tipo_plano(cls, value: str) -> str:
        return validate_plan(value)


class UserCreate(UserBase):
    pass


class UserUpdate(BaseModel):
    tipo_plano: Optional[str] = None

    @field_validator("tipo_plano")
    @classmethod
    def validate_optional_plan(cls, value: Optional[str]) -> Optional[str]:
        return validate_plan(value) if value is not None else value


class UserPlanUpdate(BaseModel):
    novo_plano: str = Field(..., description="New subscription plan")
    entitlement_reference: Optional[str] = Field(
        None,
        min_length=20,
        max_length=256,
        description="Signed billing/provisioning entitlement reference required for premium upgrades",
    )
    change_reason: Optional[str] = Field(None, min_length=6, max_length=300, description="Required reason for manual downgrade")

    @field_validator("novo_plano")
    @classmethod
    def validate_new_plan(cls, value: str) -> str:
        return validate_plan(value)


class UserRoleUpdate(BaseModel):
    role_id: UUID = Field(..., description="New role ID")


class UserStatusUpdate(BaseModel):
    account_status: str = Field(..., description="active, locked, suspended or deleted")
    reason: Optional[str] = Field(None, min_length=10, max_length=300)

    @field_validator("account_status")
    @classmethod
    def validate_status(cls, value: str) -> str:
        if value not in VALID_ACCOUNT_STATUSES:
            raise ValueError("Invalid account status")
        return value

    @model_validator(mode="after")
    def validate_reason(self):
        if not (self.reason and self.reason.strip()):
            raise ValueError("Account status changes require an explicit reason")
        return self


class UserResponse(UserBase):
    id: UUID
    criado_em: datetime
    atualizado_em: datetime
    account_status: str
    plan_expires_at: Optional[datetime] = None
    effective_plan: str
    plan_status: str
    mfa_enabled: bool = False

    model_config = ConfigDict(from_attributes=True)
