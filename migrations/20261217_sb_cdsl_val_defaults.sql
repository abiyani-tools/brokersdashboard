-- "Save as default" for the CDSL model's target price settings (depository-tracking site, Valuation tab; AB, 17 Dec 2026).
-- APPLIED 17 Dec 2026 (AB: "Yes, do all four") as migration sb_cdsl_val_defaults, without this file's begin / commit.
--
-- AB's choices (17 Dec 2026): one Save button for the target price settings: the P/E discount rate, the SD levels
-- (Base and Bear / Bull per method), the method weights and the band period. The saved values are the default everyone
-- sees when they open the page. Anyone on the page may save (no password), so every Save is range-checked, rate-limited
-- and logged with the values it replaced, and can be undone from the log.
-- Unlike the brokers' sb_input_defaults (migration 20261208, token-gated, engine reads it), nothing in the engine reads
-- these: the target price is display arithmetic in the page (dashboard/js/35-cdsl.js), so the page reads them through
-- /api/cdsl?view=defaults and saves through /api/cdsl-defaults (ExchangesDash). sb_assumptions and sb_cdsl_assumptions
-- are not touched. The brokers mirror copies a fixed list of tables, so it does not pick these up.
--
-- What it does, step by step:
--   1. Creates public.sb_cdsl_val_defaults: one row (id 1) with weights {pe, ps} in % (0 to 100 each, adding up to more
--      than 0), sd_levels {pe: {base, spread}, ps: {base, spread}} (base −2 … +2 SD in steps of 0.5, spread 0.5 … 2 SD in
--      steps of 0.5: the page's two dropdowns), pe_disc (a year, 0 to under 1) and period ('3M' | '6M' | '1Y' | '2Y' |
--      '3Y'), and saved_at. Public read like the other sb_cdsl_* tables; no API role can write it. Empty until the first
--      Save: the page then uses its standard 60 / 40, Mean ± 1 SD, 18 %, 3Y.
--   2. Creates public.sb_cdsl_val_default_saves, the log: every Save with the row it replaced. RLS on and no policy,
--      so no API role can read or write it (read it in the SQL editor).
--   3. Creates public.sb_save_cdsl_val_defaults(p_inputs jsonb): checks every value, refuses after 20 Saves in 10 minutes,
--      upserts the row, logs the Save and returns { ok: true, saved: <the row> }; errors come back as { ok: false, error }.
--      SECURITY DEFINER, executable by anon (the page's endpoint calls it with the publishable key).
--
-- Undo the last Save (SQL editor):
--   update public.sb_cdsl_val_defaults d set weights = p.previous -> 'weights', sd_levels = p.previous -> 'sd_levels',
--     pe_disc = (p.previous ->> 'pe_disc')::numeric, period = p.previous ->> 'period', saved_at = now()
--   from (select previous from public.sb_cdsl_val_default_saves order by id desc limit 1) p where p.previous is not null;
--   (or, if it was the first Save: delete from public.sb_cdsl_val_defaults;)
--
-- Rolling back:
--   drop function public.sb_save_cdsl_val_defaults(jsonb); drop table public.sb_cdsl_val_default_saves;
--   drop table public.sb_cdsl_val_defaults;   (the page then shows the standard settings again)

begin;

-- 1. the saved settings
create table public.sb_cdsl_val_defaults (
  id        int         primary key default 1 check (id = 1),
  weights   jsonb       not null,
  sd_levels jsonb       not null,
  pe_disc   numeric     not null check (pe_disc >= 0 and pe_disc < 1),
  period    text        not null check (period in ('3M', '6M', '1Y', '2Y', '3Y')),
  saved_at  timestamptz not null default now()
);
comment on table public.sb_cdsl_val_defaults is
  'CDSL model target price settings saved as the default on the page (weights %, SD levels, P/E discount rate, band period). Written only by sb_save_cdsl_val_defaults.';
alter table public.sb_cdsl_val_defaults enable row level security;
create policy public_read on public.sb_cdsl_val_defaults for select to anon, authenticated using (true);
revoke insert, update, delete, truncate on public.sb_cdsl_val_defaults from anon, authenticated;

-- 2. the log
create table public.sb_cdsl_val_default_saves (
  id       bigserial   primary key,
  saved_at timestamptz not null default now(),
  saved    jsonb       not null,
  previous jsonb
);
comment on table public.sb_cdsl_val_default_saves is
  'Every Save of sb_cdsl_val_defaults with the row it replaced (null on the first Save), so a Save can be undone.';
alter table public.sb_cdsl_val_default_saves enable row level security;
revoke all on public.sb_cdsl_val_default_saves from anon, authenticated;

-- 3. save
create function public.sb_save_cdsl_val_defaults(p_inputs jsonb)
returns jsonb
language plpgsql
volatile
security definer
set search_path = public
as $$
declare
  w      jsonb;
  lv     jsonb;
  m      text;
  b      numeric;
  sp     numeric;
  wpe    numeric;
  wps    numeric;
  disc   numeric;
  per    text;
  recent int;
  prev   jsonb;
  row_   public.sb_cdsl_val_defaults;
begin
  if p_inputs is null or jsonb_typeof(p_inputs) <> 'object' then
    return jsonb_build_object('ok', false, 'error', 'Nothing to save');
  end if;
  select count(*) into recent from public.sb_cdsl_val_default_saves where saved_at > now() - interval '10 minutes';
  if recent >= 20 then
    return jsonb_build_object('ok', false, 'error', 'Too many saves: try again in 10 minutes');
  end if;

  begin
    w := p_inputs -> 'weights';
    if jsonb_typeof(w) is distinct from 'object' or jsonb_typeof(w -> 'pe') is distinct from 'number' or jsonb_typeof(w -> 'ps') is distinct from 'number' then
      return jsonb_build_object('ok', false, 'error', 'Weights need a number for P/E and for Mcap / Sales');
    end if;
    wpe := (w ->> 'pe')::numeric; wps := (w ->> 'ps')::numeric;
    if wpe not between 0 and 100 or wps not between 0 and 100 or wpe + wps <= 0 then
      return jsonb_build_object('ok', false, 'error', 'Weights are 0 to 100 % each and must add up to more than 0');
    end if;

    lv := p_inputs -> 'sd_levels';
    if jsonb_typeof(lv) is distinct from 'object' then
      return jsonb_build_object('ok', false, 'error', 'SD levels missing');
    end if;
    foreach m in array array['pe', 'ps'] loop
      if jsonb_typeof(lv -> m -> 'base') is distinct from 'number' or jsonb_typeof(lv -> m -> 'spread') is distinct from 'number' then
        return jsonb_build_object('ok', false, 'error', format('SD levels for %s need a base and a spread', m));
      end if;
      b := (lv -> m ->> 'base')::numeric; sp := (lv -> m ->> 'spread')::numeric;
      if b not between -2 and 2 or mod(b * 2, 1) <> 0 or sp not between 0.5 and 2 or mod(sp * 2, 1) <> 0 then
        return jsonb_build_object('ok', false, 'error', 'SD levels: base −2 to +2 SD, spread 0.5 to 2 SD, in steps of 0.5');
      end if;
    end loop;

    if jsonb_typeof(p_inputs -> 'pe_disc') is distinct from 'number' then
      return jsonb_build_object('ok', false, 'error', 'The discount rate needs a number');
    end if;
    disc := (p_inputs ->> 'pe_disc')::numeric;
    if disc < 0 or disc >= 1 then
      return jsonb_build_object('ok', false, 'error', 'The discount rate is 0 to under 100 % a year');
    end if;

    per := p_inputs ->> 'period';
    if per is null or per not in ('3M', '6M', '1Y', '2Y', '3Y') then
      return jsonb_build_object('ok', false, 'error', 'The period is 3M, 6M, 1Y, 2Y or 3Y');
    end if;
  exception when others then
    return jsonb_build_object('ok', false, 'error', 'Values not readable');
  end;

  select to_jsonb(d) - 'id' into prev from public.sb_cdsl_val_defaults d where d.id = 1;

  insert into public.sb_cdsl_val_defaults as t (id, weights, sd_levels, pe_disc, period, saved_at)
  values (1, jsonb_build_object('pe', wpe, 'ps', wps),
          jsonb_build_object('pe', jsonb_build_object('base', (lv -> 'pe' ->> 'base')::numeric, 'spread', (lv -> 'pe' ->> 'spread')::numeric),
                             'ps', jsonb_build_object('base', (lv -> 'ps' ->> 'base')::numeric, 'spread', (lv -> 'ps' ->> 'spread')::numeric)),
          disc, per, now())
  on conflict (id) do update
    set weights = excluded.weights, sd_levels = excluded.sd_levels, pe_disc = excluded.pe_disc, period = excluded.period,
        saved_at = excluded.saved_at
  returning * into row_;

  insert into public.sb_cdsl_val_default_saves (saved, previous) values (to_jsonb(row_) - 'id', prev);
  return jsonb_build_object('ok', true, 'saved', to_jsonb(row_) - 'id');
end;
$$;
revoke all on function public.sb_save_cdsl_val_defaults(jsonb) from public;
grant execute on function public.sb_save_cdsl_val_defaults(jsonb) to anon, authenticated, service_role;

commit;
