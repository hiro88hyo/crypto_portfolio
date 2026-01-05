INSERT INTO public.chains (slug, name, chain_type, evm_chain_id)
VALUES
  -- BTC系
  ('bitcoin',   'Bitcoin',           'BTC', NULL),

  -- EVM系 (Layer 1)
  ('ethereum',  'Ethereum',          'EVM', 1),
  ('bsc',       'BNB Smart Chain',   'EVM', 56),
  ('avalanche', 'Avalanche C-Chain', 'EVM', 43114),

  -- EVM系 (Layer 2)
  ('polygon',   'Polygon',           'EVM', 137),
  ('arbitrum',  'Arbitrum One',      'EVM', 42161),

  -- CEX (Centralized Exchange) の例
  ('bitflyer',   'Bitflyer',           'CEX', NULL),
  ('coincheck',  'Coincheck',          'CEX', NULL)

ON CONFLICT (slug)
DO UPDATE SET
  name = EXCLUDED.name,
  chain_type = EXCLUDED.chain_type,
  evm_chain_id = EXCLUDED.evm_chain_id;


-- -----------------------------------------------------------------------------
-- assets テーブルの初期データ投入
-- -----------------------------------------------------------------------------


-- 初期データの投入 (Upsert処理)
INSERT INTO public.assets (symbol, name, asset_type, is_base_fiat, coingecko_id, binance_symbol, tax_label)
VALUES
  -- 法定通貨 (Fiat)
  ('JPY',  'Japanese Yen', 'fiat', true,  'jpy', NULL,      'fiat'),
  ('USD',  'US Dollar',    'fiat', false, 'usd', NULL,      'fiat'),

  -- 暗号資産 (Crypto)
  ('BTC',  'Bitcoin',      'crypto', false, 'bitcoin',       'BTCUSDT',  'crypto_major'),
  ('ETH',  'Ethereum',     'crypto', false, 'ethereum',      'ETHUSDT',  'crypto_major'),
  ('SOL',  'Solana',       'crypto', false, 'solana',        'SOLUSDT',  'crypto_alt'),
  ('MATIC','Polygon',      'crypto', false, 'matic-network', 'MATICUSDT','crypto_alt'),
  ('AVAX', 'Avalanche',    'crypto', false, 'avalanche-2',   'AVAXUSDT', 'crypto_alt'),
  ('BNB',  'BNB',          'crypto', false, 'binancecoin',   'BNBUSDT',  'crypto_major'),

  -- ステーブルコイン (Stablecoin)
  ('USDT', 'Tether',       'stablecoin', false, 'tether',    'BTCUSDT',  'stable_usd'), -- ※USDT自体の価格は1ドルとみなすか、USDT/JPYを参照するかはロジック次第
  ('USDC', 'USD Coin',     'stablecoin', false, 'usd-coin',  'USDCUSDT', 'stable_usd'),
  ('JPYC', 'JPY Coin',     'stablecoin', false, 'jpyc',      'JPYC',       'stable_jpy')

ON CONFLICT (symbol)
DO UPDATE SET
  name = EXCLUDED.name,
  asset_type = EXCLUDED.asset_type,
  is_base_fiat = EXCLUDED.is_base_fiat,
  coingecko_id = EXCLUDED.coingecko_id,
  binance_symbol = EXCLUDED.binance_symbol,
  tax_label = EXCLUDED.tax_label;

WITH data (asset_symbol, chain_slug, address, decimals) AS (
  VALUES
    -- 1. ネイティブコイン (Address is NULL)
    ('BTC',   'bitcoin',   NULL, 8),   -- Bitcoinは8桁
    ('ETH',   'ethereum',  NULL, 18),
    ('ETH',   'arbitrum',  NULL, 18),
    ('MATIC', 'polygon',   NULL, 18),
    ('AVAX',  'avalanche', NULL, 18),
    ('SOL',   'solana',    NULL, 9),   -- Solanaは9桁
    ('BNB',   'bsc',       NULL, 18),  -- BNB

    -- 2. ステーブルコイン (Ethereum Mainnet)
    ('USDT',  'ethereum',  '0xdac17f958d2ee523a2206206994597c13d831ec7', 6), -- USDTは6桁
    ('USDC',  'ethereum',  '0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48', 6), -- USDCは6桁

    -- 3. ステーブルコイン (Polygon PoS)
    ('USDT',  'polygon',   '0xc2132d05d31c914a87c6611c10748aeb04b58e8f', 6),
    ('USDC',  'polygon',   '0x2791bca1f2de4661ed88a30c99a7a9449aa84174', 6), -- USDC.e (Bridged)
    ('JPYC',  'polygon',   '0xE7C3D8C9a439feDe00D2600032D5dB0Be71C3c29', 18), -- JPYC v2
    ('USDT',  'bsc',       '0x9e5AAC1Ba1a2e6aEd6b32689DFcF62A509Ca96f3', 18), -- USDT (BNB)
    ('USDT',  'bsc',       '0x9e5AAC1Ba1a2e6aEd6b32689DFcF62A509Ca96f3', 18), -- USDT (BNB)
    ('USDC',  'bsc',       '0x55d398326f99059fF775485246999027B3197955', 18),  -- USDC (BNB)

    -- 4. ステーブルコイン (Arbitrum One)
    ('USDC',  'arbitrum',  '0xaf88d065e77c8cc2239327c5edb3a432268e5831', 6)

    -- 必要に応じてAvalanche上のUSDTなどを追加
    -- ('USDT',  'avalanche', '0x9702230a8ea53601f5cd2dc00fdbc13d4df4a8c7', 6)
)
INSERT INTO public.asset_contracts (asset_id, chain_id, contract_address, decimals)
SELECT
  a.id,
  c.id,
  d.address,
  d.decimals
FROM
  data d
  JOIN public.assets a ON a.symbol = d.asset_symbol
  JOIN public.chains c ON c.slug = d.chain_slug
ON CONFLICT (asset_id, chain_id, contract_address)
DO UPDATE SET
  decimals = EXCLUDED.decimals;
