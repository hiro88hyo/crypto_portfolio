SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;
COMMENT ON SCHEMA "public" IS 'standard public schema';
CREATE EXTENSION IF NOT EXISTS "pg_graphql" WITH SCHEMA "graphql";
CREATE EXTENSION IF NOT EXISTS "pg_stat_statements" WITH SCHEMA "extensions";
CREATE EXTENSION IF NOT EXISTS "pgcrypto" WITH SCHEMA "extensions";
CREATE EXTENSION IF NOT EXISTS "supabase_vault" WITH SCHEMA "vault";
CREATE EXTENSION IF NOT EXISTS "uuid-ossp" WITH SCHEMA "extensions";
CREATE OR REPLACE FUNCTION "public"."update_updated_at_column"() RETURNS "trigger"
    LANGUAGE "plpgsql"
    AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$;
ALTER FUNCTION "public"."update_updated_at_column"() OWNER TO "postgres";
SET default_tablespace = '';
SET default_table_access_method = "heap";
CREATE TABLE IF NOT EXISTS "public"."asset_contracts" (
    "id" bigint NOT NULL,
    "asset_id" bigint NOT NULL,
    "chain_id" bigint NOT NULL,
    "contract_address" "text",
    "decimals" integer DEFAULT 18 NOT NULL
);
ALTER TABLE "public"."asset_contracts" OWNER TO "postgres";
CREATE SEQUENCE IF NOT EXISTS "public"."asset_contracts_id_seq"
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;
ALTER SEQUENCE "public"."asset_contracts_id_seq" OWNER TO "postgres";
ALTER SEQUENCE "public"."asset_contracts_id_seq" OWNED BY "public"."asset_contracts"."id";
CREATE TABLE IF NOT EXISTS "public"."assets" (
    "id" bigint NOT NULL,
    "symbol" "text" NOT NULL,
    "name" "text" NOT NULL,
    "asset_type" "text" NOT NULL,
    "tax_label" "text",
    "coingecko_id" "text",
    "binance_symbol" "text",
    "is_base_fiat" boolean DEFAULT false NOT NULL,
    "created_at" timestamp with time zone DEFAULT "now"() NOT NULL,
    CONSTRAINT "asset_type_check" CHECK (("asset_type" = ANY (ARRAY['crypto'::"text", 'stablecoin'::"text", 'fiat'::"text"])))
);
ALTER TABLE "public"."assets" OWNER TO "postgres";
CREATE SEQUENCE IF NOT EXISTS "public"."assets_id_seq"
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;
ALTER SEQUENCE "public"."assets_id_seq" OWNER TO "postgres";
ALTER SEQUENCE "public"."assets_id_seq" OWNED BY "public"."assets"."id";
CREATE TABLE IF NOT EXISTS "public"."chains" (
    "id" bigint NOT NULL,
    "slug" "text" NOT NULL,
    "name" "text" NOT NULL,
    "chain_type" "text" NOT NULL,
    "evm_chain_id" integer,
    "created_at" timestamp with time zone DEFAULT "now"() NOT NULL
);
ALTER TABLE "public"."chains" OWNER TO "postgres";
CREATE SEQUENCE IF NOT EXISTS "public"."chains_id_seq"
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;
ALTER SEQUENCE "public"."chains_id_seq" OWNER TO "postgres";
ALTER SEQUENCE "public"."chains_id_seq" OWNED BY "public"."chains"."id";
CREATE TABLE IF NOT EXISTS "public"."prices" (
    "id" bigint NOT NULL,
    "asset_id" bigint NOT NULL,
    "quoted_in" bigint NOT NULL,
    "price" numeric(20,8) NOT NULL,
    "source" "text" NOT NULL,
    "price_at" timestamp with time zone NOT NULL,
    "created_at" timestamp with time zone DEFAULT "now"() NOT NULL,
    CONSTRAINT "prices_positive_price_check" CHECK (("price" > (0)::numeric))
);
ALTER TABLE "public"."prices" OWNER TO "postgres";
CREATE SEQUENCE IF NOT EXISTS "public"."prices_id_seq"
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;
ALTER SEQUENCE "public"."prices_id_seq" OWNER TO "postgres";
ALTER SEQUENCE "public"."prices_id_seq" OWNED BY "public"."prices"."id";
CREATE TABLE IF NOT EXISTS "public"."transaction_entries" (
    "id" "uuid" DEFAULT "gen_random_uuid"() NOT NULL,
    "transaction_id" "uuid" NOT NULL,
    "wallet_id" "uuid",
    "asset_id" bigint NOT NULL,
    "direction" "text" NOT NULL,
    "quantity" numeric(32,18) NOT NULL,
    "role" "text" NOT NULL,
    "is_internal" boolean DEFAULT false NOT NULL,
    "group_key" "text",
    "price_jpy" numeric(20,8),
    "amount_jpy" numeric(20,2),
    "is_manual" boolean DEFAULT false NOT NULL,
    "created_at" timestamp with time zone DEFAULT "now"() NOT NULL,
    CONSTRAINT "transaction_entries_direction_check" CHECK (("direction" = ANY (ARRAY['in'::"text", 'out'::"text"])))
);
ALTER TABLE "public"."transaction_entries" OWNER TO "postgres";
CREATE TABLE IF NOT EXISTS "public"."transactions" (
    "id" "uuid" DEFAULT "gen_random_uuid"() NOT NULL,
    "user_id" "uuid" NOT NULL,
    "source" "text" NOT NULL,
    "chain_id" bigint,
    "tx_hash" "text",
    "cex_trade_id" "text",
    "executed_at" timestamp with time zone NOT NULL,
    "kind" "text",
    "note" "text",
    "raw_data" "jsonb",
    "created_at" timestamp with time zone DEFAULT "now"() NOT NULL,
    CONSTRAINT "transactions_source_check" CHECK (("source" = ANY (ARRAY['onchain'::"text", 'cex'::"text", 'manual'::"text"])))
);
ALTER TABLE "public"."transactions" OWNER TO "postgres";
CREATE TABLE IF NOT EXISTS "public"."wallets" (
    "id" "uuid" DEFAULT "gen_random_uuid"() NOT NULL,
    "user_id" "uuid" NOT NULL,
    "chain_id" bigint,
    "address" "text",
    "name" "text" NOT NULL,
    "wallet_type" "text" NOT NULL,
    "cex_name" "text",
    "is_own" boolean DEFAULT true NOT NULL,
    "created_at" timestamp with time zone DEFAULT "now"() NOT NULL,
    CONSTRAINT "wallet_type_check" CHECK (("wallet_type" = ANY (ARRAY['onchain'::"text", 'cex'::"text", 'other'::"text"])))
);
ALTER TABLE "public"."wallets" OWNER TO "postgres";
ALTER TABLE ONLY "public"."asset_contracts" ALTER COLUMN "id" SET DEFAULT "nextval"('"public"."asset_contracts_id_seq"'::"regclass");
ALTER TABLE ONLY "public"."assets" ALTER COLUMN "id" SET DEFAULT "nextval"('"public"."assets_id_seq"'::"regclass");
ALTER TABLE ONLY "public"."chains" ALTER COLUMN "id" SET DEFAULT "nextval"('"public"."chains_id_seq"'::"regclass");
ALTER TABLE ONLY "public"."prices" ALTER COLUMN "id" SET DEFAULT "nextval"('"public"."prices_id_seq"'::"regclass");
ALTER TABLE ONLY "public"."asset_contracts"
    ADD CONSTRAINT "asset_contracts_pkey" PRIMARY KEY ("id");
