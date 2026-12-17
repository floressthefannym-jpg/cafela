create table if not exists uploads (
  upload_id uuid primary key default gen_random_uuid(),
  filename text,
  kind text,
  uploaded_at timestamptz default now(),
  rows_valid int,
  rows_rejected int
);

create table if not exists orders (
  order_id integer primary key,
  ordered_at timestamp not null,
  sale_date date not null,
  hour smallint,
  status text,
  total_amount numeric,
  discount numeric default 0,
  amount_paid numeric,
  payment_method text,
  branch text,
  is_synthetic boolean default false,
  upload_id uuid references uploads(upload_id)
);

create table if not exists product_monthly (
  id bigserial primary key,
  period_start date not null,
  category text,
  product text,
  units int,
  upload_id uuid references uploads(upload_id)
);

create table if not exists events (
  event_date date primary key,
  event_name text,
  event_type text default 'torneo',
  confirmed boolean default false
);