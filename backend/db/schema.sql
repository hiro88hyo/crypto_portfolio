-- =========================================================
-- 0. 前準備: 拡張機能
-- =========================================================
create extension if not exists "pgcrypto";

-- =========================================================
-- 1. マスタ系テーブル
--    - assets: 通貨 (BTC, ETH, USDT, JPYC, JPY...)
--    - chains: チェーン (bitcoin, ethereum, polygon...)
--    - asset_contracts: チェーン上のトークン情報
-- =========================================================

-- 1-1. assets
create table if not exists public.assets (
  id              bigserial primary key,
  symbol          text not null unique,         -- 'BTC', 'ETH', 'USDT', 'JPYC', 'JPY'
  name            text not null,
  asset_type      text not null,                -- 'crypto', 'stablecoin', 'fiat' など
  tax_label       text,                         -- 税務分類用のラベル（任意）
  coingecko_id    text,                         -- 'bitcoin', 'ethereum', 'tether' ...
  binance_symbol  text,                         -- 'BTCUSDT', 'ETHUSDT' など（任意）
  is_base_fiat    boolean not null default false, -- JPY だけ true にする想定
  created_at      timestamptz not null default now(),

  constraint asset_type_check
    check (asset_type in ('crypto', 'stablecoin', 'fiat'))
);

create index if not exists assets_coingecko_id_idx
  on public.assets (coingecko_id);

create index if not exists assets_binance_symbol_idx
  on public.assets (binance_symbol);


-- 1-2. chains
create table if not exists public.chains (
  id              bigserial primary key,
  slug            text not null unique,         -- 'bitcoin', 'ethereum', 'polygon', 'avalanche'
  name            text not null,
  chain_type      text not null,                -- 'BTC', 'EVM', 'CEX' など
  evm_chain_id    integer,                      -- Ethereum:1, Polygon:137, Avalanche:43114 など
  created_at      timestamptz not null default now()
);

create index if not exists chains_evm_chain_id_idx
  on public.chains (evm_chain_id);

-- 1-3. asset_contracts (チェーンごとのトークン定義)
create table if not exists public.asset_contracts (
  id                bigserial primary key,
  asset_id          bigint not null references public.assets(id) on delete cascade,
  chain_id          bigint not null references public.chains(id) on delete cascade,
  contract_address  text,                       -- ネイティブコインなら NULL
  decimals          integer not null default 18,

  constraint asset_contracts_unique_per_chain
    unique (asset_id, chain_id, contract_address)
);

create index if not exists asset_contracts_chain_addr_idx
  on public.asset_contracts (chain_id, contract_address);


-- =========================================================
-- 2. ユーザー関連テーブル
--    - wallets: ウォレット / CEX アカウント
--    - transactions: 取引（1 on-chain tx / 1 CEX trade / 1 手入力）
--    - transaction_entries: 取引明細（資産ごとの in/out）
-- =========================================================

-- 2-1. wallets
create table if not exists public.wallets (
  id              uuid primary key default gen_random_uuid(),
  user_id         uuid not null references auth.users(id) on delete cascade,
  chain_id        bigint references public.chains(id) on delete set null,
  address         text,                          -- アドレス or CEX アカウントID
  name            text not null,                 -- 表示名
  wallet_type     text not null,                 -- 'onchain', 'cex', 'other'
  cex_name        text,                          -- 'binance', 'bybit' など（CEX のとき）
  is_own          boolean not null default true, -- 将来、自分以外のウォレット区別したい時用
  created_at      timestamptz not null default now(),

  constraint wallet_type_check
    check (wallet_type in ('onchain', 'cex', 'other'))
);

create index if not exists wallets_user_id_idx
  on public.wallets (user_id);

create index if not exists wallets_chain_address_idx
  on public.wallets (chain_id, address);


-- 2-2. transactions
create table if not exists public.transactions (
  id              uuid primary key default gen_random_uuid(),
  user_id         uuid DEFAULT "auth"."uid"() not null references auth.users(id) on delete cascade,

  source          text not null,                 -- 'onchain', 'cex', 'manual'
  chain_id        bigint references public.chains(id) on delete set null,

  tx_hash         text,                          -- onchain の場合
  cex_trade_id    text,                          -- CEX のトレードID等

  executed_at     timestamptz not null,          -- 実行時刻（UTC）

  kind            text,                          -- 'transfer', 'trade', 'bridge', 'reward', 'stake', ...
  note            text,
  raw_data        jsonb,                         -- 同期元の生データ

  created_at      timestamptz not null default now(),

  constraint transactions_source_check
    check (source in ('onchain', 'cex', 'manual'))
);

-- on-chain tx の重複防止（tx_hash が NOT NULL のものだけ一意）
create unique index if not exists transactions_chain_txhash_uidx
  on public.transactions (chain_id, tx_hash)
  where tx_hash is not null;

