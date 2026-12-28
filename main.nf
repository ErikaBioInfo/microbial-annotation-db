#!/usr/bin/env nextflow

include { DOWNLOAD        } from './modules/download'
include { BAKTA           } from './modules/bakta'
include { INIT_DB; LOAD   } from './modules/load'
include { QC              } from './modules/qc'
include { EXPORT          } from './modules/export'

workflow {
    // One row per genome: accession, strain, origin, isolation source, level.
    genomes = Channel
        .fromPath(params.metadata)
        .splitCsv(header: true, sep: '\t')
        .map { row -> tuple(row.accession, row.strain,
                            row.assembly_level == 'Complete Genome') }

    fasta = DOWNLOAD(genomes.map { accession, strain, complete -> accession })

    // Put the FASTA back together with the metadata of the same accession.
    annotated = BAKTA(fasta.join(genomes))

    // Create the tables before loading. Everything after this is serial:
    // the processes share one database, so they must not overlap.
    ready = INIT_DB(file(params.schema), file(params.metadata))
    loaded = LOAD(annotated.gff, ready)

    // collect() waits for every genome, so the checks see the whole database.
    report = QC(file(params.checks), loaded.collect())
    EXPORT(report)
}
