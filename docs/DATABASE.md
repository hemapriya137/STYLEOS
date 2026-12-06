# Database

The local runtime uses SQLite with foreign key enforcement and WAL. Accounts own garment, outfit, schedule and creative records. Outfit memberships use composite foreign keys across both ownership and entity IDs. Marking an outfit worn records the pieces in it at the time in the same transaction. Deleting an account cascades through its wardrobe and associated records.

The first Supabase migration contains PostgreSQL ownership-scoped tables, RLS, and a private garment-image bucket. It covers profiles, garments and photos, outfits, planning and wear events. Apply it only to a development Supabase project using the Supabase CLI and validate owner isolation before integrating it. See [Supabase RLS](https://supabase.com/docs/guides/database/postgres/row-level-security). The local runtime stores no data in that project.
