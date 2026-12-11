-- Run in Supabase SQL Editor.
-- Uses Supabase Auth. Users can read/write only their own assessment rows.

create table if not exists public.assessments (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users(id) on delete cascade,
    symptoms text[] not null default '{}',
    suggestions jsonb not null default '[]'::jsonb,
    emergency_flags text[] not null default '{}',
    created_at timestamptz not null default now()
);

alter table public.assessments enable row level security;

create policy "Users can read own assessments"
on public.assessments for select
to authenticated
using (auth.uid() = user_id);

create policy "Users can insert own assessments"
on public.assessments for insert
to authenticated
with check (auth.uid() = user_id);

create index if not exists assessments_user_created_idx
on public.assessments (user_id, created_at desc);
