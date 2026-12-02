# Dataset provenance and acquisition plan

## Primary dataset: CICIDS2017

**Publisher:** Canadian Institute for Cybersecurity, University of New Brunswick (UNB).

**Official dataset page:** https://www.unb.ca/cic/datasets/ids-2017.html

**Preferred initial format:** the labelled flow CSV archive named `MachineLearningCSV.zip` or the labelled-flow CSV archive named `GeneratedLabelledFlows.zip`, subject to confirming the exact feature schema and labels before selecting one.

The official page describes five days of network activity (3–7 July 2017), with benign activity and attack scenarios including brute force, DoS, Heartbleed, web attacks, infiltration, botnet, and DDoS. It states that the dataset includes labelled flow CSV files and more than 80 network-flow features extracted with CICFlowMeter.

### Download carefully

- Download the CSV archive only.
- Do **not** download the raw PCAP captures for the initial project. They are not required for flow-level classification and the official page lists multi-gigabyte daily captures.
- The official dataset download page may require a request form. Use the official publisher page and retain the source details.
- Do not assume an archive size or file list until the actual download page provides it.

### Required citation

Iman Sharafaldin, Arash Habibi Lashkari, and Ali A. Ghorbani. “Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization.” 4th International Conference on Information Systems Security and Privacy (ICISSP), 2018.

## Independent evaluation candidate: UNSW-NB15

**Publisher:** UNSW Canberra.

**Official dataset page:** https://research.unsw.edu.au/projects/unsw-nb15-dataset

The official page describes nine attack categories and 49 features. It lists both the full set of four CSV files and a predefined training/testing partition. The official documentation reports 175,341 records in its training partition and 82,332 in its testing partition.

For this project, the predefined partition must not be mixed into CICIDS2017. We will first settle the CICIDS2017 experimental protocol, then use the UNSW-NB15 data as a separate generalisation evaluation if the feature mapping and label semantics can be handled transparently.

### Required citation

Nour Moustafa and Jill Slay. “UNSW-NB15: a comprehensive data set for network intrusion detection systems (UNSW-NB15 network data set).” Military Communications and Information Systems Conference (MilCIS), 2015.

The UNSW page states that academic research use is permitted and requires citation; commercial use requires agreement with the authors. Re-check the current terms before any use outside academic research.

## Provenance record template

For each downloaded file, record:

| Field | Value |
|---|---|
| Dataset | Pending |
| Publisher / official source | Pending |
| Exact archive and CSV filenames | Pending |
| Dataset version / release | Pending |
| Download date | Pending |
| File size | Pending |
| SHA-256 checksum | Pending |
| Licence / usage terms reviewed | Pending |
| Row and feature counts | Pending |
| Target column and label mapping | Pending |
| Sampling or filtering performed | None recorded |
| Notes / limitations | Pending |

## Research safeguards

- Keep original source files unchanged.
- Calculate and record SHA-256 checksums after download.
- Never combine train and test partitions before deciding the evaluation design.
- Inspect exact feature definitions; do not assume similarly named features are equivalent across datasets.
- Check duplicates, capture overlap, timestamps, identifiers, and potential label leakage.
- Record any sampling, filtering, or label consolidation before modelling.
- Do not upload datasets to GitHub. The repository ignores local dataset folders and packet captures.
- Do not publish results until they are produced by recorded, reproducible experiments.