-- CEX トレードIDの重複防止（必要なら）
create unique index if not exists transactions_source_cex_trade_uidx
  on public.transactions (source, cex_trade_id)
  where cex_trade_id is not null;

create index if not exists transactions_user_executed_idx
  on public.transactions (user_id, executed_at desc);


-- 2-3. transaction_entries (明細)
create table if not exists public.transaction_entries (
  id               uuid primary key default gen_random_uuid(),
  transaction_id   uuid not null references public.transactions(id) on delete cascade,
  wallet_id        uuid references public.wallets(id) on delete set null,

  asset_id         bigint not null references public.assets(id),
  direction        text not null,                -- 'in' or 'out'
  quantity         numeric(32,18) not null,

  role             text not null,                -- 'trade_buy', 'trade_sell', 'transfer', 'fee', 'reward', ...
  is_internal      boolean not null default false, -- 自分ウォレット間の振替なら true
  group_key        text,                         -- 同一トレードをまとめる任意キー

  price_jpy        numeric(20,8),                -- 1 単位あたりの JPY
  amount_jpy       numeric(20,2),                -- quantity * price_jpy

  is_manual        boolean not null default false,
  created_at       timestamptz not null default now(),

  constraint transaction_entries_direction_check
    check (direction in ('in', 'out'))
);

create index if not exists transaction_entries_tx_idx
  on public.transaction_entries (transaction_id);

create index if not exists transaction_entries_wallet_idx
  on public.transaction_entries (wallet_id);

create index if not exists transaction_entries_asset_idx
  on public.transaction_entries (asset_id);

create index if not exists transaction_entries_created_idx
  on public.transaction_entries (created_at desc);


-- =========================================================
-- 3. 価格テーブル
--    - prices: asset × 時刻 の JPY レート
-- =========================================================

create table if not exists public.prices (
  id          bigserial primary key,
  asset_id    bigint not null references public.assets(id),
  quoted_in   bigint not null references public.assets(id), -- JPY の asset_id を入れる
  price       numeric(20,8) not null,                      -- 1 asset = ? JPY
  source      text not null,                               -- 'coingecko', 'binance', 'manual'
  price_at    timestamptz not null,                        -- この時点のレート

  created_at  timestamptz not null default now(),

  constraint prices_positive_price_check
    check (price > 0),

  constraint prices_unique_per_source
    unique (asset_id, quoted_in, source, price_at)
);

create index if not exists prices_asset_time_idx
  on public.prices (asset_id, price_at desc);

create index if not exists prices_asset_quoted_time_idx
  on public.prices (asset_id, quoted_in, price_at desc);


-- =========================================================
-- 4. RLS (Row Level Security) 設定
--    - auth.users の user_id と紐づくテーブルはユーザー毎に isolation
--    - マスタ系は「参照のみ許可」としておく
-- =========================================================

-- 4-1. マスタ系: assets, chains, asset_contracts, prices
--      → 全認証ユーザーに SELECT を許可（INSERT/UPDATE/DELETE は service_role のみ）

alter table public.assets           enable row level security;
alter table public.chains           enable row level security;
alter table public.asset_contracts  enable row level security;
alter table public.prices           enable row level security;

-- assets
do $$
begin
  if not exists (
    select 1 from pg_policies
    where schemaname = 'public'
      and tablename  = 'assets'
      and policyname = 'assets_select_authenticated'
  ) then
    create policy assets_select_authenticated
      on public.assets
      for select
      to authenticated
      using (true);
  end if;
end$$;

-- chains
do $$
begin
  if not exists (
    select 1 from pg_policies
    where schemaname = 'public'
      and tablename  = 'chains'
      and policyname = 'chains_select_authenticated'
  ) then
    create policy chains_select_authenticated
      on public.chains
      for select
      to authenticated
      using (true);
  end if;
end$$;

-- asset_contracts
do $$
begin
  if not exists (
    select 1 from pg_policies
    where schemaname = 'public'
      and tablename  = 'asset_contracts'
      and policyname = 'asset_contracts_select_authenticated'
  ) then
    create policy asset_contracts_select_authenticated
      on public.asset_contracts
      for select
      to authenticated
      using (true);
  end if;
end$$;

-- prices
do $$
begin
  if not exists (
    select 1 from pg_policies
    where schemaname = 'public'
      and tablename  = 'prices'
      and policyname = 'prices_select_authenticated'
  ) then
    create policy prices_select_authenticated
      on public.prices
      for select
      to authenticated
      using (true);
  end if;
end$$;


-- 4-2. ユーザー所有テーブル: wallets, transactions, transaction_entries
--      基本ルール: user_id = auth.uid() のものだけ触れる

alter table public.wallets             enable row level security;
alter table public.transactions        enable row level security;
alter table public.transaction_entries enable row level security;

