create table public.procedures (
  id text primary key,
  category text not null default 'other'
    check (category in ('face', 'body', 'nails', 'wax', 'brows', 'inject', 'other')),
  name text not null check (length(trim(name)) > 0),
  price text not null default '',
  duration text not null default '',
  sort_order integer not null default 0,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.appointments (
  id text primary key,
  procedure_id text references public.procedures(id) on delete set null,
  client_name text not null check (length(trim(client_name)) > 0),
  phone text not null default '',
  service text not null default '',
  appointment_date date not null,
  appointment_time time not null,
  notes text not null default '',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index appointments_start_idx
  on public.appointments (appointment_date, appointment_time);

alter table public.procedures enable row level security;
alter table public.appointments enable row level security;

revoke all on table public.procedures from anon, authenticated;
revoke all on table public.appointments from anon, authenticated;
grant all on table public.procedures to service_role;
grant all on table public.appointments to service_role;
