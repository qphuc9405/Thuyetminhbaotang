"""Profile, timed museum passes and server-sent operational updates."""
import asyncio
import json
from uuid import uuid4
from time import time
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, field_validator
from typing import Literal
from pymongo import ReturnDocument
from .accounts import active_account, check_write, _public, _digest, COOKIE

router = APIRouter(prefix='/api/account', tags=['visitor-workspace'])


class Profile(BaseModel):
    display_name: str = Field(min_length=2, max_length=80)

    @field_validator('display_name', mode='before')
    @classmethod
    def clean_name(cls, value):
        return ' '.join(str(value or '').split())


class Preferences(BaseModel):
    auto_renew: bool


class VisitedZone(BaseModel):
    zone_id: Literal['museum', 'flag', 'bridge', 'donbienphong', 'union', 'monument']


def journey_public(row):
    return {'id': row['_id'], 'visited': row.get('visited', []), 'total': 6}


@router.post('/journeys', dependencies=[Depends(check_write)], status_code=201)
def start_journey(request: Request, account=Depends(active_account)):
    if not state(request, account)['allowed']:
        raise HTTPException(403, 'Cần lượt tham quan đang có hiệu lực.')
    store = store_for(request)
    row = {'_id': uuid4().hex, 'account_id': account.id, 'created_at': time(), 'visited': []}
    store.db.journeys.insert_one(row)
    return journey_public(row)


@router.get('/journeys/{journey_id}')
def get_journey(journey_id: str, request: Request, response: Response, account=Depends(active_account)):
    response.headers['Cache-Control'] = 'no-store'
    row = store_for(request).db.journeys.find_one({'_id': journey_id, 'account_id': account.id})
    if row is None:
        raise HTTPException(404, 'Không tìm thấy hành trình của tài khoản này.')
    return journey_public(row)


@router.post('/journeys/{journey_id}/visited', dependencies=[Depends(check_write)])
def visit_zone(journey_id: str, body: VisitedZone, request: Request, account=Depends(active_account)):
    if not state(request, account)['allowed']:
        raise HTTPException(403, 'Lượt tham quan đã kết thúc.')
    row = store_for(request).db.journeys.find_one_and_update({'_id': journey_id, 'account_id': account.id},
        {'$addToSet': {'visited': body.zone_id}}, return_document=ReturnDocument.AFTER)
    if row is None:
        raise HTTPException(404, 'Không tìm thấy hành trình của tài khoản này.')
    return journey_public(row)


def store_for(request):
    store = getattr(request.app.state, 'mongo', None)
    if store is None:
        raise HTTPException(503, 'Chức năng lượt tham quan cần MongoDB.')
    return store


def state(request, account):
    if account.role == 'admin':
        return {**store_for(request).wallet.state(account.id), 'allowed': True, 'account': _public(account), 'reason': 'admin'}
    return {**store_for(request).wallet.state(account.id), 'account': _public(account)}


@router.get('/profile')
def profile(request: Request, response: Response, account=Depends(active_account)):
    response.headers['Cache-Control'] = 'no-store'
    doc = store_for(request).db.accounts.find_one({'_id': account.id})
    return {**_public(account), 'display_name': doc.get('display_name', ''), 'created_at': doc.get('created_at')}


@router.patch('/profile', dependencies=[Depends(check_write)])
def update_profile(body: Profile, request: Request, account=Depends(active_account)):
    store = store_for(request)
    store.db.accounts.update_one({'_id': account.id}, {'$set': {'display_name': body.display_name}})
    store.notify(account.id)
    return {'display_name': body.display_name}


@router.post('/visit/start', dependencies=[Depends(check_write)])
def start(request: Request, account=Depends(active_account)):
    if account.role != 'admin':
        store_for(request).wallet.start(account.id)
    return state(request, account)


@router.post('/visit/heartbeat', dependencies=[Depends(check_write)])
def heartbeat(request: Request, account=Depends(active_account)):
    if account.role != 'admin':
        store_for(request).wallet.start(account.id, renew=True)
    return state(request, account)


@router.patch('/preferences', dependencies=[Depends(check_write)])
def preferences(body: Preferences, request: Request, account=Depends(active_account)):
    store = store_for(request)
    store.wallet.sync(account.id)
    store.db.visit_wallets.update_one({'_id': account.id}, {'$set': {'auto_renew': body.auto_renew}})
    store.notify(account.id)
    return state(request, account)


@router.get('/events')
async def events(request: Request, account=Depends(active_account)):
    store = store_for(request)
    digest = _digest(request.cookies.get(COOKIE, ''))
    async def stream():
        revision = -1
        checked = 0
        while not await request.is_disconnected():
            if time() - checked > 10:
                from starlette.concurrency import run_in_threadpool
                try:
                    current = await run_in_threadpool(store.session_account, digest)
                except HTTPException:
                    current = None
                if current is None:
                    yield 'event: signed-out\ndata: {}\n\n'
                    return
                checked = time()
            latest = store.events.revision(account.id, account.role == 'admin')
            if latest != revision:
                revision = latest
                yield 'data: ' + json.dumps({'revision': revision}) + '\n\n'
            else:
                yield ': keepalive\n\n'
            await asyncio.sleep(.5)
    return StreamingResponse(stream(), media_type='text/event-stream',
                             headers={'Cache-Control': 'no-store', 'X-Accel-Buffering': 'no'})
