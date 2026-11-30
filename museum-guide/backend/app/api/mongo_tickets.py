"""The ticket HTTP contract backed by MongoDB operational documents."""
from datetime import date
from secrets import token_urlsafe
from time import time
from uuid import uuid4
import re

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from starlette.concurrency import run_in_threadpool
from .accounts import active_account, admin_account, check_write
from .tickets import Check, Order, NO_CACHE, TICKET_TYPES, UPLOAD_LIMIT, decode_qr, offer, today
from ..database.mongo_operations import public_ticket
from pydantic import BaseModel, Field
from urllib.parse import urlparse

router = APIRouter(prefix='/api/tickets', tags=['tickets'])
@router.get('/offer')
def current_offer(request: Request):
    result = offer()
    settings = request.app.state.mongo.wallet.settings()
    result['types'] = [{'id': k, 'price_vnd': v} for k, v in settings['prices'].items()]
    result['duration_seconds'] = settings['duration_seconds']
    return result


def owned_ticket(store, row):
    if row['status'] == 'pending' and not row.get('payment_token'):
        store.db.tickets.update_one({'_id': row['_id'], 'payment_token': {'$exists': False}}, {'$set': {'payment_token': token_urlsafe(32)}})
        row = store.owned(row['account_id'], row['_id'])
    usage = store.wallet.order_usage(row['account_id']).get(row['_id'], {})
    return {**public_ticket(row), 'web_consumed': usage.get('consumed', 0),
            'web_remaining': max(0, row['quantity'] - usage.get('consumed', 0)) if row['status'] in ('paid', 'used') else 0,
            'duration_seconds': row.get('duration_seconds', 300),
            'payment_path': '/pay#token=' + row['payment_token'] if row.get('payment_token') and row['status'] == 'pending' else None}


@router.post('', status_code=201, dependencies=[Depends(check_write)])
def create(body: Order, request: Request, account=Depends(active_account)):
    if body.visit_date < today() or (body.visit_date - today()).days > 90:
        raise HTTPException(422, 'Chọn ngày tham quan trong 90 ngày tới.')
    items = {k: body.items[k] for k in TICKET_TYPES if k in body.items}
    store = request.app.state.mongo
    settings = store.wallet.settings()
    row = {'_id': uuid4().hex, 'account_id': account.id, 'visit_date': body.visit_date.isoformat(),
           'quantity': sum(items.values()), 'items': items,
           'total_vnd': sum(settings['prices'][k] * v for k, v in items.items()),
           'duration_seconds': settings['duration_seconds'], 'payment_token': token_urlsafe(32),
           'status': 'pending', 'created_at': int(time()), 'used_at': None, 'payment': 'demo',
           'events': [{'type': 'created', 'at': int(time()), 'actor_id': account.id}]}
    store.db.tickets.insert_one(row)
    store.notify(account.id)
    return owned_ticket(store, row)


@router.get('')
def listing(request: Request, response: Response, account=Depends(active_account)):
    response.headers.update(NO_CACHE)
    rows = request.app.state.mongo.db.tickets.find({'account_id': account.id}).sort([('created_at', -1), ('_id', 1)]).limit(100)
    return {'items': [owned_ticket(request.app.state.mongo, row) for row in rows]}


class PaymentScan(BaseModel):
    code: str = Field(min_length=32, max_length=2048)


@router.post('/payment/scan', dependencies=[Depends(check_write)])
def payment_scan(body: PaymentScan, request: Request, account=Depends(active_account)):
    code = body.code.strip()
    if code.startswith('museum-payment:'):
        token = code.removeprefix('museum-payment:')
    else:
        from urllib.parse import parse_qs
        url = urlparse(code)
        if url.path != '/pay' or url.scheme not in ('http', 'https'):
            raise HTTPException(422, 'Đây không phải QR thanh toán mô phỏng.')
        token = parse_qs(url.fragment).get('token', [''])[0]
    if not re.fullmatch(r'[\w-]{43}', token, re.ASCII):
        raise HTTPException(422, 'Mã thanh toán không hợp lệ.')
    store = request.app.state.mongo
    row = store.db.tickets.find_one({'payment_token': token, 'account_id': account.id})
    if not row:
        raise HTTPException(404, 'Không tìm thấy đơn thanh toán của tài khoản này.')
    if row['status'] == 'pending' and row['visit_date'] < today().isoformat():
        raise HTTPException(409, 'Đơn đã qua ngày tham quan.')
    return store.transition(account.id, row['_id'], 'paid', qr_token=token_urlsafe(24))


@router.get('/{ticket_id}/payment-qr')
def payment_qr(ticket_id: str, request: Request, origin: str = Query(max_length=200), account=Depends(active_account)):
    import cv2
    row = request.app.state.mongo.owned(account.id, ticket_id)
    if row['status'] != 'pending':
        raise HTTPException(409, 'Đơn không còn chờ thanh toán.')
    if not row.get('payment_token'):
        request.app.state.mongo.db.tickets.update_one({'_id': ticket_id, 'payment_token': {'$exists': False}}, {'$set': {'payment_token': token_urlsafe(32)}})
        row = request.app.state.mongo.owned(account.id, ticket_id)
    allowed = {v.strip().rstrip('/') for v in request.app.state.settings.cors_origins.split(',')}
    if origin.rstrip('/') not in allowed and origin not in ('http://localhost:5173', 'http://127.0.0.1:5173'):
        raise HTTPException(422, 'Địa chỉ web thanh toán không hợp lệ.')
    code = origin.rstrip('/') + '/pay#token=' + row['payment_token']
    matrix = cv2.QRCodeEncoder_create().encode(code)
    matrix = cv2.copyMakeBorder(matrix, 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=255)
    matrix = cv2.resize(matrix, None, fx=7, fy=7, interpolation=cv2.INTER_NEAREST)
    ok, png = cv2.imencode('.png', matrix)
    if not ok:
        raise HTTPException(500, 'Không tạo được QR.')
    return Response(png.tobytes(), media_type='image/png', headers=NO_CACHE)


