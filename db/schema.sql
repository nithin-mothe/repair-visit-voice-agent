-- PostgreSQL holds the facts that must never disagree: who, when, which technician.
DROP TABLE IF EXISTS call_responses, schedule, waiting_list, visits, technicians, customers CASCADE;

CREATE TABLE customers (
    id          SERIAL PRIMARY KEY,
    name        TEXT NOT NULL,
    phone       TEXT NOT NULL UNIQUE,
    language    TEXT NOT NULL CHECK (language IN ('en', 'hi')),
    do_not_call BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE technicians (
    id   SERIAL PRIMARY KEY,
    name TEXT NOT NULL
);

-- A visit is the repair job. Its time and technician live in "schedule".
CREATE TABLE visits (
    id                SERIAL PRIMARY KEY,
    customer_id       INT  NOT NULL REFERENCES customers(id),
    visit_date        DATE NOT NULL,
    appliance         TEXT NOT NULL,
    problem           TEXT,
    landmark          TEXT,
    from_waiting_list BOOLEAN NOT NULL DEFAULT FALSE,
    status            TEXT NOT NULL DEFAULT 'booked' CHECK (status IN
        ('booked', 'confirmed', 'cancelled', 'rebook_later', 'human_review'))
);

-- One row = one technician busy in one slot.
-- The PRIMARY KEY is what makes double booking impossible.
CREATE TABLE schedule (
    technician_id INT  NOT NULL REFERENCES technicians(id),
    visit_date    DATE NOT NULL,
    slot          TEXT NOT NULL CHECK (slot IN ('09-11', '11-13', '14-16', '16-18')),
    visit_id      INT  NOT NULL UNIQUE REFERENCES visits(id),
    reason        TEXT NOT NULL,
    PRIMARY KEY (technician_id, visit_date, slot)
);

CREATE TABLE waiting_list (
    id          SERIAL PRIMARY KEY,
    customer_id INT  NOT NULL REFERENCES customers(id),
    appliance   TEXT NOT NULL,
    wanted_slot TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'waiting' CHECK (status IN ('waiting', 'placed'))
);

CREATE TABLE call_responses (
    id         SERIAL PRIMARY KEY,
    visit_id   INT  NOT NULL REFERENCES visits(id),
    attempt    INT  NOT NULL,
    raw_input  TEXT NOT NULL,
    meaning    TEXT NOT NULL CHECK (meaning IN
        ('confirm', 'cancel', 'reschedule', 'no_answer', 'wrong_key', 'spoke')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
