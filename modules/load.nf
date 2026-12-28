process INIT_DB {
    // Create the tables once, before any genome is loaded.
    // This wipes the database, so it must not run in parallel with LOAD.
    input:
    path schema

    output:
    path 'init.done'

    script:
    """
    psql "${params.dsn}" -v ON_ERROR_STOP=1 -q -f ${schema}
    echo ok > init.done
    """
}

process LOAD {
    tag "${accession}"

    input:
    tuple val(accession), path(gff)
    path ready

    output:
    val accession

    script:
    """
    load_gff.py --gff ${gff} \\
        --accession ${accession} \\
        --metadata ${params.metadata} \\
        --dsn "${params.dsn}"
    """
}
