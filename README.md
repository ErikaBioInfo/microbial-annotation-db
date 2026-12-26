# microbial-annotation-db

Pipeline to annotate bacterial genomes, load the results into PostgreSQL
and run quality checks with SQL. Work in progress.

## Genomes

Five public *Enterobacter bugandensis* genomes, chosen from the supplementary
table of [this article](https://pmc.ncbi.nlm.nih.gov/articles/PMC10960378).

| Accession | Strain | Origin | Why |
|---|---|---|---|
| GCA_002890715.1 | IF3SW-P2 | ISS | Near-complete assembly |
| GCA_002890725.1 | IF2SW-P2 | ISS | Near-complete assembly |
| GCA_002890765.1 | IF2SW-P3 | ISS | Near-complete assembly |
| GCA_900324475.1 | EB-247 | Earth, blood | Type strain, used as reference |
| GCA_020042625.1 | XL95 | Earth, cucumber rhizosphere | Complete environmental genome |

## Download

    datasets download genome accession --inputfile assets/accessions.txt --include genome --filename samples_ncbi.zip
    unzip samples_ncbi.zip -d data
