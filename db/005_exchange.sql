CREATE TABLE IF NOT EXISTS partner_accounts (
 username text PRIMARY KEY CHECK(username ~ '^[a-z0-9][a-z0-9_.-]{2,63}$'),
 company_id bigint NOT NULL REFERENCES records(id),
 role text NOT NULL CHECK(role IN ('buyer','supplier')),
 password_hash text NOT NULL, active boolean NOT NULL DEFAULT true,
 created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS trade_rfqs (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 buyer_id bigint NOT NULL REFERENCES records(id),
 title text NOT NULL, application text NOT NULL, specification text NOT NULL,
 quantity_kg numeric NOT NULL CHECK(quantity_kg>0),
 destination_country text NOT NULL CHECK(destination_country ~ '^[A-Z]{2}$'),
 deadline date NOT NULL, state text NOT NULL DEFAULT 'open' CHECK(state IN ('open','selected','closed')),
 created_by text NOT NULL REFERENCES partner_accounts(username), created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS trade_invites (
 rfq_id bigint NOT NULL REFERENCES trade_rfqs(id), supplier_id bigint NOT NULL REFERENCES records(id),
 created_at timestamptz NOT NULL DEFAULT now(), PRIMARY KEY(rfq_id,supplier_id)
);
CREATE TABLE IF NOT EXISTS trade_quotes (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, rfq_id bigint NOT NULL, supplier_id bigint NOT NULL,
 currency text NOT NULL CHECK(currency ~ '^[A-Z]{3}$'), price_per_kg numeric NOT NULL CHECK(price_per_kg>0),
 shipping_cost numeric NOT NULL CHECK(shipping_cost>=0), terms text NOT NULL, validity date NOT NULL,
 state text NOT NULL DEFAULT 'offered' CHECK(state IN ('offered','superseded','selected','declined')),
 created_by text NOT NULL REFERENCES partner_accounts(username), created_at timestamptz NOT NULL DEFAULT now(),
 FOREIGN KEY(rfq_id,supplier_id) REFERENCES trade_invites(rfq_id,supplier_id)
);
CREATE UNIQUE INDEX IF NOT EXISTS quote_one_active ON trade_quotes(rfq_id,supplier_id) WHERE state='offered';
CREATE UNIQUE INDEX IF NOT EXISTS quote_one_selected ON trade_quotes(rfq_id) WHERE state='selected';
CREATE TABLE IF NOT EXISTS trade_messages (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, rfq_id bigint NOT NULL, supplier_id bigint NOT NULL,
 sender text NOT NULL REFERENCES partner_accounts(username), body text NOT NULL,
 created_at timestamptz NOT NULL DEFAULT now(),
 FOREIGN KEY(rfq_id,supplier_id) REFERENCES trade_invites(rfq_id,supplier_id)
);
CREATE TABLE IF NOT EXISTS trade_events (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, rfq_id bigint NOT NULL REFERENCES trade_rfqs(id),
 actor text NOT NULL, action text NOT NULL, detail jsonb NOT NULL DEFAULT '{}', created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS trade_buyer ON trade_rfqs(buyer_id,id);
CREATE INDEX IF NOT EXISTS trade_supplier ON trade_invites(supplier_id,rfq_id);
