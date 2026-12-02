import duckdb

con = duckdb.connect("quickcommerce.duckdb")
for table in ["users", "dark_stores", "products", "events", "orders", "order_items", "support_tickets"]:
    con.execute(f"CREATE OR REPLACE TABLE {table} AS SELECT * FROM read_csv_auto('data/{table}.csv')")
    print(table, con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
con.close()
