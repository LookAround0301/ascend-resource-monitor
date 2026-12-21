# Server-issued, single-use image challenges for morning web reservations.
import base64
import copy
import ctypes
import ctypes.util
import hashlib
import hmac
import json
import random
import secrets
import time
from datetime import datetime

from control_common import ControlError
from queue_mobile import TransactionStore


# The process key prevents offline guesses from a stored challenge digest.
_KEY = secrets.token_bytes(32)
_ALPHABET = '23456789ABCDEFGHJKLMNPQRSTUVWXYZ'
_VALID_SECONDS = 120
_MAX_ATTEMPTS = 5


def _png(answer):
    library = ctypes.util.find_library('cairo')
    if not library:
        raise ControlError(503, '验证码服务暂不可用，请稍后重试')
    cairo = ctypes.CDLL(library)
    pointer = ctypes.c_void_p
    integer, real = ctypes.c_int, ctypes.c_double
    writer = ctypes.CFUNCTYPE(integer, pointer, pointer, ctypes.c_uint)

    def bind(name, result, *args):
        method = getattr(cairo, 'cairo_' + name)
        method.argtypes = args
        method.restype = result
        return method

    create_surface = bind('image_surface_create', pointer, integer, integer, integer)
    create = bind('create', pointer, pointer)
    destroy = bind('destroy', None, pointer)
    destroy_surface = bind('surface_destroy', None, pointer)
    color = bind('set_source_rgb', None, pointer, real, real, real)
    paint = bind('paint', None, pointer)
    move = bind('move_to', None, pointer, real, real)
    line = bind('line_to', None, pointer, real, real)
    stroke = bind('stroke', None, pointer)
    width = bind('set_line_width', None, pointer, real)
    save, restore = bind('save', None, pointer), bind('restore', None, pointer)
    translate = bind('translate', None, pointer, real, real)
    rotate = bind('rotate', None, pointer, real)
    font = bind('select_font_face', None, pointer, ctypes.c_char_p, integer, integer)
    size = bind('set_font_size', None, pointer, real)
    text = bind('show_text', None, pointer, ctypes.c_char_p)
    status = bind('status', integer, pointer)
    write_png = bind('surface_write_to_png_stream', integer, pointer, writer, pointer)

    rng = random.SystemRandom()
    canvas = create_surface(0, 224, 70)
    ctx = create(canvas)
    data = bytearray()

    @writer
    def collect(closure, address, length):
        data.extend(ctypes.string_at(address, length))
        return 0

    try:
        color(ctx, .97, .98, .96)
        paint(ctx)
        width(ctx, 1.2)
        for _ in range(32):
            tone = rng.uniform(.66, .91)
            color(ctx, tone, tone, min(1.0, tone+.04))
            x, y = rng.uniform(0, 224), rng.uniform(0, 70)
            move(ctx, x, y)
            line(ctx, x+rng.uniform(-20, 20), y+rng.uniform(-12, 12))
            stroke(ctx)
        for index, character in enumerate(answer):
            save(ctx)
            translate(ctx, 12+41*index+rng.uniform(-2, 2), 48+rng.uniform(-4, 4))
            rotate(ctx, rng.uniform(-.21, .21))
            font(ctx, rng.choice((b'Nimbus Sans', b'Nimbus Roman', b'Nimbus Mono PS')), 0, 1)
            size(ctx, rng.uniform(35, 43))
            color(ctx, rng.uniform(.04,.23), rng.uniform(.10,.31), rng.uniform(.14,.37))
            move(ctx, 0, 0)
            text(ctx, character.encode('ascii'))
            restore(ctx)
        width(ctx, 1.4)
        for _ in range(3):
            color(ctx, .58, .66, .72)
            move(ctx, 0, rng.uniform(8, 62))
            line(ctx, 224, rng.uniform(8, 62))
            stroke(ctx)
        if status(ctx) or write_png(canvas, collect, None):
            raise ControlError(503, '验证码服务暂不可用，请稍后重试')
    finally:
        destroy(ctx)
        destroy_surface(canvas)
    return base64.b64encode(data).decode('ascii')


