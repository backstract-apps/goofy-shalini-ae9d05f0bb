from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_daily_analytics(
    request: Request,
    db: Session,
):

    query = db.query(models.DailyAnalytics)

    daily_analytics_all = query.all()
    daily_analytics_all = (
        [new_data.to_dict() for new_data in daily_analytics_all]
        if daily_analytics_all
        else daily_analytics_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"daily_analytics_all": daily_analytics_all},
    }
    return res


async def get_daily_analytics_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.DailyAnalytics)
    query = query.filter(and_(models.DailyAnalytics.id == id))

    daily_analytics_one = query.first()

    daily_analytics_one = (
        (
            daily_analytics_one.to_dict()
            if hasattr(daily_analytics_one, "to_dict")
            else vars(daily_analytics_one)
        )
        if daily_analytics_one
        else daily_analytics_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"daily_analytics_one": daily_analytics_one},
    }
    return res


async def post_daily_analytics(
    request: Request,
    db: Session,
    raw_data: schemas.PostDailyAnalytics,
):
    report_date_dt: str = convert_to_datetime(raw_data.report_date_dt)
    signup_count: Union[int, float] = raw_data.signup_count
    referral_count: Union[int, float] = raw_data.referral_count
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "signup_count": signup_count,
        "created_at_dt": created_at_dt,
        "referral_count": referral_count,
        "report_date_dt": report_date_dt,
    }
    new_daily_analytics = models.DailyAnalytics(**record_to_be_added)
    db.add(new_daily_analytics)
    db.commit()
    db.refresh(new_daily_analytics)
    daily_analytics_inserted_record = new_daily_analytics.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"daily_analytics_inserted_record": daily_analytics_inserted_record},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def get_admin_accounts(
    request: Request,
    db: Session,
):

    query = db.query(models.AdminAccounts)

    admin_accounts_all = query.all()
    admin_accounts_all = (
        [new_data.to_dict() for new_data in admin_accounts_all]
        if admin_accounts_all
        else admin_accounts_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"admin_accounts_all": admin_accounts_all},
    }
    return res


async def get_admin_accounts_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AdminAccounts)
    query = query.filter(and_(models.AdminAccounts.id == id))

    admin_accounts_one = query.first()

    admin_accounts_one = (
        (
            admin_accounts_one.to_dict()
            if hasattr(admin_accounts_one, "to_dict")
            else vars(admin_accounts_one)
        )
        if admin_accounts_one
        else admin_accounts_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"admin_accounts_one": admin_accounts_one},
    }
    return res


async def get_registrants(
    request: Request,
    db: Session,
):

    query = db.query(models.Registrants)

    registrants_all = query.all()
    registrants_all = (
        [new_data.to_dict() for new_data in registrants_all]
        if registrants_all
        else registrants_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"registrants_all": registrants_all},
    }
    return res


async def get_registrants_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Registrants)
    query = query.filter(and_(models.Registrants.id == id))

    registrants_one = query.first()

    registrants_one = (
        (
            registrants_one.to_dict()
            if hasattr(registrants_one, "to_dict")
            else vars(registrants_one)
        )
        if registrants_one
        else registrants_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"registrants_one": registrants_one},
    }
    return res


async def get_referral_events(
    request: Request,
    db: Session,
):

    query = db.query(models.ReferralEvents)

    referral_events_all = query.all()
    referral_events_all = (
        [new_data.to_dict() for new_data in referral_events_all]
        if referral_events_all
        else referral_events_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"referral_events_all": referral_events_all},
    }
    return res


async def get_referral_events_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.ReferralEvents)
    query = query.filter(and_(models.ReferralEvents.id == id))

    referral_events_one = query.first()

    referral_events_one = (
        (
            referral_events_one.to_dict()
            if hasattr(referral_events_one, "to_dict")
            else vars(referral_events_one)
        )
        if referral_events_one
        else referral_events_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"referral_events_one": referral_events_one},
    }
    return res


async def post_admin_accounts(
    request: Request,
    db: Session,
    raw_data: schemas.PostAdminAccounts,
):
    email: str = raw_data.email
    password_hash: str = raw_data.password_hash
    last_login_dt: str = convert_to_datetime(raw_data.last_login_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "created_at_dt": created_at_dt,
        "last_login_dt": last_login_dt,
        "password_hash": password_hash,
    }
    new_admin_accounts = models.AdminAccounts(**record_to_be_added)
    db.add(new_admin_accounts)
    db.commit()
    db.refresh(new_admin_accounts)
    admin_accounts_inserted_record = new_admin_accounts.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"admin_accounts_inserted_record": admin_accounts_inserted_record},
    }
    return res


