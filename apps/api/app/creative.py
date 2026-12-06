import json
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .db import database
from .main import Label, User, owned

router = APIRouter(prefix="/api/v1", tags=["creative"])


class Collection(BaseModel):
    title: Label
    notes: str = Field(default="", max_length=4000)
    items: list[UUID] = Field(default_factory=list, max_length=40)


class Board(Collection):
    palette: list[str] = Field(default_factory=list, max_length=8)


class Book(Collection):
    pass


@router.get("/moodboards")
def list_boards(uid: User):
    with database() as db:
        return [
            {"id": row["id"], "title": row["title"], "notes": row["notes"],
             "palette": json.loads(row["palette"]),
             "items": [item[0] for item in db.execute(
                 "select garment_id from board_items where user_id=? and board_id=? order by position",
                 (uid, row["id"]),
             )]}
            for row in db.execute("select * from boards where user_id=? order by rowid desc", (uid,))
        ]


def save_board(uid, bid, data, existing):
    if any(len(color) != 7 or not color.startswith("#") or any(c not in "0123456789abcdefABCDEF" for c in color[1:])
           for color in data.palette):
        raise HTTPException(422, "Palette colors must use six-digit hex values")
    with database() as db:
        if existing:
            owned(db, "boards", uid, bid)
        items = list(dict.fromkeys(map(str, data.items)))
        for gid in items:
            owned(db, "garments", uid, gid)
        db.execute("insert into boards values (?,?,?,?,?) on conflict(id) do update "
                   "set title=excluded.title,notes=excluded.notes,palette=excluded.palette",
                   (bid, uid, data.title, data.notes, json.dumps(data.palette)))
        db.execute("delete from board_items where user_id=? and board_id=?", (uid, bid))
        db.executemany("insert into board_items values (?,?,?,?)",
                       [(uid, bid, gid, index) for index, gid in enumerate(items)])
    return {"id": bid}


@router.post("/moodboards", status_code=201)
def create_board(data: Board, uid: User):
    return save_board(uid, str(uuid4()), data, False)


@router.put("/moodboards/{bid}")
def update_board(bid: UUID, data: Board, uid: User):
    return save_board(uid, str(bid), data, True)


@router.delete("/moodboards/{bid}")
def delete_board(bid: UUID, uid: User):
    with database() as db:
        owned(db, "boards", uid, bid)
        db.execute("delete from boards where user_id=? and id=?", (uid, str(bid)))
    return {"ok": True}


@router.get("/lookbooks")
def list_lookbooks(uid: User):
    with database() as db:
        return [
            {"id": row["id"], "title": row["title"], "notes": row["notes"],
             "items": [item[0] for item in db.execute(
                 "select outfit_id from lookbook_pages where user_id=? and book_id=? order by position",
                 (uid, row["id"]),
             )]}
            for row in db.execute("select * from lookbooks where user_id=? order by rowid desc", (uid,))
        ]


def save_lookbook(uid, bid, data, existing):
    with database() as db:
        if existing:
            owned(db, "lookbooks", uid, bid)
        items = list(dict.fromkeys(map(str, data.items)))
        for oid in items:
            owned(db, "outfits", uid, oid)
        db.execute("insert into lookbooks values (?,?,?,?) on conflict(id) do update "
                   "set title=excluded.title,notes=excluded.notes", (bid, uid, data.title, data.notes))
        db.execute("delete from lookbook_pages where user_id=? and book_id=?", (uid, bid))
        db.executemany("insert into lookbook_pages values (?,?,?,?)",
                       [(uid, bid, oid, index) for index, oid in enumerate(items)])
    return {"id": bid}


@router.post("/lookbooks", status_code=201)
def create_lookbook(data: Book, uid: User):
    return save_lookbook(uid, str(uuid4()), data, False)


@router.put("/lookbooks/{bid}")
def update_lookbook(bid: UUID, data: Book, uid: User):
    return save_lookbook(uid, str(bid), data, True)


@router.delete("/lookbooks/{bid}")
def delete_lookbook(bid: UUID, uid: User):
    with database() as db:
        owned(db, "lookbooks", uid, bid)
        db.execute("delete from lookbooks where user_id=? and id=?", (uid, str(bid)))
    return {"ok": True}
