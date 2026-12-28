process QC {
    publishDir "${params.outdir}", mode: 'copy'

    input:
    path checks
    val loaded          // waits until every genome is loaded

    output:
    path 'qc_report.txt'

    script:
    """
    psql "${params.dsn}" -v ON_ERROR_STOP=1 ${params.qc_thresholds} \\
        -f ${checks} > qc_report.txt

    # The last number in the report is the total count of problems found.
    problems=\$(grep -A2 total_problems qc_report.txt | tail -1 | tr -d ' ')
    if [ "\$problems" != "0" ]; then
        echo "Quality checks failed: \$problems problem(s)" >&2
        cat qc_report.txt >&2
        exit 1
    fi
    """
}
