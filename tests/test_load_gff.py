"""Tests for the GFF3 parsing in bin/load_gff.py.

These tests never touch the database and never run Bakta: they work on a small
GFF3 file stored in the repository, so they are fast and safe to run in CI.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bin"))

from load_gff import parse_attributes, parse_gff, read_genome_metadata

MINI_GFF = Path(__file__).parent / "data" / "mini.gff3"
METADATA = Path(__file__).resolve().parents[1] / "assets" / "genomes.tsv"


@pytest.fixture(scope="module")
def parsed():
    """Parse the small GFF3 once and reuse it in every test."""
    return parse_gff(MINI_GFF)


# --- parse_attributes -------------------------------------------------------

def test_attributes_split_into_pairs():
    result = parse_attributes("ID=abc;gene=dnaA;product=Some protein")
    assert result == {"ID": "abc", "gene": "dnaA", "product": "Some protein"}


def test_attributes_decode_percent_escapes():
    # Bakta escapes commas as %2C, because commas separate values in GFF3.
    result = parse_attributes("product=hydrolase%2C subfamily IB")
    assert result["product"] == "hydrolase, subfamily IB"


def test_attributes_keep_equals_sign_inside_value():
    result = parse_attributes("note=length=28")
    assert result["note"] == "length=28"


def test_attributes_ignore_trailing_semicolon():
    assert parse_attributes("ID=abc;") == {"ID": "abc"}


# --- parse_gff: contigs -----------------------------------------------------

def test_contig_length_comes_from_sequence_region(parsed):
    contigs, _ = parsed
    assert contigs["contig_1"]["length"] == 4717613


def test_circular_flag_comes_from_region_line(parsed):
    contigs, _ = parsed
    assert contigs["contig_1"]["is_circular"] is True


# --- parse_gff: features ----------------------------------------------------

def test_region_line_is_not_a_feature(parsed):
    # The region line describes the contig, so it belongs in contigs only.
    _, features = parsed
    assert all(f["type"] != "region" for f in features)


def test_sequence_after_fasta_marker_is_ignored(parsed):
    # The fixture has 10 data lines: 9 features plus the region line, which
    # becomes a contig. Everything after ##FASTA is DNA, not annotation.
    _, features = parsed
    assert len(features) == 9


def test_coding_sequence_fields(parsed):
    _, features = parsed
    dnaa = next(f for f in features if f["gene"] == "dnaA")
    assert dnaa["type"] == "CDS"
    assert dnaa["start_pos"] == 447
    assert dnaa["end_pos"] == 1841
    assert dnaa["strand"] == "+"
    assert dnaa["phase"] == 0
    assert dnaa["locus_tag"] == "LGFMJH_00001"
    assert dnaa["product"] == "Chromosomal replication initiator protein DnaA"


def test_missing_score_and_phase_become_none(parsed):
    _, features = parsed
    dnaa = next(f for f in features if f["gene"] == "dnaA")
    assert dnaa["score"] is None       # the CDS line has "." in the score column
    trna = next(f for f in features if f["type"] == "tRNA")
    assert trna["phase"] is None       # and "." in the phase column


def test_score_is_parsed_as_a_float(parsed):
    _, features = parsed
    ncrna = next(f for f in features if f["type"] == "ncRNA")
    assert ncrna["score"] == pytest.approx(7.3e-19)


def test_unknown_strand_is_kept(parsed):
    # CRISPR arrays have strand "?", which the schema must allow.
    _, features = parsed
    crispr = next(f for f in features if f["type"] == "CRISPR")
    assert crispr["strand"] == "?"


def test_parent_is_captured(parsed):
    _, features = parsed
    repeat = next(f for f in features if f["type"] == "crispr-repeat")
    assert repeat["parent_id"] == "LGFMJHKOIH_236"


def test_features_without_a_gene_symbol_are_allowed(parsed):
    # The light database leaves most gene symbols empty.
    _, features = parsed
    assert any(f["gene"] is None for f in features)


def test_main_attributes_are_not_duplicated_in_json(parsed):
    _, features = parsed
    dnaa = next(f for f in features if f["gene"] == "dnaA")
    for key in ("ID", "locus_tag", "gene", "product", "Parent"):
        assert key not in dnaa["attributes"]
    # Anything else is kept, so no annotation is lost.
    assert "Dbxref" in dnaa["attributes"]


# --- error handling ---------------------------------------------------------

def test_feature_on_undeclared_contig_is_rejected(tmp_path):
    bad = tmp_path / "bad.gff3"
    bad.write_text(
        "##gff-version 3\n"
        "contig_9\tPyrodigal\tCDS\t1\t100\t.\t+\t0\tID=x\n"
    )
    with pytest.raises(ValueError, match="sequence-region"):
        parse_gff(bad)


def test_wrong_column_count_is_rejected(tmp_path):
    bad = tmp_path / "bad.gff3"
    bad.write_text(
        "##gff-version 3\n"
        "##sequence-region contig_1 1 100\n"
        "contig_1\tPyrodigal\tCDS\t1\t100\n"
    )
    with pytest.raises(ValueError, match="9 columns"):
        parse_gff(bad)


# --- metadata ---------------------------------------------------------------

def test_metadata_lookup_returns_the_matching_row():
    row = read_genome_metadata(METADATA, "GCA_900324475.1")
    assert row["strain"] == "EB-247"
    assert row["origin"] == "Earth"


def test_unknown_accession_is_rejected():
    with pytest.raises(ValueError, match="not found"):
        read_genome_metadata(METADATA, "GCA_000000000.1")


def test_every_accession_in_the_list_has_metadata():
    accessions = (Path(__file__).resolve().parents[1]
                  / "assets" / "accessions.txt").read_text().split()
    for accession in accessions:
        row = read_genome_metadata(METADATA, accession)
        assert row["origin"] in {"ISS", "Earth"}