ALTER TABLE ONLY "public"."asset_contracts"
    ADD CONSTRAINT "asset_contracts_unique_per_chain" UNIQUE ("asset_id", "chain_id", "contract_address");
ALTER TABLE ONLY "public"."assets"
    ADD CONSTRAINT "assets_pkey" PRIMARY KEY ("id");
ALTER TABLE ONLY "public"."assets"
    ADD CONSTRAINT "assets_symbol_key" UNIQUE ("symbol");
ALTER TABLE ONLY "public"."chains"
    ADD CONSTRAINT "chains_pkey" PRIMARY KEY ("id");
ALTER TABLE ONLY "public"."chains"
    ADD CONSTRAINT "chains_slug_key" UNIQUE ("slug");
ALTER TABLE ONLY "public"."prices"
    ADD CONSTRAINT "prices_pkey" PRIMARY KEY ("id");
ALTER TABLE ONLY "public"."prices"
    ADD CONSTRAINT "prices_unique_per_source" UNIQUE ("asset_id", "quoted_in", "source", "price_at");
ALTER TABLE ONLY "public"."transaction_entries"
    ADD CONSTRAINT "transaction_entries_pkey" PRIMARY KEY ("id");
ALTER TABLE ONLY "public"."transactions"
    ADD CONSTRAINT "transactions_pkey" PRIMARY KEY ("id");
