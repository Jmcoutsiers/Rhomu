import postgres from "postgres";

const globalForDb = globalThis as unknown as {
  rhomuSql: postgres.Sql | undefined;
};

function isLocalHost(urlString: string): boolean {
  try {
    const parsed = new URL(urlString);
    return (
      parsed.hostname === "localhost" ||
      parsed.hostname === "127.0.0.1" ||
      parsed.hostname === "::1"
    );
  } catch {
    return false;
  }
}

/**
 * Cliente PostgreSQL (solo servidor) compatible con:
 * - PostgreSQL local (sin SSL)
 * - Supabase Supavisor Transaction Mode puerto 6543 (`prepare: false`, pool chico, SSL require)
 */
export function getDb(): postgres.Sql {
  const connectionString = process.env.DATABASE_URL;
  if (!connectionString) {
    throw new Error(
      "DATABASE_URL no está configurada. Definila en .env.local o usá DATA_SOURCE=mock."
    );
  }

  if (globalForDb.rhomuSql) {
    return globalForDb.rhomuSql;
  }

  const maxConnections = Number(process.env.DATABASE_POOL_MAX ?? 5);
  const local = isLocalHost(connectionString);

  const client = postgres(connectionString, {
    prepare: false, // Requerido por Supabase Supavisor Transaction Mode (puerto 6543)
    fetch_types: false, // Evita queries extra de introspección en cada conexión del pooler
    max: Number.isFinite(maxConnections) && maxConnections > 0 ? maxConnections : 5,
    idle_timeout: 5,
    connect_timeout: 10,
    ssl: local ? false : "require",
  });

  globalForDb.rhomuSql = client;

  return client;
}