-- wallets: 自分のウォレットのみ操作可能
do $$
begin
  -- SELECT
  if not exists (
    select 1 from pg_policies
    where schemaname = 'public'
      and tablename  = 'wallets'
      and policyname = 'wallets_select_own'
  ) then
    create policy wallets_select_own
      on public.wallets
      for select
      to authenticated
      using (user_id = auth.uid());
  end if;

  -- INSERT
  if not exists (
    select 1 from pg_policies
    where schemaname = 'public'
      and tablename  = 'wallets'
      and policyname = 'wallets_insert_own'
  ) then
    create policy wallets_insert_own
      on public.wallets
      for insert
      to authenticated
      with check (user_id = auth.uid());
  end if;

  -- UPDATE
  if not exists (
    select 1 from pg_policies
    where schemaname = 'public'
      and tablename  = 'wallets'
      and policyname = 'wallets_update_own'
  ) then
    create policy wallets_update_own
      on public.wallets
      for update
      to authenticated
      using (user_id = auth.uid())
      with check (user_id = auth.uid());
  end if;

  -- DELETE
  if not exists (
    select 1 from pg_policies
    where schemaname = 'public'
      and tablename  = 'wallets'
      and policyname = 'wallets_delete_own'
  ) then
    create policy wallets_delete_own
      on public.wallets
      for delete
      to authenticated
      using (user_id = auth.uid());
  end if;
end$$;


-- transactions: 自分のトランザクションのみ操作可能
do $$
begin
  -- SELECT
  if not exists (
    select 1 from pg_policies
    where schemaname = 'public'
      and tablename  = 'transactions'
      and policyname = 'transactions_select_own'
  ) then
    create policy transactions_select_own
      on public.transactions
      for select
      to authenticated
      using (user_id = auth.uid());
  end if;

  -- INSERT
  if not exists (
    select 1 from pg_policies
    where schemaname = 'public'
      and tablename  = 'transactions'
      and policyname = 'transactions_insert_own'
  ) then
    create policy transactions_insert_own
      on public.transactions
      for insert
      to authenticated
      with check (user_id = auth.uid());
  end if;

  -- UPDATE
  if not exists (
    select 1 from pg_policies
    where schemaname = 'public'
      and tablename  = 'transactions'
      and policyname = 'transactions_update_own'
  ) then
    create policy transactions_update_own
      on public.transactions
      for update
      to authenticated
      using (user_id = auth.uid())
      with check (user_id = auth.uid());
  end if;

  -- DELETE
  if not exists (
    select 1 from pg_policies
    where schemaname = 'public'
      and tablename  = 'transactions'
      and policyname = 'transactions_delete_own'
  ) then
    create policy transactions_delete_own
      on public.transactions
      for delete
      to authenticated
      using (user_id = auth.uid());
  end if;
end$$;


-- transaction_entries: 紐づく transaction.user_id が自分のものだけ操作可能
do $$
begin
  -- SELECT
  if not exists (
    select 1 from pg_policies
    where schemaname = 'public'
      and tablename  = 'transaction_entries'
      and policyname = 'transaction_entries_select_own'
  ) then
    create policy transaction_entries_select_own
      on public.transaction_entries
      for select
      to authenticated
      using (
        exists (
          select 1
          from public.transactions t
          where t.id = transaction_entries.transaction_id
            and t.user_id = auth.uid()
        )
      );
  end if;

  -- INSERT
  if not exists (
    select 1 from pg_policies
    where schemaname = 'public'
      and tablename  = 'transaction_entries'
      and policyname = 'transaction_entries_insert_own'
  ) then
    create policy transaction_entries_insert_own
      on public.transaction_entries
      for insert
      to authenticated
      with check (
        exists (
          select 1
          from public.transactions t
          where t.id = transaction_entries.transaction_id
            and t.user_id = auth.uid()
        )
      );
  end if;

  -- UPDATE
  if not exists (
    select 1 from pg_policies
    where schemaname = 'public'
      and tablename  = 'transaction_entries'
      and policyname = 'transaction_entries_update_own'
  ) then
    create policy transaction_entries_update_own
      on public.transaction_entries
      for update
      to authenticated
      using (
        exists (
          select 1
          from public.transactions t
          where t.id = transaction_entries.transaction_id
            and t.user_id = auth.uid()
        )
      )
      with check (
        exists (
          select 1
          from public.transactions t
          where t.id = transaction_entries.transaction_id
            and t.user_id = auth.uid()
        )
      );
  end if;

  -- DELETE
  if not exists (
    select 1 from pg_policies
    where schemaname = 'public'
      and tablename  = 'transaction_entries'
      and policyname = 'transaction_entries_delete_own'
  ) then
    create policy transaction_entries_delete_own
      on public.transaction_entries
      for delete
      to authenticated
      using (
        exists (
          select 1
          from public.transactions t
          where t.id = transaction_entries.transaction_id
            and t.user_id = auth.uid()
        )
      );
  end if;
end$$;