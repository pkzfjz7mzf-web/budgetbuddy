-- BudgetBuddy · Einrichtung der Datenbank
-- Läuft im selben Supabase-Projekt wie das Gym-Logbuch. BudgetBuddy legt nur Objekte mit Präfix bb_ an
-- und fasst keine Objekte des Gym-Logbuchs an (sessions, settings, exercises, heartbeat, v_einheiten, v_saetze, keepalive).
-- Einmal komplett im SQL Editor von Supabase ausführen (Run). Mehrfaches Ausführen schadet nicht.

-- 1) Tabellen. Jeder Eintrag ist ein JSON-Dokument in derselben Form wie in der App.
--    Budgetvorlage (id «privat»), Monate (id «privat-JJJJ-MM»), Einstellungen (eine Zeile pro Konto).
create table if not exists public.bb_plans (
  user_id    uuid not null default auth.uid() references auth.users(id) on delete cascade,
  id         text not null,
  data       jsonb not null,
  updated_at timestamptz not null default now(),
  primary key (user_id, id)
);

create table if not exists public.bb_months (
  user_id    uuid not null default auth.uid() references auth.users(id) on delete cascade,
  id         text not null,
  data       jsonb not null,
  updated_at timestamptz not null default now(),
  primary key (user_id, id)
);

create table if not exists public.bb_settings (
  user_id    uuid primary key default auth.uid() references auth.users(id) on delete cascade,
  data       jsonb not null,
  updated_at timestamptz not null default now()
);

-- 2) Zugriffsregeln: Jedes Konto sieht und ändert nur die eigenen Zeilen. Ohne Login ist nichts lesbar.
alter table public.bb_plans    enable row level security;
alter table public.bb_months   enable row level security;
alter table public.bb_settings enable row level security;

drop policy if exists "bb eigene Vorlagen" on public.bb_plans;
create policy "bb eigene Vorlagen" on public.bb_plans
  for all to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

drop policy if exists "bb eigene Monate" on public.bb_months;
create policy "bb eigene Monate" on public.bb_months
  for all to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

drop policy if exists "bb eigene Einstellungen" on public.bb_settings;
create policy "bb eigene Einstellungen" on public.bb_settings
  for all to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

-- 3) Kein Zugriff ohne Login, auch nicht über die Rechte der Rolle anon.
revoke all on public.bb_plans, public.bb_months, public.bb_settings from anon;

-- 4) Kontrolle: Diese Abfrage muss drei Zeilen mit rls = true zeigen.
select relname as tabelle, relrowsecurity as rls
from pg_class
where relnamespace = 'public'::regnamespace and relname in ('bb_plans','bb_months','bb_settings')
order by relname;
