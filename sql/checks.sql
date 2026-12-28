-- Quality control checks for the annotation database.
-- Every check returns one row per problem found, so an empty result means it passed.
-- The last query counts all problems: it must return 0.

\set ON_ERROR_STOP on
\timing off

-- Thresholds for the biological checks. A test run on a cut-down GFF3 passes
-- --set to relax them, because a 20-line file cannot meet real genome numbers.
\if :{?min_trna}   \else \set min_trna 60    \endif
\if :{?max_trna}   \else \set max_trna 120   \endif
\if :{?min_rrna}   \else \set min_rrna 10    \endif
\if :{?max_rrna}   \else \set max_rrna 40    \endif
\if :{?min_density} \else \set min_density 80 \endif
\if :{?max_density} \else \set max_density 95 \endif
\if :{?skip_core_genes} \else \set skip_core_genes 0 \endif

DROP TABLE IF EXISTS qc_results;
CREATE TEMP TABLE qc_results (check_name TEXT, detail TEXT);

-- 1. Every genome listed in genomes.tsv was loaded.
-- expected_genomes is filled by load_gff.py, so this check follows the
-- metadata file instead of a list copied into this script.
INSERT INTO qc_results
SELECT 'missing_genome', e.accession
FROM expected_genomes e
WHERE e.accession NOT IN (SELECT accession FROM genomes);

-- 2. No genome was loaded without features, which would mean a silent failure.
INSERT INTO qc_results
SELECT 'genome_without_features', g.accession
FROM genomes g
LEFT JOIN contigs c USING (genome_id)
LEFT JOIN features f USING (contig_id)
GROUP BY g.accession
HAVING count(f.feature_id) = 0;

-- 3. No feature runs past the end of its contig.
INSERT INTO qc_results
SELECT 'feature_past_contig_end',
       format('%s %s end=%s contig_length=%s',
              g.accession, f.locus_tag, f.end_pos, c.length)
FROM features f
JOIN contigs c USING (contig_id)
JOIN genomes g USING (genome_id)
WHERE f.end_pos > c.length;

-- 4. Locus tags are unique within a genome.
INSERT INTO qc_results
SELECT 'duplicate_locus_tag', format('%s %s x%s', g.accession, f.locus_tag, count(*))
FROM features f
JOIN contigs c USING (contig_id)
JOIN genomes g USING (genome_id)
WHERE f.locus_tag IS NOT NULL
GROUP BY g.accession, f.locus_tag
HAVING count(*) > 1;

-- 5. Every coding sequence has a product description.
INSERT INTO qc_results
SELECT 'cds_without_product', format('%s %s', g.accession, f.locus_tag)
FROM features f
JOIN contigs c USING (contig_id)
JOIN genomes g USING (genome_id)
WHERE f.type = 'CDS' AND (f.product IS NULL OR f.product = '');

-- 6. Each genome has the housekeeping genes a complete assembly should carry.
-- The light database leaves most gene symbols empty, so match the product too.
\if :skip_core_genes
\else
INSERT INTO qc_results
SELECT 'missing_core_gene', format('%s %s', g.accession, core.gene)
FROM genomes g
CROSS JOIN (VALUES
    ('dnaA', 'Chromosomal replication initiator protein DnaA'),
    ('gyrB', 'DNA gyrase subunit B'),
    ('rpoB', 'DNA-directed RNA polymerase subunit beta'),
    ('recA', 'Protein RecA')
) AS core (gene, product)
WHERE NOT EXISTS (
    SELECT 1 FROM features f
    JOIN contigs c USING (contig_id)
    WHERE c.genome_id = g.genome_id
      AND (f.gene = core.gene OR f.product = core.product)
);
\endif

-- 7. Each genome has a plausible number of tRNA and rRNA genes.
INSERT INTO qc_results
SELECT 'unexpected_rna_count', format('%s %s=%s', g.accession, f.type, count(*))
FROM features f
JOIN contigs c USING (contig_id)
JOIN genomes g USING (genome_id)
WHERE f.type IN ('tRNA', 'rRNA')
GROUP BY g.accession, f.type
HAVING (f.type = 'tRNA' AND count(*) NOT BETWEEN :min_trna AND :max_trna)
    OR (f.type = 'rRNA' AND count(*) NOT BETWEEN :min_rrna AND :max_rrna);

-- 8. Coding density is in the range expected for a bacterial genome (80-95%).
INSERT INTO qc_results
SELECT 'unexpected_coding_density', format('%s %s%%', accession, round(density, 1))
FROM (
    SELECT g.accession,
           100.0 * sum(f.end_pos - f.start_pos + 1)
                 / (SELECT sum(length) FROM contigs WHERE genome_id = g.genome_id)
               AS density
    FROM features f
    JOIN contigs c USING (contig_id)
    JOIN genomes g USING (genome_id)
    WHERE f.type = 'CDS'
    GROUP BY g.accession, g.genome_id
) AS d
WHERE density NOT BETWEEN :min_density AND :max_density;

-- Report.
SELECT check_name, count(*) AS problems, string_agg(detail, '; ') AS details
FROM qc_results
GROUP BY check_name
ORDER BY check_name;

SELECT count(*) AS total_problems FROM qc_results;
