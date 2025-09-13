
create extension if not exists "uuid-ossp";
create extension if not exists "pg_cron";
create type horse_category as enum ('broodmare','racehorse','two_year_old','yearling','foal');

create table if not exists horses (
  id uuid primary key default uuid_generate_v4(),
  user_id uuid not null default auth.uid(),
  name text not null,
  birthdate date,
  category horse_category not null,
  created_at timestamptz default now()
);

create table if not exists vaccine_types (
  id serial primary key,
  code text unique not null,
  label_en text not null,
  label_ja text not null
);

create table if not exists program_templates_default (
  id serial primary key,
  category horse_category not null,
  vaccine_code text not null references vaccine_types(code),
  interval_months int not null,
  booster_days int default 0,
  notes text
);

create table if not exists program_templates (
  id serial primary key,
  user_id uuid not null default auth.uid(),
  category horse_category not null,
  vaccine_code text not null references vaccine_types(code),
  interval_months int not null,
  booster_days int default 0,
  notes text
);

create table if not exists vaccine_records (
  id uuid primary key default uuid_generate_v4(),
  user_id uuid not null default auth.uid(),
  horse_id uuid not null references horses(id) on delete cascade,
  vaccine_code text not null references vaccine_types(code),
  manufacturer text,
  lot_no text,
  latest_date date not null,
  next_date date not null,
  created_at timestamptz default now()
);

alter table horses enable row level security;
alter table vaccine_records enable row level security;
alter table program_templates enable row level security;
alter table vaccine_types enable row level security;
alter table program_templates_default enable row level security;

do $$ begin
  if not exists (select 1 from pg_policies where tablename='horses') then
    create policy "horses owner" on horses for all
      using (user_id = auth.uid()) with check (user_id = auth.uid());
  end if;
  if not exists (select 1 from pg_policies where tablename='vaccine_records') then
    create policy "records owner" on vaccine_records for all
      using (user_id = auth.uid()) with check (user_id = auth.uid());
  end if;
  if not exists (select 1 from pg_policies where tablename='program_templates') then
    create policy "templates owner" on program_templates for all
      using (user_id = auth.uid()) with check (user_id = auth.uid());
  end if;
  if not exists (select 1 from pg_policies where tablename='vaccine_types') then
    create policy "vtypes read" on vaccine_types for select using (true);
  end if;
  if not exists (select 1 from pg_policies where tablename='program_templates_default') then
    create policy "default read" on program_templates_default for select using (true);
  end if;
end $$;
