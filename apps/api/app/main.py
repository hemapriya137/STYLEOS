import hashlib
import hmac
import io
import json
import os
import secrets
import sqlite3
import time
from contextlib import asynccontextmanager
from datetime import date
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import Cookie, Depends, FastAPI, File, HTTPException, Query, Request, Response, UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import BaseModel, Field, StringConstraints

from .db import database, initialize
from .styling import recommend

COOKIE = "styleos_session"
SESSION_LIFETIME = 7 * 86400
MAX_UPLOAD = 8 * 1024 * 1024
Image.MAX_IMAGE_PIXELS = 20_000_000
Theme = Literal["atelier", "midnight", "rose", "monochrome", "sage"]
Laundry = Literal["clean", "dirty", "washing", "drying", "at dry cleaner", "unavailable", "ready to wear"]
Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


@asynccontextmanager
async def lifespan(app):
    initialize()
    yield


app = FastAPI(title="STYLEOS Local API", lifespan=lifespan)


@app.middleware("http")
async def same_origin(request: Request, call_next):
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        expected = os.getenv("STYLEOS_ORIGIN", "http://localhost:3000")
        if request.headers.get("origin") not in {None, expected}:
            return Response("Unexpected request origin", status_code=403)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    if request.url.path.startswith("/api/v1/"):
        response.headers["Cache-Control"] = "private, no-store"
    return response


