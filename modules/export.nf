process EXPORT {
    publishDir "${params.outdir}", mode: 'copy'

    input:
    path qc_report      // only export data that passed the checks

    output:
    path 'parquet/*.parquet'

    script:
    """
    export_parquet.py --outdir parquet --dsn "${params.dsn}"
    """
}