async def put_daily_analytics_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutDailyAnalyticsId,
):
    id: str = raw_data.id
    report_date_dt: str = convert_to_datetime(raw_data.report_date_dt)
    signup_count: Union[int, float] = raw_data.signup_count
    referral_count: Union[int, float] = raw_data.referral_count
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.DailyAnalytics)
    query = query.filter(and_(models.DailyAnalytics.id == id))
    daily_analytics_edited_record = query.first()

    if daily_analytics_edited_record:
        for key, value in {
            "id": id,
            "signup_count": signup_count,
            "created_at_dt": created_at_dt,
            "referral_count": referral_count,
            "report_date_dt": report_date_dt,
        }.items():
            setattr(daily_analytics_edited_record, key, value)

        db.commit()

        db.refresh(daily_analytics_edited_record)

        daily_analytics_edited_record = (
            daily_analytics_edited_record.to_dict()
            if hasattr(daily_analytics_edited_record, "to_dict")
            else vars(daily_analytics_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"daily_analytics_edited_record": daily_analytics_edited_record},
    }
    return res


async def delete_daily_analytics_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.DailyAnalytics)
    query = query.filter(and_(models.DailyAnalytics.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        daily_analytics_deleted = record_to_delete.to_dict()
    else:
        daily_analytics_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"daily_analytics_deleted": daily_analytics_deleted},
    }
    return res


async def post_referral_events(
    request: Request,
    db: Session,
    raw_data: schemas.PostReferralEvents,
):
    referrer_id: Union[int, float] = raw_data.referrer_id
    referred_registrant_id: Union[int, float] = raw_data.referred_registrant_id
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "referrer_id": referrer_id,
        "created_at_dt": created_at_dt,
        "referred_registrant_id": referred_registrant_id,
    }
    new_referral_events = models.ReferralEvents(**record_to_be_added)
    db.add(new_referral_events)
    db.commit()
    db.refresh(new_referral_events)
    referral_events_inserted_record = new_referral_events.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"referral_events_inserted_record": referral_events_inserted_record},
    }
    return res


async def put_referral_events_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutReferralEventsId,
):
    id: str = raw_data.id
    referrer_id: Union[int, float] = raw_data.referrer_id
    referred_registrant_id: Union[int, float] = raw_data.referred_registrant_id
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.ReferralEvents)
    query = query.filter(and_(models.ReferralEvents.id == id))
    referral_events_edited_record = query.first()

    if referral_events_edited_record:
        for key, value in {
            "id": id,
            "referrer_id": referrer_id,
            "created_at_dt": created_at_dt,
            "referred_registrant_id": referred_registrant_id,
        }.items():
            setattr(referral_events_edited_record, key, value)

        db.commit()

        db.refresh(referral_events_edited_record)

        referral_events_edited_record = (
            referral_events_edited_record.to_dict()
            if hasattr(referral_events_edited_record, "to_dict")
            else vars(referral_events_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"referral_events_edited_record": referral_events_edited_record},
    }
    return res


async def put_admin_accounts_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutAdminAccountsId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password_hash: str = raw_data.password_hash
    last_login_dt: str = convert_to_datetime(raw_data.last_login_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.AdminAccounts)
    query = query.filter(and_(models.AdminAccounts.id == id))
    admin_accounts_edited_record = query.first()

    if admin_accounts_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "created_at_dt": created_at_dt,
            "last_login_dt": last_login_dt,
            "password_hash": password_hash,
        }.items():
            setattr(admin_accounts_edited_record, key, value)

        db.commit()

        db.refresh(admin_accounts_edited_record)

        admin_accounts_edited_record = (
            admin_accounts_edited_record.to_dict()
            if hasattr(admin_accounts_edited_record, "to_dict")
            else vars(admin_accounts_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"admin_accounts_edited_record": admin_accounts_edited_record},
    }
    return res


async def delete_admin_accounts_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AdminAccounts)
    query = query.filter(and_(models.AdminAccounts.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        admin_accounts_deleted = record_to_delete.to_dict()
    else:
        admin_accounts_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"admin_accounts_deleted": admin_accounts_deleted},
    }
    return res


