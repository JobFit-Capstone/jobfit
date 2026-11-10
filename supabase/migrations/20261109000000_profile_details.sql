-- Contact details shown and edited on the profile page. The API validates format;
-- the length checks only guard the table against oversized writes.
alter table profiles
  add column first_name    text check (char_length(first_name) <= 100),
  add column last_name     text check (char_length(last_name) <= 100),
  add column phone         text check (char_length(phone) <= 30),
  add column location      text check (char_length(location) <= 120),
  add column linkedin_url  text check (char_length(linkedin_url) <= 300),
  add column portfolio_url text check (char_length(portfolio_url) <= 300),
  add column updated_at    timestamptz not null default now();
