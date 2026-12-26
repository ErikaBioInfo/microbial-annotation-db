process DOWNLOAD {
    tag "${accession}"
    publishDir "${params.outdir}/genomes", mode: 'copy'

    input:
    val accession

    output:
    tuple val(accession), path("${accession}.fna")

    script:
    """
    datasets download genome accession ${accession} \\
        --include genome --filename ${accession}.zip
    unzip -q ${accession}.zip -d ${accession}_dir
    mv ${accession}_dir/ncbi_dataset/data/${accession}/*.fna ${accession}.fna
    """
}