async def post_registrants(
    request: Request,
    db: Session,
    raw_data: schemas.PostRegistrants,
):
    email: str = raw_data.email
    referral_code: str = raw_data.referral_code
    referred_by_id: Union[int, float] = raw_data.referred_by_id
    referral_count: Union[int, float] = raw_data.referral_count
    queue_position: Union[int, float] = raw_data.queue_position
    confirmed_at_dt: str = convert_to_datetime(raw_data.confirmed_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "email": email,
        "created_at_dt": created_at_dt,
        "referral_code": referral_code,
        "updated_at_dt": updated_at_dt,
        "queue_position": queue_position,
        "referral_count": referral_count,
        "referred_by_id": referred_by_id,
        "confirmed_at_dt": confirmed_at_dt,
    }
    new_registrants = models.Registrants(**record_to_be_added)
    db.add(new_registrants)
    db.commit()
    db.refresh(new_registrants)
    registrants_inserted_record = new_registrants.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"registrants_inserted_record": registrants_inserted_record},
    }
    return res


async def put_registrants_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutRegistrantsId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    referral_code: str = raw_data.referral_code
    referred_by_id: Union[int, float] = raw_data.referred_by_id
    referral_count: Union[int, float] = raw_data.referral_count
    queue_position: Union[int, float] = raw_data.queue_position
    confirmed_at_dt: str = convert_to_datetime(raw_data.confirmed_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.Registrants)
    query = query.filter(and_(models.Registrants.id == id))
    registrants_edited_record = query.first()

    if registrants_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "created_at_dt": created_at_dt,
            "referral_code": referral_code,
            "updated_at_dt": updated_at_dt,
            "queue_position": queue_position,
            "referral_count": referral_count,
            "referred_by_id": referred_by_id,
            "confirmed_at_dt": confirmed_at_dt,
        }.items():
            setattr(registrants_edited_record, key, value)

        db.commit()

        db.refresh(registrants_edited_record)

        registrants_edited_record = (
            registrants_edited_record.to_dict()
            if hasattr(registrants_edited_record, "to_dict")
            else vars(registrants_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"registrants_edited_record": registrants_edited_record},
    }
    return res


async def delete_registrants_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Registrants)
    query = query.filter(and_(models.Registrants.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        registrants_deleted = record_to_delete.to_dict()
    else:
        registrants_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"registrants_deleted": registrants_deleted},
    }
    return res


async def delete_referral_events_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.ReferralEvents)
    query = query.filter(and_(models.ReferralEvents.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        referral_events_deleted = record_to_delete.to_dict()
    else:
        referral_events_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"referral_events_deleted": referral_events_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJiYmJAbWF5c29uLmRldiIsICJ1c2VyX2lkIjogImVmMzI1ZjA4NDhkOTQ3NGViNDMwZWEwMTI3ODNiNjliIiwgIm9yZ19pZCI6ICJOQSIsICJzdGF0ZSI6ICJzaWdudXAiLCAicm9sZV9uYW1lIjogIk5BIiwgInJvbGVfaWQiOiAiTkEiLCAicGxhbl9pZCI6ICIxMDEiLCAiYWNjb3VudF92ZXJpZmllZCI6ICIxIiwgImFjY291bnRfc3RhdHVzIjogIjAiLCAidXNlcl9uYW1lIjogImVmMzI1ZjA4NDhkOTQ3NGViNDMwZWEwMTI3ODNiNjliIiwgInNpZ251cF9xdWVzdGlvbiI6IDMsICJ0b2tlbl9saW1pdCI6IG51bGwsICJ0b2tlbl90eXBlIjogImFjY2VzcyIsICJleHAiOiAxNzgzODQ5Mjg4LCAiZXhwaXJ5X3RpbWUiOiAxNzgzODQ5Mjg4ffOYX98MvlY4eSBqKwqm_5TIhUYkGFHt-Ru9aUM-E-dK1b-2gG8owNB9h42UwWG2pTx0r8iNJ6Q2dJIGdNKCOQI",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://api-release.beemerbenzbentley.site/sigma/api/v1/sso/auth/google/login?collection_id=coll_5af8a46223454cb3aba0773acc97a11e",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """hp7IvtFMRuSwSOsAxf-7CXCSxe-qgAniIWIMFIhUHIg="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """hp7IvtFMRuSwSOsAxf-7CXCSxe-qgAniIWIMFIhUHIg="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """hp7IvtFMRuSwSOsAxf-7CXCSxe-qgAniIWIMFIhUHIg=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res
