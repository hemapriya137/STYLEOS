import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
create table if not exists trips (
  id text primary key, user_id text not null references accounts(id) on delete cascade,
  destination text not null, starts text not null, ends text not null
);
create index if not exists trips_owner_date on trips(user_id,starts);
create table if not exists packing_items (
  id text primary key, trip_id text not null references trips(id) on delete cascade,
  name text not null, category text not null, packed integer not null default 0,
  available integer not null default 1
);
create index if not exists packing_items_trip on packing_items(trip_id);
create table if not exists accounts (
  id text primary key, email text unique not null, password text not null,
  preferences text not null default '{}', theme text not null default 'atelier'
);
create table if not exists sessions (
  token text primary key, user_id text not null references accounts(id) on delete cascade,
  expires integer not null
);
create index if not exists sessions_by_expiry on sessions(expires);
create table if not exists garments (
  id text primary key, user_id text not null references accounts(id) on delete cascade,
  name text not null, category text not null, color text not null,
  laundry text not null default 'clean', favorite integer not null default 0,
  archived integer not null default 0, notes text not null default '',
  image blob, created text not null default current_timestamp, unique(user_id,id)
);
create index if not exists wardrobe_order on garments(user_id,archived,created,id);
create table if not exists outfits (
  id text primary key, user_id text not null references accounts(id) on delete cascade,
  title text not null, canvas text not null default '{}', unique(user_id,id)
);
create table if not exists outfit_items (
  user_id text not null, outfit_id text not null, garment_id text not null,
  primary key(outfit_id,garment_id),
  foreign key(user_id,outfit_id) references outfits(user_id,id) on delete cascade,
  foreign key(user_id,garment_id) references garments(user_id,id) on delete cascade
);
create table if not exists calendar (
  id text primary key, user_id text not null references accounts(id) on delete cascade,
  outfit_id text not null, day text not null, unique(user_id,outfit_id,day),
  foreign key(user_id,outfit_id) references outfits(user_id,id) on delete cascade
);
create table if not exists wears (
  id text primary key, user_id text not null references accounts(id) on delete cascade,
  outfit_id text not null, day text not null, unique(user_id,outfit_id,day),
  foreign key(user_id,outfit_id) references outfits(user_id,id) on delete cascade
);
create table if not exists wear_items (
  wear_id text not null references wears(id) on delete cascade,
  user_id text not null, garment_id text not null, primary key(wear_id,garment_id),
  foreign key(user_id,garment_id) references garments(user_id,id) on delete cascade
);
create table if not exists boards (
  id text primary key, user_id text not null references accounts(id) on delete cascade,
  title text not null, notes text not null, palette text not null default '[]', unique(user_id,id)
);
create table if not exists board_items (
  user_id text not null, board_id text not null, garment_id text not null, position integer not null,
  primary key(board_id,garment_id),
  foreign key(user_id,board_id) references boards(user_id,id) on delete cascade,
  foreign key(user_id,garment_id) references garments(user_id,id) on delete cascade
);
create table if not exists lookbooks (
  id text primary key, user_id text not null references accounts(id) on delete cascade,
  title text not null, notes text not null, unique(user_id,id)
);
create table if not exists lookbook_pages (
  user_id text not null, book_id text not null, outfit_id text not null, position integer not null,
  primary key(book_id,outfit_id),
  foreign key(user_id,book_id) references lookbooks(user_id,id) on delete cascade,
  foreign key(user_id,outfit_id) references outfits(user_id,id) on delete cascade
);
"""


@contextmanager
def database():
    directory = Path(os.getenv("STYLEOS_DATA_DIR", "data"))
    directory.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(directory / "styleos.db")
    connection.row_factory = sqlite3.Row
    connection.execute("pragma foreign_keys = on")
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def initialize():
    with database() as connection:
        connection.execute("pragma journal_mode = wal")
        connection.executescript(SCHEMA)
