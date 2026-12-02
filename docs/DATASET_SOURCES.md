# Benchmark dataset acquisition and provenance

## Primary candidate: CICIDS2017

Official dataset page: https://www.unb.ca/cic/datasets/ids-2017.html

The Canadian Institute for Cybersecurity describes CICIDS2017 as labelled network-flow data with more than 80 extracted flow features. The official page lists CSV files for machine-learning use in the `MachineLearningCSV.zip` archive, as well as separately available packet captures and generated labelled flows.

**Acquisition rule for this project:** obtain only the labelled machine-learning CSV archive or selected CSV files needed for the planned experiment. Do not download the multi-day PCAP captures for the current tabular-flow research design. PCAPs are not needed for the current model pipeline and would impose substantial storage and bandwidth costs.

Before use, record:
- official source URL and access date;
- archive/file names and file sizes;
- SHA-256 checksum for every selected source file;
- the exact selected CSV files and target column;
- the label names and documented meanings;
- any preprocessing, merging, filtering or row sampling;
- dataset citation and applicable terms.

The official CICIDS2017 page requests citation of:

Iman Sharafaldin, Arash Habibi Lashkari, and Ali A. Ghorbani. “Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization.” 4th International Conference on Information Systems Security and Privacy (ICISSP), 2018.

## Independent evaluation candidate: UNSW-NB15

Official dataset page: https://research.unsw.edu.au/projects/unsw-nb15-dataset

The UNSW page describes 49 features, nine attack categories and a published training/testing partition. It states that academic research use is permitted with citation; commercial use requires agreement from the authors. Verify the current page and exact file terms at acquisition time.

Do not concatenate CICIDS2017 and UNSW-NB15 and treat them as one interchangeable feature table. Their schemas, feature definitions, label taxonomies and collection processes differ. Independent evaluation requires a documented feature/label mapping or a separately trained/evaluated protocol, with limitations stated clearly.

The UNSW page requests citation of:

Nour Moustafa and Jill Slay. “UNSW-NB15: a comprehensive data set for network intrusion detection systems.” Military Communications and Information Systems Conference (MilCIS), 2015.

## No-data status

No benchmark CSV is currently present in this repository workflow. Therefore:
- no real-dataset training has been run;
- no benchmark metrics or class counts are claimed;
- no dataset-specific duplicate, capture overlap or time leakage conclusion is claimed;
- the software's synthetic unit tests are not research results.

When a CSV becomes available, run the inspector first, review the schema flags against the official feature documentation, then perform duplicate/overlap and split-design checks before training. Keep original source files unchanged and outside Git.
