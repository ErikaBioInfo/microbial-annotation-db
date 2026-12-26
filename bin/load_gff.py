#!/usr/bin/env python3
"""Load a Bakta GFF3 file into the annotation database."""

import argparse
import csv
from urllib.parse import unquote

import psycopg
from psycopg.types.json import Jsonb

# Attributes that get their own column. The rest go to the JSONB column.
MAIN_ATTRIBUTES = {"ID", "Parent", "locus_tag", "gene", "product"}

DEFAULT_DSN = "postgresql://postgres:postgres@localhost:5432/annotation"


def parse_attributes(text):
    """Turn 'key=value;key=value' into a dict, decoding %XX escapes."""
    attributes = {}
    for pair in text.strip().split(";"):
        if not pair:
            continue
        key, _, value = pair.partition("=")
        attributes[unquote(key)] = unquote(value)
    return attributes


def parse_gff(path):
    """Read a GFF3 file and return (contigs, features).

    contigs maps each seqid to its length and circularity.
    features is a list of dicts, one per feature line.
    """
    contigs = {}
    features = []
    with open(path) as handle:
        for line in handle:
            line = line.rstrip("\n")
            if line.startswith("##FASTA"):
                break  # the rest of the file is DNA sequence
            if line.startswith("##sequence-region"):
                _, seqid, _, end = line.split()
                contigs[seqid] = {"length": int(end), "is_circular": False}
                continue
            if not line or line.startswith("#"):
                continue

            cols = line.split("\t")
            if len(cols) != 9:
                raise ValueError(f"Expected 9 columns, got {len(cols)}: {line}")
            seqid, source, ftype, start, end, score, strand, phase, attr_text = cols
            if seqid not in contigs:
                raise ValueError(f"No ##sequence-region line for {seqid}")
            attributes = parse_attributes(attr_text)

            if ftype == "region":
                # The region line describes the contig itself, not a gene.
                contigs[seqid]["is_circular"] = attributes.get("Is_circular") == "true"
                continue

            features.append({
                "seqid": seqid,
                "gff_id": attributes.get("ID"),
                "parent_id": attributes.get("Parent"),
                "source": source,
                "type": ftype,
                "start_pos": int(start),
                "end_pos": int(end),
                "score": None if score == "." else float(score),
                "strand": strand,
                "phase": None if phase == "." else int(phase),
                "locus_tag": attributes.get("locus_tag"),
                "gene": attributes.get("gene"),
                "product": attributes.get("product"),
                "attributes": {k: v for k, v in attributes.items()
                               if k not in MAIN_ATTRIBUTES},
            })
    return contigs, features


def read_genome_metadata(path, accession):
    """Return the row of the metadata TSV that matches the accession."""
    with open(path, newline="") as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            if row["accession"] == accession:
                return row
    raise ValueError(f"{accession} not found in {path}")


def load(conn, genome, contigs, features):
    """Replace one genome and all its contigs and features, in one transaction."""
    with conn.transaction():
        # Thanks to ON DELETE CASCADE this also removes old contigs and features,
        # so the script can run twice without creating duplicates.
        conn.execute("DELETE FROM genomes WHERE accession = %s",
                     (genome["accession"],))

        genome_id = conn.execute(
            """INSERT INTO genomes
                   (accession, strain, origin, isolation_source, assembly_level)
               VALUES (%(accession)s, %(strain)s, %(origin)s,
                       %(isolation_source)s, %(assembly_level)s)
               RETURNING genome_id""",
            genome,
        ).fetchone()[0]

        contig_ids = {}
        for seqid, info in contigs.items():
            contig_ids[seqid] = conn.execute(
                """INSERT INTO contigs (genome_id, seqid, length, is_circular)
                   VALUES (%s, %s, %s, %s)
                   RETURNING contig_id""",
                (genome_id, seqid, info["length"], info["is_circular"]),
            ).fetchone()[0]

        rows = [
            (contig_ids[f["seqid"]], f["gff_id"], f["parent_id"], f["source"],
             f["type"], f["start_pos"], f["end_pos"], f["score"], f["strand"],
             f["phase"], f["locus_tag"], f["gene"], f["product"],
             Jsonb(f["attributes"]))
            for f in features
        ]
        with conn.cursor() as cur:
            cur.executemany(
                """INSERT INTO features
                       (contig_id, gff_id, parent_id, source, type, start_pos,
                        end_pos, score, strand, phase, locus_tag, gene, product,
                        attributes)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                rows,
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gff", required=True, help="Bakta GFF3 file")
    parser.add_argument("--accession", required=True, help="NCBI assembly accession")
    parser.add_argument("--metadata", default="assets/genomes.tsv",
                        help="TSV with one row per genome")
    parser.add_argument("--dsn", default=DEFAULT_DSN,
                        help="PostgreSQL connection string")
    args = parser.parse_args()

    genome = read_genome_metadata(args.metadata, args.accession)
    contigs, features = parse_gff(args.gff)
    with psycopg.connect(args.dsn) as conn:
        load(conn, genome, contigs, features)
    print(f"Loaded {args.accession}: {len(contigs)} contigs, {len(features)} features")


if __name__ == "__main__":
    main()