@router.post('/{ticket_id}/pay-demo', dependencies=[Depends(check_write)])
def pay(ticket_id: str, request: Request, account=Depends(active_account)):
    store = request.app.state.mongo
    row = store.owned(account.id, ticket_id)
    if row['status'] == 'pending' and row['visit_date'] < today().isoformat():
        raise HTTPException(409, 'Ngày tham quan đã qua.')
    return store.transition(account.id, ticket_id, 'paid', qr_token=token_urlsafe(24))


@router.post('/{ticket_id}/cancel', dependencies=[Depends(check_write)])
def cancel(ticket_id: str, request: Request, account=Depends(active_account)):
    return request.app.state.mongo.transition(account.id, ticket_id, 'cancelled')


@router.get('/{ticket_id}/qr')
def qr(ticket_id: str, request: Request, account=Depends(active_account)):
    import cv2
    row = request.app.state.mongo.owned(account.id, ticket_id)
    if row['status'] != 'paid':
        raise HTTPException(409, 'Mã QR chỉ có trên vé đã thanh toán và chưa sử dụng.')
    matrix = cv2.QRCodeEncoder_create().encode('museum-ticket:' + row['qr_token'])
    matrix = cv2.copyMakeBorder(matrix, 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=255)
    matrix = cv2.resize(matrix, None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST)
    ok, png = cv2.imencode('.png', matrix)
    if not ok:
        raise HTTPException(500, 'Không tạo được ảnh QR.')
    return Response(png.tobytes(), media_type='image/png', headers=NO_CACHE)


@router.post('/check', dependencies=[Depends(check_write)])
def check(body: Check, request: Request, account=Depends(admin_account)):
    return request.app.state.mongo.inspect(body.code, body.consume, account.id, today().isoformat())


@router.post('/scan', dependencies=[Depends(check_write)])
async def scan(request: Request, account=Depends(admin_account)):
    data = bytearray()
    async for part in request.stream():
        if len(data) + len(part) > UPLOAD_LIMIT:
            raise HTTPException(413, 'Ảnh QR vượt quá 2 MB.')
        data.extend(part)
    code = await run_in_threadpool(decode_qr, data)
    row = await run_in_threadpool(request.app.state.mongo.inspect, code, False, account.id, today().isoformat())
    return {'code': code, 'ticket': row}


@router.get('/day', dependencies=[Depends(admin_account)])
def day(request: Request, response: Response, visit_date: date | None = None):
    response.headers.update(NO_CACHE)
    visit = (visit_date or today()).isoformat()
    rows = list(request.app.state.mongo.db.tickets.find({'visit_date': visit, 'status': {'$in': ['paid', 'used']}})
                .sort([('used_at', -1), ('created_at', -1), ('_id', 1)]))
    types = {k: {'booked': 0, 'admitted': 0} for k in TICKET_TYPES}
    for row in rows:
        for kind, count in row['items'].items():
            types[kind]['booked'] += count
            if row['status'] == 'used':
                types[kind]['admitted'] += count
    return {'visit_date': visit, 'orders': len(rows), 'guests': sum(v['booked'] for v in types.values()),
            'admitted': sum(v['admitted'] for v in types.values()), 'by_type': types,
            'items': [public_ticket(r) for r in rows[:200]]}


@router.get('/orders', dependencies=[Depends(admin_account)])
def orders(request: Request, response: Response, visit_date: date | None = None,
           status: str | None = Query(default=None, pattern='^(pending|paid|used|cancelled)$'),
           q: str = Query(default='', max_length=254), page: int = Query(default=1, ge=1),
           page_size: int = Query(default=25, ge=1, le=100)):
    response.headers.update(NO_CACHE)
    db = request.app.state.mongo.db
    match = {}
    if visit_date:
        match['visit_date'] = visit_date.isoformat()
    if status:
        match['status'] = status
    if q.strip():
        pattern = re.escape(q.strip())
        # Literal search, not visitor-supplied Mongo operators or regular expressions.
        match['$or'] = [{'_id': {'$regex': pattern, '$options': 'i'}}, {'buyer.email': {'$regex': pattern, '$options': 'i'}}]
    rows = list(db.tickets.aggregate([
        {'$lookup': {'from': 'accounts', 'localField': 'account_id', 'foreignField': '_id', 'as': 'buyer'}},
        {'$unwind': '$buyer'}, {'$match': match}, {'$sort': {'created_at': -1, '_id': 1}},
        {'$facet': {'total': [{'$count': 'n'}], 'rows': [{'$skip': (page - 1) * page_size}, {'$limit': page_size}]}},
    ]))[0]
    items = []
    for row in rows['rows']:
        usage = request.app.state.mongo.wallet.order_usage(row['account_id']).get(row['_id'], {})
        items.append({**public_ticket(row), 'email': row['buyer']['email'], 'web_consumed': usage.get('consumed', 0),
                      'web_remaining': max(0, row['quantity'] - usage.get('consumed', 0)) if row['status'] in ('paid', 'used') else 0})
    return {'items': items,
            'total': rows['total'][0]['n'] if rows['total'] else 0, 'page': page, 'page_size': page_size, 'payment': 'demo'}