class MorningCaptcha:
    def __init__(self, queue, enabled):
        self.queue = queue
        self.enabled = enabled
        if enabled:
            with queue.store.db() as database:
                database.execute('''CREATE TABLE IF NOT EXISTS web_booking_captcha (
                    account TEXT PRIMARY KEY, challenge TEXT NOT NULL, session_hash TEXT NOT NULL,
                    request_hash TEXT NOT NULL, answer_hash TEXT NOT NULL,
                    created REAL NOT NULL, expires REAL NOT NULL, attempts INTEGER NOT NULL DEFAULT 0,
                    job TEXT NOT NULL DEFAULT '')''')

    def required(self, now=None):
        return self.enabled and datetime.fromtimestamp(
            time.time() if now is None else now, self.queue.timezone).hour == 9

    @staticmethod
    def _digest(value):
        return hashlib.sha256(value.encode('utf-8')).hexdigest()

    @classmethod
    def _request_hash(cls, payload):
        return cls._digest(json.dumps(payload, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False))

    @staticmethod
    def _answer_hash(challenge, answer):
        return hmac.new(_KEY, (challenge+'\0'+answer).encode('utf-8'), hashlib.sha256).hexdigest()

    def issue(self, user, session, payload):
        if not self.enabled:
            return {'required': False}
        if set(payload) & {'captcha_id','captcha_answer'}:
            raise ControlError(400, '无效验证码请求')
        request_hash = self._request_hash(payload)
        with self.queue.store.db() as database:
            now = time.time()
            if not self.required(now):
                return {'required': False}
            old = database.execute('SELECT created,job FROM web_booking_captcha WHERE account=?',(user['id'],)).fetchone()
            if old and not old['job'] and now-old['created']<3:
                raise ControlError(429,'请间隔 3 秒后刷新验证码')
            challenge = secrets.token_hex(16)
            answer = ''.join(secrets.choice(_ALPHABET) for _ in range(5))
            image = _png(answer)
            database.execute('''INSERT INTO web_booking_captcha
                (account,challenge,session_hash,request_hash,answer_hash,created,expires,attempts,job)
                VALUES (?,?,?,?,?,?,?,0,'')
                ON CONFLICT(account) DO UPDATE SET challenge=excluded.challenge,
                session_hash=excluded.session_hash,request_hash=excluded.request_hash,answer_hash=excluded.answer_hash,
                created=excluded.created,expires=excluded.expires,attempts=0,job='' ''',
                (user['id'],challenge,self._digest(session),request_hash,self._answer_hash(challenge,answer),now,now+_VALID_SECONDS))
            # Expired codes and answers have no continuing value.
            database.execute('DELETE FROM web_booking_captcha WHERE expires<?',(now-900,))
        return {'required':True,'captcha_id':challenge,'image':image,'expires_in':_VALID_SECONDS}

    def submit(self, user, session, data):
        payload=dict(data)
        challenge=payload.pop('captcha_id',None)
        answer=payload.pop('captcha_answer',None)
        if not self.enabled:
            return self.queue.enqueue(user,payload)
        request_hash=self._request_hash(payload)
        error=None
        with self.queue.store.db() as database:
            now=time.time()
            row=database.execute('SELECT * FROM web_booking_captcha WHERE account=?',(user['id'],)).fetchone()
            matched=(row is not None and isinstance(challenge,str) and row['challenge']==challenge and
                     row['session_hash']==self._digest(session) and row['request_hash']==request_hash)
            if matched and row['job']:
                return row['job']
            if self.required(now):
                if not matched or row['expires']<=now or row['attempts']>=_MAX_ATTEMPTS:
                    raise ControlError(428,'请获取新的图片验证码后提交预约（09:00–10:00）')
                valid=(isinstance(answer,str) and len(answer.strip())==5 and
                       hmac.compare_digest(row['answer_hash'],self._answer_hash(challenge,answer.strip().upper())))
                if not valid:
                    database.execute('UPDATE web_booking_captcha SET attempts=attempts+1 WHERE account=?',(user['id'],))
                    if row['attempts']+1>=_MAX_ATTEMPTS:
                        error=ControlError(428,'验证码错误次数过多，请获取新的验证码')
                    else:
                        error=ControlError(422,'验证码不正确，请重新输入')
            if error is None:
                queue=copy.copy(self.queue)
                queue.store=TransactionStore(database)
                job=queue.enqueue(user,payload)
                if matched:
                    database.execute("UPDATE web_booking_captcha SET job=?,answer_hash='' WHERE account=?",(job,user['id']))
                return job
        # Commit the failed-attempt counter before returning the rejection.
        raise error
