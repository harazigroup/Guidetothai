-- guidetothai: Arabic-speaking driver partners (registration + KYC review)
-- Run once on the guidetothai Supabase project (SQL editor or migration).
-- Design: the public form goes through the gtt-driver-apply Edge Function (service role).
-- Anonymous visitors have NO direct access to the table or the storage bucket.
-- Only users listed in public.admins can read applications and view documents.

create table if not exists public.admins (
  user_id uuid primary key references auth.users(id) on delete cascade,
  created_at timestamptz not null default now()
);
alter table public.admins enable row level security;
-- no policies: nobody can read/write admins through the API; add admins from the SQL editor.

create or replace function public.is_admin()
returns boolean
language sql
security definer
stable
set search_path = public
as $$
  select exists (select 1 from public.admins a where a.user_id = auth.uid());
$$;
revoke all on function public.is_admin() from public, anon;
grant execute on function public.is_admin() to authenticated;

create table if not exists public.driver_applications (
  id uuid primary key default gen_random_uuid(),
  ref text not null unique,
  created_at timestamptz not null default now(),
  status text not null default 'pending'
    check (status in ('pending','needs_info','approved','rejected')),
  lang text,
  full_name text not null,
  nationality text,
  phone text not null,            -- WhatsApp number
  email text,
  city text,
  languages text[] not null default '{}',
  experience_years int,
  vehicle_type text,
  vehicle_plate text,
  seats int,
  has_tourist_permit boolean not null default false,
  notes text,
  docs jsonb not null default '{}'::jsonb,   -- { field: "storage/path" }
  consent_at timestamptz not null,
  consent_version text not null,
  review_note text,
  reviewed_at timestamptz,
  reviewed_by uuid references auth.users(id)
);
create index if not exists driver_applications_status_idx on public.driver_applications (status, created_at desc);
create index if not exists driver_applications_phone_idx on public.driver_applications (phone, created_at desc);

alter table public.driver_applications enable row level security;
revoke all on public.driver_applications from anon, authenticated;
grant select on public.driver_applications to authenticated;
grant update (status, review_note, reviewed_at, reviewed_by) on public.driver_applications to authenticated;
grant delete on public.driver_applications to authenticated;

create policy "admins read applications" on public.driver_applications
  for select to authenticated using (public.is_admin());
create policy "admins review applications" on public.driver_applications
  for update to authenticated using (public.is_admin()) with check (public.is_admin());
create policy "admins delete applications" on public.driver_applications
  for delete to authenticated using (public.is_admin());

-- Private bucket for identity and vehicle documents (never public).
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('driver-kyc', 'driver-kyc', false, 6291456,
        array['image/jpeg','image/png','image/webp','application/pdf'])
on conflict (id) do update
  set public = false, file_size_limit = excluded.file_size_limit, allowed_mime_types = excluded.allowed_mime_types;

create policy "admins read kyc files" on storage.objects
  for select to authenticated using (bucket_id = 'driver-kyc' and public.is_admin());
create policy "admins delete kyc files" on storage.objects
  for delete to authenticated using (bucket_id = 'driver-kyc' and public.is_admin());

-- After creating your own login (Authentication → Users → Add user), make yourself an admin:
--   insert into public.admins (user_id) select id from auth.users where email = 'YOUR-EMAIL';
