-- Schema for Bakta annotations of bacterial genomes.

DROP TABLE IF EXISTS features, contigs, genomes, expected_genomes;

-- The genomes the metadata file says should be loaded. load_gff.py fills this,
-- so the quality checks can tell a missing genome from one that was never asked for.
CREATE TABLE expected_genomes (
    accession TEXT PRIMARY KEY
);

CREATE TABLE genomes (
    genome_id        SERIAL PRIMARY KEY,
    accession        TEXT NOT NULL UNIQUE,
    strain           TEXT NOT NULL,
    origin           TEXT NOT NULL CHECK (origin IN ('ISS', 'Earth')),
    isolation_source TEXT,
    assembly_level   TEXT
);

CREATE TABLE contigs (
    contig_id   SERIAL PRIMARY KEY,
    genome_id   INTEGER NOT NULL REFERENCES genomes (genome_id) ON DELETE CASCADE,
    seqid       TEXT NOT NULL,
    length      INTEGER NOT NULL CHECK (length > 0),
    is_circular BOOLEAN NOT NULL DEFAULT FALSE,
    UNIQUE (genome_id, seqid)
);

CREATE TABLE features (
    feature_id  BIGSERIAL PRIMARY KEY,
    contig_id   INTEGER NOT NULL REFERENCES contigs (contig_id) ON DELETE CASCADE,
    gff_id      TEXT,
    parent_id   TEXT,
    source      TEXT NOT NULL,
    type        TEXT NOT NULL,
    start_pos   INTEGER NOT NULL CHECK (start_pos >= 1),
    end_pos     INTEGER NOT NULL,
    score       DOUBLE PRECISION,
    strand      CHAR(1) NOT NULL CHECK (strand IN ('+', '-', '.', '?')),
    phase       SMALLINT CHECK (phase IN (0, 1, 2)),
    locus_tag   TEXT,
    gene        TEXT,
    product     TEXT,
    attributes  JSONB NOT NULL DEFAULT '{}',
    CHECK (end_pos >= start_pos)
);

CREATE INDEX features_contig_pos_idx ON features (contig_id, start_pos);
CREATE INDEX features_type_idx ON features (type);
CREATE INDEX features_gene_idx ON features (gene);
