process INIT_DB {
    // Create the tables once, before any genome is loaded.
    // This wipes the database, so it must not run in parallel with LOAD.
    input:
    path schema
    path metadata

    output:
    path 'init.done'

    script:
    """
    psql "${params.dsn}" -v ON_ERROR_STOP=1 -q -f ${schema}

    # Record which genomes the metadata asks for, so the quality checks can
    # tell a genome that failed to load from one that was never requested.
    tail -n +2 ${metadata} | cut -f1 | \\
        psql "${params.dsn}" -v ON_ERROR_STOP=1 -q \\
            -c "COPY expected_genomes (accession) FROM STDIN"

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
