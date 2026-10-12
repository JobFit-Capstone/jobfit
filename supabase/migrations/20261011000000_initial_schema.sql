create extension if not exists vector with schema extensions;

create table profiles(
  id           uuid primary key references auth.users(id) on delete cascade,
  full_name    text,
  email        text,
  created_at    timestamptz not null default now()
);

create function public.handle_new_user()
returns trigger
language plpgsql
security definer set search_path = ''
as $func$
begin  
  insert into public.profiles (id, email, full_name)
  values (new.id, new.email, new.raw_user_meta_data ->> 'full_name');
  return new;
end;
$func$;

create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

create table resumes(
  id      uuid primary key default gen_random_uuid(),
  user_id   uuid not null references profiles(id) on delete cascade,
  file_name  text,
  raw_text   text not null,
  created_at  timestamptz not null default now()
);

create index on resumes(user_id);

create table resume_sections(
  id    uuid primary key default gen_random_uuid(),
  resume_id  uuid not null references resumes(id) on delete cascade,
  section_type  text not null,
  content    text not null,
  sort_order    int not null default 0
);

create index on resume_sections(resume_id);

create table job_sources(
  id    serial primary key,
  name  text not null unique
);

insert into job_sources(name) values('manual');

create table jobs(
  id      uuid primary key default gen_random_uuid(),
  user_id    uuid not null references profiles(id) on delete cascade,
  source_id    int not null default 1 references job_sources(id),
  title    text not null,
  description   text not null,
  created_at    timestamptz not null default now()
);

create index on jobs(user_id);

create table saved_jobs(
  user_id    uuid not null references profiles(id) on delete cascade,
  job_id    uuid not null references jobs(id) on delete cascade,
  saved_at    timestamptz not null default now(),
  primary key(user_id, job_id)
);

create table skills(
  id    serial primary key,
  name  text not null unique
);

create table resume_skills(
  resume_id    uuid not null references resumes(id) on delete cascade,
  skill_id     int not null references skills(id) on delete cascade,
  primary key(resume_id, skill_id)
);

create table job_skills(
  job_id uuid   not null references jobs(id) on delete cascade,
  skill_id     int not null references skills(id) on delete cascade,
  primary key(job_id, skill_id)
);

create table match_results(
  id    uuid primary key default gen_random_uuid(),
  user_id    uuid not null references profiles(id) on delete cascade,
  resume_id    uuid not null references resumes(id) on delete cascade,
  job_id    uuid not null references jobs(id) on delete cascade,
  overall_score    real not null,
  keyword_score    real,
  semantic_score    real,
  structure_score    real,
  matched_keywords    text[],
  missing_keywords    text[],
  structure_notes    jsonb,
  recommendations    jsonb,
  created_at    timestamptz not null default now()
);

create index on match_results(user_id);

create table embeddings(
  id    uuid primary key default gen_random_uuid(),
  resume_id    uuid references resumes(id) on delete cascade,
  job_id    uuid references jobs(id) on delete cascade,
  model    text not null,
  embedding    extensions.vector(1024) not null,
  created_at    timestamptz not null default now(),
  check  (num_nonnulls(resume_id, job_id) =1)
);

create index on embeddings (resume_id);
create index on embeddings(job_id);

-- Row level Security
alter table profiles    enable row level security;
alter table resumes      enable row level security;
alter table resume_sections    enable row level security;
alter table job_sources    enable row level security;
alter table jobs    enable row level security;
alter table saved_jobs    enable row level security;
alter table skills    enable row level security;
alter table resume_skills    enable row level security;
alter table job_skills    enable row level security;
alter table match_results    enable row level security;
alter table embeddings    enable row level security;

create policy "user profile" on profiles
  for all using (id=auth.uid());

create policy "user resumes" on resumes
  for all using (user_id=auth.uid());

create policy "user jobs" on jobs
  for all using(user_id=auth.uid());

create policy"user match results" on match_results
  for select using (user_id=auth.uid());

create policy "user resume sections" on resume_sections
  for all using (resume_id in(select id from resumes where user_id=auth.uid()));

create policy "user resume skills" on resume_skills
  for all using(resume_id in(select id from resumes where user_id=auth.uid()));

create policy "user job skills" on job_skills
  for all using(job_id in(select id from jobs where user_id=auth.uid()));

create policy "user embeddings" on embeddings
  for select using(resume_id in(select id from resumes where user_id=auth.uid())
                  or job_id in(select id from jobs where user_id=auth.uid())
  );

create policy "user saved jobs" on saved_jobs
  for all using (user_id=auth.uid());

create policy "read skills" on skills
  for select to authenticated using (true);

create policy "read job sources" on job_sources
  for select to authenticated using (true);


  
