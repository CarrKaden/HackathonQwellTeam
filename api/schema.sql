-- QWELL Ops central database. Idempotent: safe to run on every start.

CREATE TABLE IF NOT EXISTS people (
  id              SERIAL PRIMARY KEY,
  person_ref      TEXT UNIQUE,                 -- e.g. SU-ALEX, P-ALEX, or generated
  first_name      TEXT,
  last_name       TEXT,
  pronouns        TEXT,
  language        TEXT DEFAULT 'en',
  zip             TEXT,
  preferred_contact TEXT,                      -- email | text
  created_at      TIMESTAMPTZ DEFAULT now()
);

-- One person, many ways to reach them. value_norm is lower-cased email or
-- digits-only phone, so "Sam@X.org" and "sam@x.org" are the same person.
CREATE TABLE IF NOT EXISTS contact_points (
  id         SERIAL PRIMARY KEY,
  person_id  INT REFERENCES people(id) ON DELETE CASCADE,
  kind       TEXT CHECK (kind IN ('email','phone')),
  value_raw  TEXT,
  value_norm TEXT UNIQUE
);

-- Consent per purpose. Pausing fundraising appeals never stops program updates.
CREATE TABLE IF NOT EXISTS consents (
  person_id  INT REFERENCES people(id) ON DELETE CASCADE,
  purpose    TEXT CHECK (purpose IN ('fundraising_appeals','program_updates','volunteer_asks','event_invites','direct_reply')),
  status     TEXT CHECK (status IN ('opted_in','paused','opted_out')),
  until      DATE,
  source     TEXT,
  updated_at TIMESTAMPTZ DEFAULT now(),
  PRIMARY KEY (person_id, purpose)
);

-- What a person told us when they offered to help.
CREATE TABLE IF NOT EXISTS signups (
  id                SERIAL PRIMARY KEY,
  person_id         INT REFERENCES people(id) ON DELETE CASCADE,
  channel           TEXT,
  how_to_help       TEXT[],
  skills            TEXT,
  availability_text TEXT,
  minutes_per_week  INT,
  interests         TEXT,
  remote_only       BOOLEAN DEFAULT FALSE,
  access_needs      TEXT,
  notes             TEXT,
  status            TEXT DEFAULT 'new',          -- new | contacted | placed | active | paused | withdrawn
  created_at        TIMESTAMPTZ DEFAULT now()
);

-- Every message that came in, on any entry point, exactly as received.
CREATE TABLE IF NOT EXISTS inbound_events (
  id          SERIAL PRIMARY KEY,
  channel     TEXT NOT NULL,                     -- web | sms | email | gift_notice | platform
  kind        TEXT,                              -- signup | message | gift | opt_out | crisis
  person_id   INT REFERENCES people(id),
  sender      JSONB,
  body        TEXT,
  payload     JSONB,
  handled_as  TEXT,
  received_at TIMESTAMPTZ DEFAULT now()
);

-- Drafts and sent records. Nothing leaves without approved_by.
CREATE TABLE IF NOT EXISTS messages (
  id          SERIAL PRIMARY KEY,
  person_id   INT REFERENCES people(id),
  in_reply_to INT REFERENCES inbound_events(id),
  channel     TEXT,                              -- email | sms
  purpose     TEXT,
  to_addr     TEXT,
  subject     TEXT,
  body        TEXT,
  status      TEXT DEFAULT 'draft',              -- draft | recorded | suppressed | rejected
  approved_by TEXT,
  outbox_id   TEXT,
  note        TEXT,
  created_at  TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS gifts (
  id           SERIAL PRIMARY KEY,
  person_id    INT REFERENCES people(id),
  donor_label  TEXT,
  gift_date    DATE,
  amount       NUMERIC(12,2),
  frequency    TEXT,
  purpose      TEXT,
  reference    TEXT,
  source_text  TEXT,
  status       TEXT DEFAULT 'pending',           -- pending | approved | duplicate | discarded
  duplicate_of INT REFERENCES gifts(id),
  approved_by  TEXT,
  created_at   TIMESTAMPTZ DEFAULT now()
);

-- Things a person must decide: crisis, duplicates, partner routing, exceptions.
CREATE TABLE IF NOT EXISTS review_queue (
  id          SERIAL PRIMARY KEY,
  kind        TEXT,                              -- crisis | duplicate | needs_person | route_to_cro | access_needs
  priority    TEXT DEFAULT 'normal',             -- urgent | normal
  person_id   INT REFERENCES people(id),
  event_id    INT REFERENCES inbound_events(id),
  summary     TEXT,
  status      TEXT DEFAULT 'open',
  resolved_by TEXT,
  created_at  TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS audit_log (
  id      SERIAL PRIMARY KEY,
  at      TIMESTAMPTZ DEFAULT now(),
  actor   TEXT,
  action  TEXT,
  detail  JSONB
);

-- Finished tasks: the record behind "thank you" and "here's a next step".
CREATE TABLE IF NOT EXISTS completions (
  id           SERIAL PRIMARY KEY,
  person_id    INT REFERENCES people(id) ON DELETE CASCADE,
  opp_id       TEXT,
  title        TEXT,
  recorded_by  TEXT,
  completed_at TIMESTAMPTZ DEFAULT now()
);