ALTER TABLE ONLY "public"."wallets"
    ADD CONSTRAINT "wallets_pkey" PRIMARY KEY ("id");
CREATE INDEX "asset_contracts_chain_addr_idx" ON "public"."asset_contracts" USING "btree" ("chain_id", "contract_address");
CREATE INDEX "assets_binance_symbol_idx" ON "public"."assets" USING "btree" ("binance_symbol");
CREATE INDEX "assets_coingecko_id_idx" ON "public"."assets" USING "btree" ("coingecko_id");
CREATE INDEX "chains_evm_chain_id_idx" ON "public"."chains" USING "btree" ("evm_chain_id");
CREATE INDEX "prices_asset_quoted_time_idx" ON "public"."prices" USING "btree" ("asset_id", "quoted_in", "price_at" DESC);
CREATE INDEX "prices_asset_time_idx" ON "public"."prices" USING "btree" ("asset_id", "price_at" DESC);
CREATE INDEX "transaction_entries_asset_idx" ON "public"."transaction_entries" USING "btree" ("asset_id");
CREATE INDEX "transaction_entries_created_idx" ON "public"."transaction_entries" USING "btree" ("created_at" DESC);
CREATE INDEX "transaction_entries_tx_idx" ON "public"."transaction_entries" USING "btree" ("transaction_id");
CREATE INDEX "transaction_entries_wallet_idx" ON "public"."transaction_entries" USING "btree" ("wallet_id");
CREATE UNIQUE INDEX "transactions_chain_txhash_uidx" ON "public"."transactions" USING "btree" ("chain_id", "tx_hash") WHERE ("tx_hash" IS NOT NULL);
CREATE UNIQUE INDEX "transactions_source_cex_trade_uidx" ON "public"."transactions" USING "btree" ("source", "cex_trade_id") WHERE ("cex_trade_id" IS NOT NULL);
CREATE INDEX "transactions_user_executed_idx" ON "public"."transactions" USING "btree" ("user_id", "executed_at" DESC);
CREATE INDEX "wallets_chain_address_idx" ON "public"."wallets" USING "btree" ("chain_id", "address");
CREATE INDEX "wallets_user_id_idx" ON "public"."wallets" USING "btree" ("user_id");
ALTER TABLE ONLY "public"."asset_contracts"
    ADD CONSTRAINT "asset_contracts_asset_id_fkey" FOREIGN KEY ("asset_id") REFERENCES "public"."assets"("id") ON DELETE CASCADE;
ALTER TABLE ONLY "public"."asset_contracts"
    ADD CONSTRAINT "asset_contracts_chain_id_fkey" FOREIGN KEY ("chain_id") REFERENCES "public"."chains"("id") ON DELETE CASCADE;
