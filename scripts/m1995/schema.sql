CREATE TABLE public.algo_observations (
 slot bigint PRIMARY KEY CHECK (slot % 900000=0 AND slot>=1798315200000 AND slot<1798758000000),
 observed_at timestamptz NOT NULL DEFAULT now() CHECK (observed_at < timestamptz '2026-12-31 23:00:00+00'),
 source_version bigint NOT NULL,
 status text NOT NULL,
 sample jsonb NOT NULL CHECK (jsonb_typeof(sample)='object')
);
REVOKE ALL ON public.algo_observations FROM PUBLIC;
