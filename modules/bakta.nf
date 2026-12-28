process BAKTA {
    tag "${accession}"
    publishDir "${params.outdir}/bakta", mode: 'copy'
    cpus params.bakta_cpus

    input:
    tuple val(accession), path(fasta), val(strain), val(complete)

    output:
    tuple val(accession), path("${accession}/${accession}.gff3"), emit: gff
    path "${accession}/${accession}.txt", emit: summary

    script:
    def complete_flag = complete ? '--complete' : ''
    """
    bakta --db ${params.bakta_db} \\
        --output ${accession} \\
        --prefix ${accession} \\
        --genus Enterobacter \\
        --species bugandensis \\
        --strain '${strain}' \\
        ${complete_flag} \\
        --threads ${task.cpus} \\
        ${fasta}
    """

    // Used by `nextflow run -stub` and by nf-test, so the pipeline can be
    // tested without the 4 GB database and without waiting for Bakta.
    stub:
    """
    mkdir -p ${accession}
    cp ${projectDir}/tests/data/mini.gff3 ${accession}/${accession}.gff3
    echo 'stub summary for ${strain}' > ${accession}/${accession}.txt
    """
}
