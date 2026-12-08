-- "Save as default" on the dashboard's Brokers PAT Predictor and Valuation Model tabs (AB, 8 Dec 2026: no gate for the
-- reader, saved for everyone, and the engine publishes at the saved values on its next run).
-- APPLIED 8 Dec 2026 (AB: "Yes, apply and push") as migration sb_input_defaults, without this file's begin / commit.
-- Checked after: the tables and functions exist, the November ones are gone, anon can call the save but cannot
-- write the table or set the hash, and a save answers "Saving is not set up yet" until the hash is set.
--
-- It answers the review of the November Save (sucaanalytics-max/ExchangesDash#91, closed by migration
-- 20261114_sb_pat_save_revoke_anon.sql):
--   * anon could execute the save: the new save function still runs with the publishable key, but it does nothing
--     without a token that only the dashboard's server holds (Vercel env BROKERS_SAVE_TOKEN; its SHA-256 is in
--     private.sb_save_token). Holding the publishable key is no longer enough to save.
--   * a global rate limit: the limit is per broker now (20 Saves in 10 minutes).
--   * Saves rewrote sb_assumptions (including the broker's own rows, with a new source_ref): Saves go to their own
--     table, sb_input_defaults; sb_assumptions is not touched. The engine reads a saved value over the sb_assumptions
--     row of the same key (run_pat.py db_inputs) and names it in the published rule.
--   * the Valuation tab did not read the saved inputs: it saves and reads its own (method weights, ADR basis).
--   * cross-site POSTs: handled in the endpoint (/api/brokers-inputs accepts JSON only, from the dashboard's own origin).
--
-- What it does, step by step:
--   1. Creates public.sb_input_defaults (broker_id, key, value, value_text, saved_at), one row per broker and key, for
--      nine keys only: pat_adr_qoq_growth, pat_mtf_qoq_growth, pat_adr_qoq_growth_fy29, pat_mtf_qoq_growth_fy29,
--      pat_pe ('bear,base,bull'), pat_discount_fwd, pat_discount_today, val_weights ('regression,ratio,adr', adding
--      up to 1) and val_adr_basis ('qtd' or 'dma'). Public read like the other sb_* tables; no API role can write it.
--   2. Adds a section column ('pat' or 'valuation') to public.sb_input_saves, the log of every Save with the values
--      it replaced (0 rows today), so any Save can be undone.
--   3. Creates private.sb_save_token (one row: the SHA-256 of the dashboard's save token, never the token) and
--      private.sb_set_save_token_hash(sha256_hex), run once in the SQL editor; no API role can call it. Only the
--      hash crosses between people: the ExchangesDash owner makes the token, keeps it in their Vercel and sends the
--      hash, which cannot be used to save.
--   4. Creates public.sb_save_input_defaults(broker, section, inputs, token): checks the token, the broker, the
--      section and every value (growth −50 % … +100 % a quarter, P/E above 0 and up to 200, discounts 0 … 100 %,
--      weights 0 … 100 % adding up to more than 0, stored scaled to add up to 1, basis 'qtd' or 'dma'; pat_* keys only
--      in section 'pat', val_* only in 'valuation'), refuses after 20 Saves of the broker in 10 minutes, upserts the
--      rows, logs the Save and returns the broker's saved values. Errors come back as {ok: false, error}.
--      Executable by anon (the endpoint calls it with the publishable key); the token is the gate.
--   5. Drops the November functions public.sb_save_pat_inputs(text, jsonb) (execute already revoked) and
--      public.sb_pat_saved_inputs(text) (nothing reads it).
--   Checked 8 Dec 2026 in a transaction that aborted itself (nothing kept): no token → "not set up"; a good Save of
--   each tab writes its rows and its log line; a wrong token, another tab's key, out-of-range growth, a text growth,
--   an unsaveable key (pat_tax_rate), an unknown broker and a bad basis are refused; no sb_assumptions row changes.
--   The hash setter: shasum's hash of a token matches the database's digest of it; a raw token is refused.
--   Unchanged: every sb_assumptions row (Groww's pat_mtf_qoq_growth included), private.sb_save_attempts.
--
-- After applying (once):
--   the ExchangesDash owner: TOKEN=$(openssl rand -hex 32); put it in Vercel (Production) as BROKERS_SAVE_TOKEN,
--     redeploy, and send AB the output of: printf %s "$TOKEN" | shasum -a 256   (the hash only, never the token)
--   AB, in the SQL editor: select private.sb_set_save_token_hash('<the 64-character hash>');
-- in the SQL editor. Until then every Save answers "Saving is not set up yet".
--
-- Rolling back:
--   drop function public.sb_save_input_defaults(text, text, jsonb, text); drop function private.sb_set_save_token_hash(text);
--   drop table private.sb_save_token; drop table public.sb_input_defaults;
--   alter table public.sb_input_saves drop column section;
--   (the engine then reads sb_assumptions alone, as before; the November functions are in 20261113_*.sql)

begin;

-- 1. the saved values
create table public.sb_input_defaults (
  broker_id  text        not null references public.sb_brokers (broker_id),
  key        text        not null check (key in ('pat_adr_qoq_growth', 'pat_mtf_qoq_growth', 'pat_adr_qoq_growth_fy29',
                                                 'pat_mtf_qoq_growth_fy29', 'pat_pe', 'pat_discount_fwd',
                                                 'pat_discount_today', 'val_weights', 'val_adr_basis')),
  value      numeric,
  value_text text,
  saved_at   timestamptz not null default now(),
  primary key (broker_id, key),
  check ((value is null) <> (value_text is null))
);
comment on table public.sb_input_defaults is
  'Inputs saved as the default on the dashboard (PAT Predictor, Valuation Model). The engine reads each over the sb_assumptions row of the same key. Written only by sb_save_input_defaults.';
alter table public.sb_input_defaults enable row level security;
create policy public_read on public.sb_input_defaults for select to anon, authenticated using (true);
revoke insert, update, delete, truncate on public.sb_input_defaults from anon, authenticated;

-- 2. the log says which tab saved
alter table public.sb_input_saves add column section text;

-- 3. the token
create table private.sb_save_token (
  id         int         primary key default 1 check (id = 1),
  token_hash text        not null,
  set_at     timestamptz not null default now()
);
revoke all on private.sb_save_token from public, anon, authenticated;

create function private.sb_set_save_token_hash(p_hash text)
returns void
language plpgsql
security definer
set search_path = private
as $$
begin
  if p_hash is null or lower(trim(p_hash)) !~ '^[0-9a-f]{64}$' then
    raise exception 'pass the SHA-256 of the token as 64 hex characters (printf %%s "$TOKEN" | shasum -a 256)';
  end if;
  insert into private.sb_save_token (id, token_hash, set_at) values (1, lower(trim(p_hash)), now())
  on conflict (id) do update set token_hash = excluded.token_hash, set_at = excluded.set_at;
end;
$$;
revoke all on function private.sb_set_save_token_hash(text) from public, anon, authenticated;

-- 4. save
create function public.sb_save_input_defaults(p_broker text, p_section text, p_inputs jsonb, p_token text)
returns jsonb
language plpgsql
volatile
security definer
set search_path = public, private, extensions
as $$
declare
  h      text;
  recent int;
  k      text;
  v      jsonb;
  x      numeric;
  arr    numeric[];
  s      numeric;
  clean  jsonb := '{}'::jsonb;
  prev   jsonb;
  growth constant text[] := array['pat_adr_qoq_growth', 'pat_mtf_qoq_growth', 'pat_adr_qoq_growth_fy29', 'pat_mtf_qoq_growth_fy29'];
begin
  select token_hash into h from private.sb_save_token where id = 1;
  if h is null then
    return jsonb_build_object('ok', false, 'error', 'Saving is not set up yet');
  end if;
  if p_token is null or encode(digest(p_token, 'sha256'), 'hex') <> h then
    return jsonb_build_object('ok', false, 'error', 'Not allowed');
  end if;
  if not exists (select 1 from public.sb_brokers where broker_id = p_broker) then
    return jsonb_build_object('ok', false, 'error', 'Unknown broker');
  end if;
  if p_section is null or p_section not in ('pat', 'valuation') then
    return jsonb_build_object('ok', false, 'error', 'Unknown section');
  end if;
  if p_inputs is null or jsonb_typeof(p_inputs) <> 'object' or p_inputs = '{}'::jsonb then
    return jsonb_build_object('ok', false, 'error', 'Nothing to save');
  end if;
  select count(*) into recent from private.sb_save_attempts
  where broker_id = p_broker and ok and at > now() - interval '10 minutes';
  if recent >= 20 then
    return jsonb_build_object('ok', false, 'error', 'Too many saves for this broker: try again in 10 minutes');
  end if;

  begin
    for k, v in select * from jsonb_each(p_inputs) loop
      if (p_section = 'pat') <> (k like 'pat\_%') then
        return jsonb_build_object('ok', false, 'error', format('%s is not an input of this tab', k));
      end if;
      if k = any (growth) or k in ('pat_discount_fwd', 'pat_discount_today') then
        if jsonb_typeof(v) <> 'number' then
          return jsonb_build_object('ok', false, 'error', format('%s needs a number', k));
        end if;
        x := v::text::numeric;
        if (k = any (growth) and x not between -0.5 and 1) or (k not like '%growth%' and x not between 0 and 1) then
          return jsonb_build_object('ok', false, 'error',
            'Out of range: growth −50 % to +100 % a quarter, discounts 0 to 100 %');
        end if;
        clean := clean || jsonb_build_object(k, jsonb_build_object('value', x));
      elsif k in ('pat_pe', 'val_weights') then
        if jsonb_typeof(v) <> 'array' or jsonb_array_length(v) <> 3
           or exists (select 1 from jsonb_array_elements(v) e where jsonb_typeof(e) <> 'number') then
          return jsonb_build_object('ok', false, 'error', format('%s needs three numbers', k));
        end if;
        arr := array(select e::text::numeric from jsonb_array_elements(v) e);
        if k = 'pat_pe' then
          if exists (select 1 from unnest(arr) y where y <= 0 or y > 200) then
            return jsonb_build_object('ok', false, 'error', 'Out of range: P/E above 0 and up to 200');
          end if;
        else
          s := (select sum(y) from unnest(arr) y);
          if exists (select 1 from unnest(arr) y where y < 0 or y > 1) or s <= 0 then
            return jsonb_build_object('ok', false, 'error', 'Out of range: weights 0 to 100 %, adding up to more than 0');
          end if;
          arr := array[round(arr[1] / s, 6), round(arr[2] / s, 6), 1 - round(arr[1] / s, 6) - round(arr[2] / s, 6)];   -- adds up to 1
        end if;
        clean := clean || jsonb_build_object(k, jsonb_build_object('value_text', array_to_string(arr, ',')));
      elsif k = 'val_adr_basis' then
        if v #>> '{}' is null or v #>> '{}' not in ('qtd', 'dma') then
          return jsonb_build_object('ok', false, 'error', 'The ADR basis is qtd or dma');
        end if;
        clean := clean || jsonb_build_object(k, jsonb_build_object('value_text', v #>> '{}'));
      else
        return jsonb_build_object('ok', false, 'error', format('%s cannot be saved', k));
      end if;
    end loop;
  exception when others then
    return jsonb_build_object('ok', false, 'error', 'Values not readable');
  end;

  select coalesce(jsonb_agg(to_jsonb(d) order by d.key), '[]'::jsonb) into prev
  from public.sb_input_defaults d
  where d.broker_id = p_broker and d.key in (select jsonb_object_keys(clean));

  insert into public.sb_input_defaults as t (broker_id, key, value, value_text, saved_at)
  select p_broker, e.key, (e.value ->> 'value')::numeric, e.value ->> 'value_text', now()
  from jsonb_each(clean) e
  on conflict (broker_id, key) do update
    set value = excluded.value, value_text = excluded.value_text, saved_at = excluded.saved_at;

  insert into private.sb_save_attempts (broker_id, ok) values (p_broker, true);
  insert into public.sb_input_saves (broker_id, section, inputs, previous) values (p_broker, p_section, clean, prev);
  return jsonb_build_object('ok', true, 'saved',
    (select coalesce(jsonb_object_agg(d.key, jsonb_build_object('value', d.value, 'value_text', d.value_text, 'saved_at', d.saved_at)), '{}'::jsonb)
     from public.sb_input_defaults d where d.broker_id = p_broker));
end;
$$;
revoke all on function public.sb_save_input_defaults(text, text, jsonb, text) from public;
grant execute on function public.sb_save_input_defaults(text, text, jsonb, text) to anon, authenticated, service_role;

-- 5. the November functions
drop function public.sb_save_pat_inputs(text, jsonb);
drop function public.sb_pat_saved_inputs(text);

commit;
