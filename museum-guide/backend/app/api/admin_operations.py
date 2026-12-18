"""Administrative account, visit and demo-price controls with audit records."""
from time import time
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field
from .accounts import admin_account, check_new_admin, check_write, Registration, password_hash
from .visitor_workspace import store_for
from ..services.visit_wallet import clock

router = APIRouter(prefix='/api/admin', tags=['admin-operations'], dependencies=[Depends(admin_account)])


class UserEdit(BaseModel):
    disabled: bool


class NewUser(Registration):
    role: str = Field(default='visitor', pattern='^(visitor|admin)$')


class DemoSettings(BaseModel):
    duration_seconds: int = Field(ge=60, le=3600, strict=True)
    prices: dict[str, int]


def audit(store, staff_id, action, target):
    store.db.admin_audit.insert_one({'actor_id': staff_id, 'action': action, 'target': target, 'at': time()})


@router.get('/users')
def users(request: Request, q: str = Query(default='', max_length=254), page: int = Query(default=1, ge=1)):
    import re
    db = store_for(request).db
    where = {'email': {'$regex': re.escape(q.strip()), '$options': 'i'}} if q.strip() else {}
    rows = db.accounts.find(where, {'password_hash': 0}).sort([('created_at', -1), ('_id', 1)]).skip((page - 1) * 25).limit(25)
    return {'total': db.accounts.count_documents(where), 'page': page,
            'items': [{**{k: r.get(k) for k in ('email', 'role', 'display_name', 'disabled', 'created_at')}, 'id': r['_id']} for r in rows]}


@router.post('/users', dependencies=[Depends(check_write)], status_code=201)
def new_user(body: NewUser, request: Request, staff=Depends(admin_account)):
    store = store_for(request)
    if body.role == 'admin':
        check_new_admin(body.email, store.db.accounts.count_documents({'role': 'admin'}), request.app.state.settings)
    row = store.add_account(body, password_hash(body.password), body.role)
    audit(store, staff.id, 'create_account', row.id)
    store.notify(row.id)
    return {'id': row.id, 'email': row.email, 'role': row.role, 'display_name': row.display_name}


@router.patch('/users/{account_id}', dependencies=[Depends(check_write)])
def edit_user(account_id: str, body: UserEdit, request: Request, staff=Depends(admin_account)):
    store = store_for(request)
    row = store.db.accounts.find_one({'_id': account_id})
    if not row:
        raise HTTPException(404, 'Không tìm thấy tài khoản.')
    if row['role'] == 'admin':
        raise HTTPException(409, 'Không khóa tài khoản quản trị trong bản mô phỏng để tránh mất quyền quản lý.')
    store.db.accounts.update_one({'_id': account_id}, {'$set': {'disabled': body.disabled}})
    if body.disabled:
        store.db.visit_wallets.update_one({'_id': account_id}, {'$unset': {'active': ''},
            '$push': {'history': {'type': 'account_locked', 'at': clock(), 'actor_id': staff.id}}})
    audit(store, staff.id, 'lock_account' if body.disabled else 'unlock_account', account_id)
    store.notify(account_id)
    return {'id': account_id, 'disabled': body.disabled}


@router.get('/visits')
def visits(request: Request):
    store = store_for(request)
    rows = list(store.db.visit_wallets.find({'active.expires_at': {'$gt': clock()}}).sort('active.started_at', -1).limit(200))
    accounts = {r['_id']: r for r in store.db.accounts.find({'_id': {'$in': [r['_id'] for r in rows]}})}
    return {'items': [{'account_id': r['_id'], 'email': accounts.get(r['_id'], {}).get('email', ''),
                       **r['active'], 'remaining_seconds': max(0, r['active']['expires_at'] - clock())} for r in rows], 'server_now': clock()}


@router.post('/visits/{account_id}/end', dependencies=[Depends(check_write)])
def end_visit(account_id: str, request: Request, staff=Depends(admin_account)):
    store = store_for(request)
    store.db.visit_wallets.update_one({'_id': account_id}, {'$unset': {'active': ''},
        '$push': {'history': {'type': 'admin_ended', 'at': clock(), 'actor_id': staff.id}}})
    audit(store, staff.id, 'end_visit', account_id)
    store.notify(account_id)
    return {'ended': True}


@router.get('/settings')
def settings(request: Request):
    return store_for(request).wallet.settings()


@router.post('/orders/{ticket_id}/cancel', dependencies=[Depends(check_write)])
def cancel_order(ticket_id: str, request: Request, staff=Depends(admin_account)):
    from pymongo import ReturnDocument
    store = store_for(request)
    row = store.db.tickets.find_one_and_update({'_id': ticket_id, 'status': 'pending'},
        {'$set': {'status': 'cancelled'}, '$push': {'events': {'type': 'admin_cancelled', 'at': time(), 'actor_id': staff.id}}},
        return_document=ReturnDocument.AFTER)
    if not row:
        raise HTTPException(409, 'Chỉ hủy được đơn đang chờ thanh toán; trạng thái đơn đã thay đổi.')
    audit(store, staff.id, 'cancel_pending_order', ticket_id)
    store.notify(row['account_id'])
    return {'id': ticket_id, 'status': 'cancelled'}


@router.patch('/settings', dependencies=[Depends(check_write)])
def save_settings(body: DemoSettings, request: Request, staff=Depends(admin_account)):
    if set(body.prices) != {'adult', 'student', 'senior', 'child'} or any(type(v) is not int or not 0 <= v <= 10_000_000 for v in body.prices.values()):
        raise HTTPException(422, 'Cần giá nguyên không âm cho đúng 4 loại vé.')
    store = store_for(request)
    store.db.settings.update_one({'_id': 'demo'}, {'$set': body.model_dump()}, upsert=True)
    audit(store, staff.id, 'update_demo_settings', 'demo')
    # Prices and duration affect future orders; purchased passes keep their snapshot.
    store.notify('*')
    return store.wallet.settings()


@router.get('/audit')
def audit_log(request: Request):
    return {'items': [{k: v for k, v in r.items() if k != '_id'} for r in store_for(request).db.admin_audit.find().sort('at', -1).limit(100)]}