class Credentials(BaseModel):
    email: str = Field(min_length=3, max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    password: str = Field(min_length=10, max_length=128)


class Settings(BaseModel):
    theme: Theme = "atelier"
    colors: list[Label] = Field(default_factory=list, max_length=12)
    aesthetics: list[Label] = Field(default_factory=list, max_length=12)
    goals: str = Field(default="", max_length=500)
    onboarded: bool = False


class Garment(BaseModel):
    name: Label
    category: Label
    color: Label
    laundry: Laundry = "clean"
    archived: bool = False
    favorite: bool = False
    notes: str = Field(default="", max_length=2000)

class Recommend(BaseModel):
    occasion: str = Field(default="Everyday", max_length=300)
    required: list[UUID] = Field(default_factory=list, max_length=4)
    excluded: list[UUID] = Field(default_factory=list, max_length=30)
    temperature: float | None = Field(default=None, ge=-70, le=65)


class Layer(BaseModel):
    garment_id: UUID
    x: float = Field(ge=0, le=100)
    y: float = Field(ge=0, le=100)
    scale: float = Field(ge=.2, le=2)
    angle: float = Field(ge=-360, le=360)


class Outfit(BaseModel):
    title: Label
    garment_ids: list[UUID] = Field(min_length=1, max_length=30)
    layers: list[Layer] = Field(default_factory=list, max_length=30)


class DayEntry(BaseModel):
    outfit_id: UUID
    day: date


def digest(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1).hex()


def hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


def user_id(session: str | None = Cookie(default=None, alias=COOKIE)):
    with database() as db:
        account = db.execute("select user_id from sessions where token=? and expires>?",
                             (hash_token(session or ""), int(time.time()))).fetchone()
    if account is None:
        raise HTTPException(401, "Sign in to access your atelier")
    return account["user_id"]


User = Annotated[str, Depends(user_id)]


def set_session(db, response, uid):
    token = secrets.token_urlsafe(32)
    now = int(time.time())
    db.execute("delete from sessions where expires<=?", (now,))
    db.execute("insert into sessions values(?,?,?)", (hash_token(token), uid, now + SESSION_LIFETIME))
    response.set_cookie(COOKIE, token, max_age=SESSION_LIFETIME, httponly=True, samesite="lax",
                        secure=os.getenv("STYLEOS_SECURE_COOKIES") == "true")


def owned(db, table, uid, record_id):
    # Table names come only from call sites.
    record = db.execute(f"select * from {table} where user_id=? and id=?", (uid, str(record_id))).fetchone()
    if record is None:
        raise HTTPException(404, "Record does not exist")
    return record


@app.get("/api/v1/health")
def health():
    with database() as db:
        db.execute("select 1").fetchone()
    return {"status": "ok", "mode": "local"}


@app.post("/api/v1/auth/register", status_code=201)
def register(data: Credentials, response: Response):
    uid = str(uuid4())
    salt = secrets.token_bytes(16)
    try:
        with database() as db:
            db.execute("insert into accounts(id,email,password) values (?,?,?)",
                       (uid, data.email.lower(), salt.hex() + ":" + digest(data.password, salt)))
            set_session(db, response, uid)
    except sqlite3.IntegrityError as exc:
        raise HTTPException(409, "This email already has a local account") from exc
    return {"id": uid}


@app.post("/api/v1/auth/login")
def login(data: Credentials, response: Response):
    with database() as db:
        row = db.execute("select id,password from accounts where email=?", (data.email.lower(),)).fetchone()
        salt, stored = row["password"].split(":") if row else ("00" * 16, "00" * 64)
        matched = hmac.compare_digest(digest(data.password, bytes.fromhex(salt)), stored)
        if row is None or not matched:
            raise HTTPException(401, "Email or password is incorrect")
        set_session(db, response, row["id"])
    return {"id": row["id"]}


@app.post("/api/v1/auth/logout")
def logout(response: Response, session: str | None = Cookie(default=None, alias=COOKIE)):
    if session:
        with database() as db:
            db.execute("delete from sessions where token=?", (hash_token(session),))
    response.delete_cookie(COOKIE)
    return {"ok": True}


@app.get("/api/v1/me")
def profile(uid: User):
    with database() as db:
        row = db.execute("select email,preferences,theme from accounts where id=?", (uid,)).fetchone()
    return {"email": row["email"], **Settings(**json.loads(row["preferences"]), theme=row["theme"]).model_dump()}


@app.put("/api/v1/me")
def save_profile(data: Settings, uid: User):
    with database() as db:
        db.execute("update accounts set theme=?,preferences=? where id=?",
                   (data.theme, data.model_dump_json(exclude={"theme"}), uid))
    return profile(uid)


@app.delete("/api/v1/me")
def delete_account(uid: User, response: Response):
    with database() as db:
        db.execute("delete from accounts where id=?", (uid,))
    response.delete_cookie(COOKIE)
    return {"ok": True}


GARMENTS = """
select g.id,g.name,g.category,g.color,g.laundry,g.favorite,g.archived,g.notes,g.created,
       g.image is not null as has_image,
       (select count(*) from wear_items wi where wi.user_id=g.user_id and wi.garment_id=g.id) as wear_count
from garments g where g.user_id=?
"""


def garment_list(db, uid, search="", archive=False, limit=100, offset=0, category="", favorites=False):
    rows = db.execute(GARMENTS + """
      and g.archived=? and instr(lower(g.name || ' ' || g.category || ' ' || g.color || ' ' || g.notes), ?) > 0
      and (? = '' or lower(g.category) = ?) and (not ? or g.favorite)
      order by g.created desc, g.id limit ? offset ?
    """, (uid, archive, search.lower(), category.lower(), category.lower(), favorites, limit, offset))
    return [dict(row) for row in rows]


@app.get("/api/v1/garments")
def garments(uid: User, search: Annotated[str, Query(max_length=100)] = "", archive: bool = False,
             limit: Annotated[int, Query(ge=1, le=100)] = 100, offset: Annotated[int, Query(ge=0)] = 0,
             category: Annotated[str, Query(max_length=100)] = "", favorites: bool = False):
    with database() as db:
        return garment_list(db, uid, search, archive, limit, offset, category, favorites)


@app.post("/api/v1/garments", status_code=201)
def add_garment(data: Garment, uid: User):
    gid = str(uuid4())
    with database() as db:
        db.execute("""insert into garments(id,user_id,name,category,color,laundry,archived,favorite,notes)
                      values(?,?,?,?,?,?,?,?,?)""", (gid, uid, *data.model_dump().values()))
    return {"id": gid}


@app.put("/api/v1/garments/{gid}")
def edit_garment(gid: UUID, data: Garment, uid: User):
    with database() as db:
        owned(db, "garments", uid, gid)
        db.execute("""update garments set name=?,category=?,color=?,laundry=?,archived=?,favorite=?,notes=?
                      where user_id=? and id=?""", (*data.model_dump().values(), uid, str(gid)))
    return {"id": str(gid)}


@app.delete("/api/v1/garments/{gid}")
def delete_garment(gid: UUID, uid: User):
    with database() as db:
        owned(db, "garments", uid, gid)
        db.execute("delete from garments where user_id=? and id=?", (uid, str(gid)))
    return {"ok": True}


def sanitize_image(upload):
    data = upload.file.read(MAX_UPLOAD + 1)
    if len(data) > MAX_UPLOAD:
        raise HTTPException(413, "Image must be 8 MB or smaller")
    mime = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}
    try:
        with Image.open(io.BytesIO(data)) as source:
            if mime.get(source.format) != upload.content_type:
                raise HTTPException(415, "Upload a JPEG, PNG or WebP image")
            if source.width * source.height > Image.MAX_IMAGE_PIXELS or getattr(source, "is_animated", False):
                raise HTTPException(422, "Upload a still image under 20 megapixels")
            image = ImageOps.exif_transpose(source).convert("RGBA")
            image.thumbnail((1200, 1200))
            clean = Image.new("RGB", image.size, "white")
            clean.paste(image, mask=image.getchannel("A"))
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError) as exc:
        raise HTTPException(422, "Could not read this image") from exc
    sample = clean.copy()
    sample.thumbnail((48, 48))
    palette = sample.quantize(colors=5)
    colors = palette.getpalette()
    dominant = max(palette.getcolors())[1] * 3
    color = "#" + "".join(f"{value:02x}" for value in colors[dominant:dominant + 3])
    buffer = io.BytesIO()
    clean.save(buffer, "WEBP", quality=84)
    return buffer.getvalue(), color


