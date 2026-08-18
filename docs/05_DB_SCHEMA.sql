-- ═══════════════════════════════════════════════════════
-- Thirukural AI Chatbot — Supabase Database Schema
-- Run this in Supabase SQL Editor (once, in order)
-- ═══════════════════════════════════════════════════════

-- Step 1: Enable pgvector
create extension if not exists vector;

-- ── Reference tables ──────────────────────────────────

create table paals (
  id       integer primary key,   -- 1, 2, 3
  name_ta  text not null,
  name_en  text not null
);

insert into paals values
  (1, 'அறத்துப்பால்', 'Arathupal'),
  (2, 'பொருட்பால்',   'Porutpal'),
  (3, 'காமத்துப்பால்', 'Kamathupal');

create table iyals (
  id       integer primary key,
  name_ta  text not null,
  name_en  text not null,
  paal_id  integer references paals(id)
);

insert into iyals values
  (1, 'பாயிரவியல்',  'Payiravial',  1),
  (2, 'இல்லறவியல்',  'Illaravial',  1),
  (3, 'துறவறவியல்',  'Thuravarvial',1),
  (4, 'ஊழியல்',      'Oozhiyal',    1),
  (5, 'அரசியல்',     'Arasiyal',    2),
  (6, 'அங்கவியல்',   'Angaviyal',   2),
  (7, 'ஒழிபியல்',    'Ozhibiyal',   2),
  (8, 'களவியல்',     'Kalviyal',    3),
  (9, 'கற்பியல்',    'Karpiyal',    3);

create table adhikarams (
  id           integer primary key,   -- 1 to 133
  name_ta      text not null,
  name_en      text not null,
  paal_id      integer references paals(id),
  iyal_id      integer references iyals(id),
  start_kural  integer,
  end_kural    integer
);

-- ── Main Kural table ──────────────────────────────────

create table kurals (
  id            integer primary key,   -- 1 to 1330
  line1         text not null,
  line2         text not null,
  line1_roman   text default '',
  line2_roman   text default '',
  meaning_ta    text not null,
  meaning_en    text not null,
  adhikaram_id  integer references adhikarams(id),
  embedding     vector(768),           -- pgvector: nomic-embed-text dim
  tags          text[] default '{}'
);

-- pgvector index for fast similarity search
create index on kurals using ivfflat (embedding vector_cosine_ops)
  with (lists = 100);

-- ── User tables ───────────────────────────────────────

-- Note: Supabase Auth handles the auth.users table automatically.
-- We create a public profiles table that links to it.

create table profiles (
  id         uuid primary key references auth.users(id) on delete cascade,
  email      text unique,
  name       text,
  lang_pref  text default 'ta',
  created_at timestamptz default now()
);

-- Auto-create profile on signup
create or replace function public.handle_new_user()
returns trigger as $$
begin
  insert into public.profiles (id, email)
  values (new.id, new.email);
  return new;
end;
$$ language plpgsql security definer;

create trigger on_auth_user_created
  after insert on auth.users
  for each row execute procedure public.handle_new_user();

-- Saved Kurals
create table saved_kurals (
  user_id   uuid references profiles(id) on delete cascade,
  kural_id  integer references kurals(id) on delete cascade,
  saved_at  timestamptz default now(),
  primary key (user_id, kural_id)
);

-- Chat sessions
create table chat_sessions (
  id         uuid primary key default gen_random_uuid(),
  user_id    uuid references profiles(id) on delete cascade,
  messages   jsonb default '[]',
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

-- ── Row Level Security ────────────────────────────────

alter table kurals         enable row level security;
alter table adhikarams     enable row level security;
alter table paals          enable row level security;
alter table iyals          enable row level security;
alter table profiles       enable row level security;
alter table saved_kurals   enable row level security;
alter table chat_sessions  enable row level security;

-- Kurals: public read, no write (data is seeded by service role)
create policy "Public can read kurals" on kurals
  for select using (true);

create policy "Public can read adhikarams" on adhikarams
  for select using (true);

create policy "Public can read paals" on paals
  for select using (true);

create policy "Public can read iyals" on iyals
  for select using (true);

-- Profiles: users see only their own
create policy "Users can view own profile" on profiles
  for select using (auth.uid() = id);

create policy "Users can update own profile" on profiles
  for update using (auth.uid() = id);

-- Saved Kurals: users see only their own
create policy "Users can view own saved kurals" on saved_kurals
  for select using (auth.uid() = user_id);

create policy "Users can save kurals" on saved_kurals
  for insert with check (auth.uid() = user_id);

create policy "Users can unsave kurals" on saved_kurals
  for delete using (auth.uid() = user_id);

-- Chat sessions: users see only their own
create policy "Users can view own sessions" on chat_sessions
  for select using (auth.uid() = user_id);

create policy "Users can create sessions" on chat_sessions
  for insert with check (auth.uid() = user_id);

-- ── pgvector similarity search function ──────────────

create or replace function match_kurals(
  query_embedding vector(768),
  match_count     int default 5
)
returns table (
  id           int,
  line1        text,
  line2        text,
  meaning_ta   text,
  meaning_en   text,
  adhikaram_id int,
  similarity   float
)
language sql stable
as $$
  select
    k.id, k.line1, k.line2, k.meaning_ta, k.meaning_en, k.adhikaram_id,
    1 - (k.embedding <=> query_embedding) as similarity
  from kurals k
  where k.embedding is not null
  order by k.embedding <=> query_embedding
  limit match_count;
$$;

-- ── Daily Kural helper ────────────────────────────────

create or replace function get_daily_kural()
returns setof kurals
language sql stable
as $$
  select * from kurals
  where id = (
    (extract(doy from current_date)::int % 1330) + 1
  );
$$;
