from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class AdminAccounts(BaseModel):
    email: str
    password_hash: str
    last_login_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None


class ReadAdminAccounts(BaseModel):
    email: str
    password_hash: str
    last_login_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class DailyAnalytics(BaseModel):
    report_date_dt: Any
    signup_count: int
    referral_count: int
    created_at_dt: Optional[Any]=None


class ReadDailyAnalytics(BaseModel):
    report_date_dt: Any
    signup_count: int
    referral_count: int
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class ReferralEvents(BaseModel):
    referrer_id: Optional[Union[int, float]]=None
    referred_registrant_id: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None


class ReadReferralEvents(BaseModel):
    referrer_id: Optional[Union[int, float]]=None
    referred_registrant_id: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Registrants(BaseModel):
    email: str
    referral_code: str
    referred_by_id: Optional[Union[int, float]]=None
    referral_count: int
    queue_position: Optional[Union[int, float]]=None
    confirmed_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadRegistrants(BaseModel):
    email: str
    referral_code: str
    referred_by_id: Optional[Union[int, float]]=None
    referral_count: int
    queue_position: Optional[Union[int, float]]=None
    confirmed_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostDailyAnalytics(BaseModel):
    report_date_dt: str = Field(..., max_length=100)
    signup_count: Union[int, float] = Field(...)
    referral_count: Union[int, float] = Field(...)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostAdminAccounts(BaseModel):
    email: str = Field(..., max_length=255)
    password_hash: str = Field(..., max_length=255)
    last_login_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutDailyAnalyticsId(BaseModel):
    id: str = Field(..., max_length=100)
    report_date_dt: str = Field(..., max_length=100)
    signup_count: Union[int, float] = Field(...)
    referral_count: Union[int, float] = Field(...)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostReferralEvents(BaseModel):
    referrer_id: Optional[Union[int, float]]=None
    referred_registrant_id: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutReferralEventsId(BaseModel):
    id: str = Field(..., max_length=100)
    referrer_id: Optional[Union[int, float]]=None
    referred_registrant_id: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutAdminAccountsId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password_hash: str = Field(..., max_length=255)
    last_login_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostRegistrants(BaseModel):
    email: str = Field(..., max_length=255)
    referral_code: str = Field(..., max_length=50)
    referred_by_id: Optional[Union[int, float]]=None
    referral_count: Union[int, float] = Field(...)
    queue_position: Optional[Union[int, float]]=None
    confirmed_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutRegistrantsId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    referral_code: str = Field(..., max_length=50)
    referred_by_id: Optional[Union[int, float]]=None
    referral_count: Union[int, float] = Field(...)
    queue_position: Optional[Union[int, float]]=None
    confirmed_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetDailyAnalyticsIdQueryParams(BaseModel):
    """Query parameter validation for get_daily_analytics_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetAdminAccountsIdQueryParams(BaseModel):
    """Query parameter validation for get_admin_accounts_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetRegistrantsIdQueryParams(BaseModel):
    """Query parameter validation for get_registrants_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetReferralEventsIdQueryParams(BaseModel):
    """Query parameter validation for get_referral_events_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteDailyAnalyticsIdQueryParams(BaseModel):
    """Query parameter validation for delete_daily_analytics_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteAdminAccountsIdQueryParams(BaseModel):
    """Query parameter validation for delete_admin_accounts_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteRegistrantsIdQueryParams(BaseModel):
    """Query parameter validation for delete_registrants_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteReferralEventsIdQueryParams(BaseModel):
    """Query parameter validation for delete_referral_events_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