@app.put("/api/v1/garments/{gid}/image")
def upload_image(gid: UUID, uid: User, file: UploadFile = File(...)):
    with database() as db:
        owned(db, "garments", uid, gid)
        image, color = sanitize_image(file)
        db.execute("update garments set image=? where user_id=? and id=?", (image, uid, str(gid)))
    return {"suggested_color": color}


@app.get("/api/v1/garments/{gid}/image")
def get_image(gid: UUID, uid: User):
    with database() as db:
        row = owned(db, "garments", uid, gid)
    if row["image"] is None:
        raise HTTPException(404, "No image stored")
    return Response(row["image"], media_type="image/webp")


@app.post("/api/v1/recommendations")
def recommendations(data: Recommend, uid: User):
    with database() as db:
        all_garments = [dict(row) for row in db.execute(GARMENTS, (uid,))]
    return recommend(all_garments, data.occasion, [str(x) for x in data.required],
                     [str(x) for x in data.excluded], [c.lower() for c in profile(uid)["colors"]],
                     data.temperature)


def persist_outfit(db, uid, outfit_id, data):
    ids = set(map(str, data.garment_ids))
    if any(str(layer.garment_id) not in ids for layer in data.layers):
        raise HTTPException(422, "Canvas layers must refer to selected garments")
    for gid in ids:
        owned(db, "garments", uid, gid)
    db.execute("insert into outfits(id,user_id,title,canvas) values(?,?,?,?) "
               "on conflict(id) do update set title=excluded.title, canvas=excluded.canvas",
               (outfit_id, uid, data.title.strip(), json.dumps([layer.model_dump(mode="json") for layer in data.layers])))
    db.execute("delete from outfit_items where user_id=? and outfit_id=?", (uid, outfit_id))
    db.executemany("insert into outfit_items values(?,?,?)", [(uid, outfit_id, gid) for gid in ids])
    return {"id": outfit_id}


