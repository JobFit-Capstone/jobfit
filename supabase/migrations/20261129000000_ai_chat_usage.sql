-- Backend-only, atomic daily chat reservations. No resume or prompt content.
CREATE TABLE public.ai_usage (
    user_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    usage_day date NOT NULL,
    chat_count integer NOT NULL CHECK (chat_count > 0),
    PRIMARY KEY (user_id, usage_day)
);

ALTER TABLE public.ai_usage ENABLE ROW LEVEL SECURITY;
-- Browser roles cannot reset/increase their own allowance through the Data API.
REVOKE ALL ON TABLE public.ai_usage FROM PUBLIC, anon, authenticated;
