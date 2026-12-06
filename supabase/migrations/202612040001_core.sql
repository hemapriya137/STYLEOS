create extension if not exists vector with schema extensions;

create table public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  theme text not null default 'atelier' check (theme in ('atelier','midnight','rose','monochrome','sage')),
  preferences jsonb not null default '{}' check (jsonb_typeof(preferences) = 'object'),
  onboarded boolean not null default false,
  created_at timestamptz not null default now()
);
create table public.garments (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  name text not null check (char_length(trim(name)) between 1 and 100),
  category text not null,
  color text not null,
  laundry text not null default 'clean' check (laundry in ('clean','ready to wear','dirty','washing','drying','at dry cleaner','unavailable')),
  favorite boolean not null default false,
  archived boolean not null default false,
  metadata jsonb not null default '{}' check (jsonb_typeof(metadata) = 'object'),
  created_at timestamptz not null default now(),
  unique (owner_id,id)
);
create index garments_owner_active_created on public.garments(owner_id,archived,created_at desc);
create table public.garment_images (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null default auth.uid(),
  garment_id uuid not null,
  object_path text not null unique check (split_part(object_path,'/',1) = owner_id::text),
  variant text not null check (variant in ('original','processed','thumbnail')),
  created_at timestamptz not null default now(),
  foreign key (owner_id,garment_id) references public.garments(owner_id,id) on delete cascade
);
create index garment_images_parent on public.garment_images(owner_id,garment_id);
create table public.outfits (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  title text not null check (char_length(trim(title)) between 1 and 100),
  canvas jsonb not null default '[]' check (jsonb_typeof(canvas) = 'array'),
  created_at timestamptz not null default now(),
  unique (owner_id,id)
);
create table public.outfit_items (
  owner_id uuid not null default auth.uid(),
  outfit_id uuid not null,
  garment_id uuid not null,
  primary key (outfit_id,garment_id),
  foreign key (owner_id,outfit_id) references public.outfits(owner_id,id) on delete cascade,
  foreign key (owner_id,garment_id) references public.garments(owner_id,id) on delete cascade
);
create index outfit_items_owner_garment on public.outfit_items(owner_id,garment_id);
create table public.scheduled_outfits (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null default auth.uid(),
  outfit_id uuid not null,
  day date not null,
  created_at timestamptz not null default now(),
  unique (owner_id,outfit_id,day),
  foreign key (owner_id,outfit_id) references public.outfits(owner_id,id) on delete cascade
);
create index scheduled_outfits_by_day on public.scheduled_outfits(owner_id,day);
create table public.wear_history (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null default auth.uid(),
  outfit_id uuid not null,
  day date not null,
  created_at timestamptz not null default now(),
  unique (owner_id,outfit_id,day),
  unique (owner_id,id),
  foreign key (owner_id,outfit_id) references public.outfits(owner_id,id) on delete cascade
);
create table public.wear_history_items (
  owner_id uuid not null default auth.uid(),
  wear_id uuid not null,
  garment_id uuid not null,
  primary key (wear_id,garment_id),
  foreign key (owner_id,wear_id) references public.wear_history(owner_id,id) on delete cascade,
  foreign key (owner_id,garment_id) references public.garments(owner_id,id) on delete cascade
);
create index wear_history_items_owner_garment on public.wear_history_items(owner_id,garment_id);

alter table public.profiles enable row level security;
revoke all on public.profiles from public, anon, authenticated;
grant select,insert,update,delete on public.profiles to authenticated;
create policy profile_owner on public.profiles for all to authenticated
  using ((select auth.uid()) = id) with check ((select auth.uid()) = id);

do $$
declare
  relation text;
begin
  foreach relation in array array['garments','garment_images','outfits','outfit_items','scheduled_outfits','wear_history','wear_history_items']
  loop
    execute format('alter table public.%I enable row level security', relation);
    execute format('revoke all on public.%I from public, anon, authenticated', relation);
    execute format('grant select,insert,update,delete on public.%I to authenticated', relation);
    execute format('create policy owners on public.%I for all to authenticated
      using ((select auth.uid()) = owner_id) with check ((select auth.uid()) = owner_id)', relation);
  end loop;
end
$$;

insert into storage.buckets(id,name,public,file_size_limit,allowed_mime_types)
values ('wardrobe','wardrobe',false,8388608,array['image/jpeg','image/png','image/webp']);
create policy wardrobe_objects_by_owner on storage.objects for all to authenticated
using (bucket_id = 'wardrobe' and (storage.foldername(name))[1] = (select auth.uid())::text)
with check (bucket_id = 'wardrobe' and (storage.foldername(name))[1] = (select auth.uid())::text);
