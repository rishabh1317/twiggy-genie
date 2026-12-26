from datetime import datetime

from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    ConfigDict,
    field_validator
)

from backend.enums import Diet, Allergen, City


class UserRegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    city: City
    address: str | None = Field(default=None, max_length=500)

    diet: Diet = Diet.NONVEG

    allergens: list[Allergen] = Field(default_factory=list)

    budget: int = Field(default=500, ge=1)

    model_config = ConfigDict(extra="forbid")

    @field_validator("name", mode="before")
    @classmethod
    def clean_name(cls, value):
        if isinstance(value, str):
            return value.strip()
        return value


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    model_config = ConfigDict(extra="forbid")


class UserResponse(BaseModel):
    id: str
    name: str
    email: EmailStr
    city: City
    address: str | None
    diet: Diet
    allergens: list[Allergen]
    budget: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserUpdateRequest(BaseModel):
    city: City | None = None
    address: str | None = Field(default=None, max_length=500)
    diet: Diet | None = None
    allergens: list[Allergen] | None = None
    budget: int | None = Field(default=None, ge=1)

    model_config = ConfigDict(extra="forbid")


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class EvalTokenRequest(BaseModel):
    diet: Diet
    allergens: list[Allergen] = Field(default_factory=list)
    city: City
    budget: int = Field(default=500, ge=1)

    model_config = ConfigDict(extra="forbid")


class EvalTokenResponse(BaseModel):
    token: str
