from datetime import date
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .db import database
from .main import Label, User, owned

router = APIRouter(prefix="/api/v1/trips", tags=["travel"])


class TripInput(BaseModel):
    destination: Label
    starts: date
    ends: date
    outfit_ids: list[UUID] = Field(default_factory=list, max_length=30)


class NewItem(BaseModel):
    name: Label


class PackingStatus(BaseModel):
    packed: bool


@router.get("")
def trips(uid: User):
    with database() as db:
        return [
            {**dict(trip), "items": [dict(item) for item in db.execute(
                """select id,name,category,packed,available from packing_items
                   where trip_id=? order by category,name,id""", (trip["id"],)
            )]}
            for trip in db.execute(
                "select id,destination,starts,ends from trips where user_id=? order by starts,id", (uid,)
            )
        ]


@router.post("", status_code=201)
def create_trip(data: TripInput, uid: User):
    if data.ends < data.starts:
        raise HTTPException(422, "Return date must be on or after departure.")
    tid = str(uuid4())
    with database() as db:
        db.execute("insert into trips values(?,?,?,?,?)",
                   (tid, uid, data.destination, data.starts.isoformat(), data.ends.isoformat()))
        garments = {}
        for oid in set(data.outfit_ids):
            owned(db, "outfits", uid, oid)
            for garment in db.execute("""
                select g.id,g.name,g.category,not g.archived and g.laundry in ('clean','ready to wear') as available
                from outfit_items oi join garments g on g.id=oi.garment_id and g.user_id=oi.user_id
                where oi.user_id=? and oi.outfit_id=?
            """, (uid, str(oid))):
                garments[garment["id"]] = garment
        db.executemany("insert into packing_items(id,trip_id,name,category,available) values(?,?,?,?,?)", [
            (str(uuid4()), tid, g["name"], g["category"], g["available"]) for g in garments.values()
        ])
    return {"id": tid}


@router.post("/{tid}/items", status_code=201)
def add_item(tid: UUID, data: NewItem, uid: User):
    iid = str(uuid4())
    with database() as db:
        owned(db, "trips", uid, tid)
        db.execute("insert into packing_items(id,trip_id,name,category) values(?,?,?,?)",
                   (iid, str(tid), data.name, "Essentials"))
    return {"id": iid}


@router.patch("/{tid}/items/{iid}")
def mark_item(tid: UUID, iid: UUID, data: PackingStatus, uid: User):
    with database() as db:
        owned(db, "trips", uid, tid)
        result = db.execute("update packing_items set packed=? where trip_id=? and id=?",
                            (data.packed, str(tid), str(iid)))
        if not result.rowcount:
            raise HTTPException(404, "Packing item does not exist.")
    return {"ok": True}


@router.delete("/{tid}")
def delete_trip(tid: UUID, uid: User):
    with database() as db:
        owned(db, "trips", uid, tid)
        db.execute("delete from trips where id=? and user_id=?", (str(tid), uid))
    return {"ok": True}
