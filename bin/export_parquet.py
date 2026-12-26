#!/usr/bin/env python3
"""Export the annotation database to Parquet files, one per table or view."""

import argparse
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import psycopg

DEFAULT_DSN = "postgresql://postgres:postgres@localhost:5432/annotation"

# Each export is a name and the query that produces it. The flat feature table
# is the one an analyst would actually use: it already carries strain and origin,
# so no join is needed to answer a question.
EXPORTS = {
    "genomes": "SELECT * FROM genomes ORDER BY accession",
    "contigs": """
        SELECT c.contig_id, g.accession, c.seqid, c.length, c.is_circular
        FROM contigs c
        JOIN genomes g USING (genome_id)
        ORDER BY g.accession, c.length DESC
    """,
    "features": """
        SELECT f.feature_id, g.accession, g.strain, g.origin,
               c.seqid, f.locus_tag, f.gene, f.product, f.type, f.source,
               f.start_pos, f.end_pos, f.end_pos - f.start_pos + 1 AS length,
               f.strand, f.phase, f.score
        FROM features f
        JOIN contigs c USING (contig_id)
        JOIN genomes g USING (genome_id)
        ORDER BY g.accession, c.seqid, f.start_pos
    """,
}


def export_query(conn, name, query, outdir, compression):
    """Run one query and write its rows to a Parquet file."""
    with conn.cursor() as cur:
        cur.execute(query)
        columns = [desc.name for desc in cur.description]
        rows = cur.fetchall()

    # Arrow stores data by column, so transpose the rows.
    table = pa.table({col: [row[i] for row in rows]
                      for i, col in enumerate(columns)})
    path = outdir / f"{name}.parquet"
    pq.write_table(table, path, compression=compression)
    print(f"{path}: {table.num_rows} rows, {table.num_columns} columns, "
          f"{path.stat().st_size / 1024:.0f} KiB")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outdir", default="data/parquet",
                        help="Directory for the Parquet files")
    parser.add_argument("--compression", default="zstd",
                        choices=["zstd", "snappy", "gzip", "none"])
    parser.add_argument("--dsn", default=DEFAULT_DSN,
                        help="PostgreSQL connection string")
    args = parser.parse_args()

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    with psycopg.connect(args.dsn) as conn:
        for name, query in EXPORTS.items():
            export_query(conn, name, query, outdir, args.compression)


if __name__ == "__main__":
    main()
