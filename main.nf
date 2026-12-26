#!/usr/bin/env nextflow

include { DOWNLOAD } from './modules/download'
include { BAKTA    } from './modules/bakta'

workflow {
    // One row per genome: accession, strain, origin, isolation source, level.
    genomes = Channel
        .fromPath(params.metadata)
        .splitCsv(header: true, sep: '\t')
        .map { row -> tuple(row.accession, row.strain,
                            row.assembly_level == 'Complete Genome') }

    fasta = DOWNLOAD(genomes.map { accession, strain, complete -> accession })

    // Put the FASTA back together with the metadata of the same accession.
    annotated = BAKTA(
        fasta.join(genomes.map { accession, strain, complete ->
                                     tuple(accession, strain, complete) })
    )

    annotated.gff.view { accession, gff -> "annotated ${accession}" }
}
