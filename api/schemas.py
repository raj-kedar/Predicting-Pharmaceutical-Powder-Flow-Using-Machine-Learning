"""Request and response models. Input models reject unknown fields, so a typo cannot
silently turn an exact classification into an ML estimate."""
from __future__ import annotations

import datetime as dt
import re
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, field_validator, model_validator

from api.db.models import Role
from api.deps import MAX_INT
from api.security import MAX_PASSWORD, MIN_PASSWORD

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")


def _no_bool(value):
    if isinstance(value, bool):
        raise ValueError("Expected a number, not true/false.")  # noqa: TRY004 - Pydantic needs ValueError
    return value


def _check_email(value: str) -> str:
    value = value.strip().lower()
    if len(value) > 255 or not _EMAIL_RE.match(value):
        raise ValueError("Enter a valid email address.")
    return value


def _check_encodable(value: str) -> str:
    try:
        value.encode("utf-8")
    except UnicodeError as exc:
        raise ValueError("Text contains invalid characters.") from exc
    return value


Number = Annotated[float, BeforeValidator(_no_bool)]
Password = Annotated[str, Field(min_length=MIN_PASSWORD, max_length=MAX_PASSWORD),
                     BeforeValidator(lambda v: _check_encodable(v) if isinstance(v, str) else v)]


class _Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LoginIn(_Input):
    email: str = Field(max_length=320)
    password: str = Field(min_length=1, max_length=MAX_PASSWORD)

    _email = field_validator("email")(_check_email)
    _password = field_validator("password")(_check_encodable)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    full_name: str
    must_change_password: bool = False


class RegisterIn(_Input):
    email: str = Field(max_length=320)
    full_name: str = Field(min_length=2, max_length=255)
    password: Password

    _email = field_validator("email")(_check_email)

    @field_validator("full_name")
    @classmethod
    def _name(cls, value: str) -> str:
        value = " ".join(_check_encodable(value).split())
        if len(value) < 2:
            raise ValueError("Full name is too short.")
        return value


class ChangePasswordIn(_Input):
    current_password: str = Field(min_length=1, max_length=MAX_PASSWORD)
    new_password: Password

    _current = field_validator("current_password")(_check_encodable)


class UserIn(_Input):
    email: str = Field(max_length=320)
    full_name: str = Field(min_length=2, max_length=255)
    password: Password
    role: Role = Role.analyst

    _email = field_validator("email")(_check_email)

    @field_validator("full_name")
    @classmethod
    def _name(cls, value: str) -> str:
        value = " ".join(_check_encodable(value).split())
        if len(value) < 2:
            raise ValueError("Full name is too short.")
        return value


class UserUpdate(_Input):
    full_name: str | None = Field(None, min_length=2, max_length=255)
    role: Role | None = None
    is_active: bool | None = None
    password: Password | None = None

    @field_validator("full_name")
    @classmethod
    def _name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = " ".join(_check_encodable(value).split())
        if len(value) < 2:
            raise ValueError("Full name is too short.")
        return value

    @model_validator(mode="after")
    def _not_empty(self):
        if not self.model_fields_set:
            raise ValueError("Supply at least one field to change.")
        for name in self.model_fields_set:
            if getattr(self, name) is None:
                raise ValueError(f"{name} cannot be null.")
        return self


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    full_name: str
    role: Role
    is_active: bool
    must_change_password: bool = False


class _Measurements(_Input):
    bulk_density: Number = Field(gt=0, le=5, allow_inf_nan=False, description="g/mL")
    tapped_density: Number | None = Field(
        None, gt=0, le=5, allow_inf_nan=False,
        description="g/mL. Supplying this gives an EXACT class.")
    angle_of_repose: Number | None = Field(None, ge=0, le=90, allow_inf_nan=False)
    particle_size_um: Number | None = Field(None, gt=0, le=100_000, allow_inf_nan=False)
    moisture_percent: Number | None = Field(None, ge=0, le=100, allow_inf_nan=False)
    flow_rate_g_s: Number | None = Field(None, ge=0, le=10_000, allow_inf_nan=False)

    @model_validator(mode="after")
    def _tapped_not_below_bulk(self):
        if self.tapped_density is not None and self.tapped_density < self.bulk_density:
            raise ValueError("Tapped density cannot be below bulk density.")
        return self


class ClassifyIn(_Measurements):
    sample_id: int | None = Field(None, ge=1, le=MAX_INT)


class SampleIn(_Measurements):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    material_name: str = Field(min_length=1, max_length=255)
    material_type: str | None = Field(None, max_length=64)
    batch_no: str = Field(min_length=1, max_length=64)
    replicate_no: int = Field(1, ge=1, le=1000)
    sample_weight_g: Number | None = Field(None, gt=0, le=1_000_000, allow_inf_nan=False)
    method_ref: str | None = Field(None, max_length=255)
    notes: str | None = Field(None, max_length=5000)

    @field_validator("material_name")
    @classmethod
    def _material(cls, value: str) -> str:
        return " ".join(_check_encodable(value).split())

    @field_validator("material_type", "batch_no", "method_ref", "notes")
    @classmethod
    def _text(cls, value: str | None) -> str | None:
        return _check_encodable(value) if value is not None else None


class SampleOut(BaseModel):
    id: int
    material_id: int
    material_name: str
    operator_id: int
    batch_no: str
    replicate_no: int
    measured_at: dt.datetime
    sample_weight_g: float | None
    bulk_density: float
    tapped_density: float | None
    angle_of_repose: float | None
    particle_size_um: float | None
    moisture_percent: float | None
    flow_rate_g_s: float | None
    method_ref: str | None
    notes: str | None
    is_voided: bool
    void_reason: str | None


class VoidIn(_Input):
    reason: str = Field(min_length=3, max_length=1000)

    @field_validator("reason")
    @classmethod
    def _reason(cls, value: str) -> str:
        value = _check_encodable(value).strip()
        if len(value) < 3:
            raise ValueError("Give a reason of at least 3 characters.")
        return value


class ReviewIn(_Input):
    comment: str = Field("", max_length=2000)

    _comment = field_validator("comment")(_check_encodable)


class MaterialOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    material_type: str | None
