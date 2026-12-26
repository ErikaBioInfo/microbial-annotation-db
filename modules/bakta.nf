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
}