ALTER TABLE ONLY "public"."prices"
    ADD CONSTRAINT "prices_asset_id_fkey" FOREIGN KEY ("asset_id") REFERENCES "public"."assets"("id");
ALTER TABLE ONLY "public"."prices"
    ADD CONSTRAINT "prices_quoted_in_fkey" FOREIGN KEY ("quoted_in") REFERENCES "public"."assets"("id");
ALTER TABLE ONLY "public"."transaction_entries"
    ADD CONSTRAINT "transaction_entries_asset_id_fkey" FOREIGN KEY ("asset_id") REFERENCES "public"."assets"("id");
ALTER TABLE ONLY "public"."transaction_entries"
    ADD CONSTRAINT "transaction_entries_transaction_id_fkey" FOREIGN KEY ("transaction_id") REFERENCES "public"."transactions"("id") ON DELETE CASCADE;
ALTER TABLE ONLY "public"."transaction_entries"
    ADD CONSTRAINT "transaction_entries_wallet_id_fkey" FOREIGN KEY ("wallet_id") REFERENCES "public"."wallets"("id") ON DELETE SET NULL;
ALTER TABLE ONLY "public"."transactions"
    ADD CONSTRAINT "transactions_chain_id_fkey" FOREIGN KEY ("chain_id") REFERENCES "public"."chains"("id") ON DELETE SET NULL;
ALTER TABLE ONLY "public"."transactions"
    ADD CONSTRAINT "transactions_user_id_fkey" FOREIGN KEY ("user_id") REFERENCES "auth"."users"("id") ON DELETE CASCADE;
ALTER TABLE ONLY "public"."wallets"
    ADD CONSTRAINT "wallets_chain_id_fkey" FOREIGN KEY ("chain_id") REFERENCES "public"."chains"("id") ON DELETE SET NULL;
ALTER TABLE ONLY "public"."wallets"
    ADD CONSTRAINT "wallets_user_id_fkey" FOREIGN KEY ("user_id") REFERENCES "auth"."users"("id") ON DELETE CASCADE;
ALTER TABLE "public"."asset_contracts" ENABLE ROW LEVEL SECURITY;
CREATE POLICY "asset_contracts_select_authenticated" ON "public"."asset_contracts" FOR SELECT TO "authenticated" USING (true);
ALTER TABLE "public"."assets" ENABLE ROW LEVEL SECURITY;
CREATE POLICY "assets_select_authenticated" ON "public"."assets" FOR SELECT TO "authenticated" USING (true);
ALTER TABLE "public"."chains" ENABLE ROW LEVEL SECURITY;
CREATE POLICY "chains_select_authenticated" ON "public"."chains" FOR SELECT TO "authenticated" USING (true);
ALTER TABLE "public"."prices" ENABLE ROW LEVEL SECURITY;
CREATE POLICY "prices_select_authenticated" ON "public"."prices" FOR SELECT TO "authenticated" USING (true);
ALTER TABLE "public"."transaction_entries" ENABLE ROW LEVEL SECURITY;
CREATE POLICY "transaction_entries_delete_own" ON "public"."transaction_entries" FOR DELETE TO "authenticated" USING ((EXISTS ( SELECT 1
   FROM "public"."transactions" "t"
  WHERE (("t"."id" = "transaction_entries"."transaction_id") AND ("t"."user_id" = "auth"."uid"())))));
CREATE POLICY "transaction_entries_insert_own" ON "public"."transaction_entries" FOR INSERT TO "authenticated" WITH CHECK ((EXISTS ( SELECT 1
   FROM "public"."transactions" "t"
  WHERE (("t"."id" = "transaction_entries"."transaction_id") AND ("t"."user_id" = "auth"."uid"())))));
