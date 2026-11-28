-- The resume a user picks on their profile: used for job matching and as the
-- default on the analyze page. NULL means no choice yet, and the API falls back
-- to the newest resume.
--
-- The composite key lets a profile reference only its own resumes, including
-- writes made directly under the "user profile" RLS policy. Deleting the chosen
-- resume clears only active_resume_id, never the profile's id.
alter table resumes
  add constraint resumes_user_id_id_key unique (user_id, id);

alter table profiles
  add column active_resume_id uuid,
  add constraint profiles_active_resume_fkey
    foreign key (id, active_resume_id) references resumes (user_id, id)
    on delete set null (active_resume_id);