@app.post("/api/v1/outfits", status_code=201)
def add_outfit(data: Outfit, uid: User):
    with database() as db:
        return persist_outfit(db, uid, str(uuid4()), data)


@app.put("/api/v1/outfits/{oid}")
def update_outfit(oid: UUID, data: Outfit, uid: User):
    with database() as db:
        owned(db, "outfits", uid, oid)
        return persist_outfit(db, uid, str(oid), data)


@app.get("/api/v1/outfits")
def outfits(uid: User):
    with database() as db:
        result = []
        for row in db.execute("select * from outfits where user_id=? order by rowid desc", (uid,)):
            ids = [g[0] for g in db.execute(
                "select garment_id from outfit_items where user_id=? and outfit_id=? order by garment_id",
                (uid, row["id"]),
            )]
            layers = [layer for layer in json.loads(row["canvas"]) if layer["garment_id"] in ids]
            result.append(dict(id=row["id"], title=row["title"], layers=layers, garment_ids=ids))
        return result


@app.post("/api/v1/calendar", status_code=201)
def schedule(data: DayEntry, uid: User):
    with database() as db:
        owned(db, "outfits", uid, data.outfit_id)
        db.execute("insert into calendar values(?,?,?,?) on conflict(user_id,outfit_id,day) do nothing",
                   (str(uuid4()), uid, str(data.outfit_id), data.day.isoformat()))
    return {"ok": True}


@app.get("/api/v1/calendar")
def calendar(uid: User):
    with database() as db:
        return [dict(row) for row in db.execute("""
            select c.id,c.day,c.outfit_id,o.title,
              exists(select 1 from wears w where w.user_id=c.user_id and w.outfit_id=c.outfit_id and w.day=c.day) worn
            from calendar c join outfits o on c.outfit_id=o.id
            where c.user_id=? order by c.day desc
        """, (uid,))]


@app.delete("/api/v1/calendar/{eid}")
def unschedule(eid: UUID, uid: User):
    with database() as db:
        owned(db, "calendar", uid, eid)
        db.execute("delete from calendar where user_id=? and id=?", (uid, str(eid)))
    return {"ok": True}


@app.post("/api/v1/wears", status_code=201)
def mark_worn(data: DayEntry, uid: User):
    if data.day > date.today():
        raise HTTPException(422, "Future outfits cannot be marked as worn")
    oid, wid = str(data.outfit_id), str(uuid4())
    with database() as db:
        owned(db, "outfits", uid, oid)
        inserted = db.execute("insert into wears values(?,?,?,?) on conflict(user_id,outfit_id,day) do nothing",
                              (wid, uid, oid, data.day.isoformat()))
        if inserted.rowcount:
            db.execute("insert into wear_items select ?,user_id,garment_id from outfit_items where user_id=? and outfit_id=?",
                       (wid, uid, oid))
    return {"ok": True}


@app.get("/api/v1/analytics")
def analytics(uid: User):
    with database() as db:
        counts = db.execute("""
            select count(*) as pieces, coalesce(sum(favorite), 0) as favorites,
                   count(case when laundry not in ('clean','ready to wear') then 1 end) as laundry
            from garments where user_id=? and not archived
        """, (uid,)).fetchone()
        utilized = db.execute("""
            select count(distinct wi.garment_id) from wear_items wi join garments g on g.id=wi.garment_id
            where wi.user_id=? and not g.archived
        """, (uid,)).fetchone()[0]
    return {**dict(counts), "outfits": len(outfits(uid)), "utilized": utilized,
            "utilization": round(100 * utilized / counts["pieces"]) if counts["pieces"] else None}