CREATE POLICY "transaction_entries_select_own" ON "public"."transaction_entries" FOR SELECT TO "authenticated" USING ((EXISTS ( SELECT 1
   FROM "public"."transactions" "t"
  WHERE (("t"."id" = "transaction_entries"."transaction_id") AND ("t"."user_id" = "auth"."uid"())))));
CREATE POLICY "transaction_entries_update_own" ON "public"."transaction_entries" FOR UPDATE TO "authenticated" USING ((EXISTS ( SELECT 1
   FROM "public"."transactions" "t"
  WHERE (("t"."id" = "transaction_entries"."transaction_id") AND ("t"."user_id" = "auth"."uid"()))))) WITH CHECK ((EXISTS ( SELECT 1
   FROM "public"."transactions" "t"
  WHERE (("t"."id" = "transaction_entries"."transaction_id") AND ("t"."user_id" = "auth"."uid"())))));
ALTER TABLE "public"."transactions" ENABLE ROW LEVEL SECURITY;
CREATE POLICY "transactions_delete_own" ON "public"."transactions" FOR DELETE TO "authenticated" USING (("user_id" = "auth"."uid"()));
CREATE POLICY "transactions_insert_own" ON "public"."transactions" FOR INSERT TO "authenticated" WITH CHECK (("user_id" = "auth"."uid"()));
CREATE POLICY "transactions_select_own" ON "public"."transactions" FOR SELECT TO "authenticated" USING (("user_id" = "auth"."uid"()));
CREATE POLICY "transactions_update_own" ON "public"."transactions" FOR UPDATE TO "authenticated" USING (("user_id" = "auth"."uid"())) WITH CHECK (("user_id" = "auth"."uid"()));
ALTER TABLE "public"."wallets" ENABLE ROW LEVEL SECURITY;
CREATE POLICY "wallets_delete_own" ON "public"."wallets" FOR DELETE TO "authenticated" USING (("user_id" = "auth"."uid"()));
CREATE POLICY "wallets_insert_own" ON "public"."wallets" FOR INSERT TO "authenticated" WITH CHECK (("user_id" = "auth"."uid"()));
CREATE POLICY "wallets_select_own" ON "public"."wallets" FOR SELECT TO "authenticated" USING (("user_id" = "auth"."uid"()));
CREATE POLICY "wallets_update_own" ON "public"."wallets" FOR UPDATE TO "authenticated" USING (("user_id" = "auth"."uid"())) WITH CHECK (("user_id" = "auth"."uid"()));
ALTER PUBLICATION "supabase_realtime" OWNER TO "postgres";
GRANT USAGE ON SCHEMA "public" TO "postgres";
GRANT USAGE ON SCHEMA "public" TO "anon";
GRANT USAGE ON SCHEMA "public" TO "authenticated";
GRANT USAGE ON SCHEMA "public" TO "service_role";
GRANT ALL ON FUNCTION "public"."update_updated_at_column"() TO "anon";
GRANT ALL ON FUNCTION "public"."update_updated_at_column"() TO "authenticated";
GRANT ALL ON FUNCTION "public"."update_updated_at_column"() TO "service_role";
GRANT ALL ON TABLE "public"."asset_contracts" TO "anon";
GRANT ALL ON TABLE "public"."asset_contracts" TO "authenticated";
GRANT ALL ON TABLE "public"."asset_contracts" TO "service_role";
GRANT ALL ON SEQUENCE "public"."asset_contracts_id_seq" TO "anon";
GRANT ALL ON SEQUENCE "public"."asset_contracts_id_seq" TO "authenticated";
GRANT ALL ON SEQUENCE "public"."asset_contracts_id_seq" TO "service_role";
GRANT ALL ON TABLE "public"."assets" TO "anon";
GRANT ALL ON TABLE "public"."assets" TO "authenticated";
GRANT ALL ON TABLE "public"."assets" TO "service_role";
GRANT ALL ON SEQUENCE "public"."assets_id_seq" TO "anon";
GRANT ALL ON SEQUENCE "public"."assets_id_seq" TO "authenticated";
GRANT ALL ON SEQUENCE "public"."assets_id_seq" TO "service_role";
GRANT ALL ON TABLE "public"."chains" TO "anon";
GRANT ALL ON TABLE "public"."chains" TO "authenticated";
GRANT ALL ON TABLE "public"."chains" TO "service_role";
GRANT ALL ON SEQUENCE "public"."chains_id_seq" TO "anon";
GRANT ALL ON SEQUENCE "public"."chains_id_seq" TO "authenticated";
GRANT ALL ON SEQUENCE "public"."chains_id_seq" TO "service_role";
GRANT ALL ON TABLE "public"."prices" TO "anon";
GRANT ALL ON TABLE "public"."prices" TO "authenticated";
GRANT ALL ON TABLE "public"."prices" TO "service_role";
GRANT ALL ON SEQUENCE "public"."prices_id_seq" TO "anon";
GRANT ALL ON SEQUENCE "public"."prices_id_seq" TO "authenticated";
GRANT ALL ON SEQUENCE "public"."prices_id_seq" TO "service_role";
GRANT ALL ON TABLE "public"."transaction_entries" TO "anon";
GRANT ALL ON TABLE "public"."transaction_entries" TO "authenticated";
GRANT ALL ON TABLE "public"."transaction_entries" TO "service_role";
GRANT ALL ON TABLE "public"."transactions" TO "anon";
GRANT ALL ON TABLE "public"."transactions" TO "authenticated";
GRANT ALL ON TABLE "public"."transactions" TO "service_role";
GRANT ALL ON TABLE "public"."wallets" TO "anon";
GRANT ALL ON TABLE "public"."wallets" TO "authenticated";
GRANT ALL ON TABLE "public"."wallets" TO "service_role";
ALTER DEFAULT PRIVILEGES FOR ROLE "postgres" IN SCHEMA "public" GRANT ALL ON SEQUENCES TO "postgres";
ALTER DEFAULT PRIVILEGES FOR ROLE "postgres" IN SCHEMA "public" GRANT ALL ON SEQUENCES TO "anon";
ALTER DEFAULT PRIVILEGES FOR ROLE "postgres" IN SCHEMA "public" GRANT ALL ON SEQUENCES TO "authenticated";
ALTER DEFAULT PRIVILEGES FOR ROLE "postgres" IN SCHEMA "public" GRANT ALL ON SEQUENCES TO "service_role";
ALTER DEFAULT PRIVILEGES FOR ROLE "postgres" IN SCHEMA "public" GRANT ALL ON FUNCTIONS TO "postgres";
ALTER DEFAULT PRIVILEGES FOR ROLE "postgres" IN SCHEMA "public" GRANT ALL ON FUNCTIONS TO "anon";
ALTER DEFAULT PRIVILEGES FOR ROLE "postgres" IN SCHEMA "public" GRANT ALL ON FUNCTIONS TO "authenticated";
ALTER DEFAULT PRIVILEGES FOR ROLE "postgres" IN SCHEMA "public" GRANT ALL ON FUNCTIONS TO "service_role";
ALTER DEFAULT PRIVILEGES FOR ROLE "postgres" IN SCHEMA "public" GRANT ALL ON TABLES TO "postgres";
ALTER DEFAULT PRIVILEGES FOR ROLE "postgres" IN SCHEMA "public" GRANT ALL ON TABLES TO "anon";
ALTER DEFAULT PRIVILEGES FOR ROLE "postgres" IN SCHEMA "public" GRANT ALL ON TABLES TO "authenticated";
ALTER DEFAULT PRIVILEGES FOR ROLE "postgres" IN SCHEMA "public" GRANT ALL ON TABLES TO "service_role";
drop extension if exists "pg_net";
