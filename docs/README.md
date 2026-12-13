<a id="docs-top"></a>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/header-dark.svg">
    <img alt="FreightIQ documentation hub banner" src="assets/header-light.svg" width="100%">
  </picture>
</p>

<p align="center">
  <a href="../README.md">Home</a> ·
  <a href="#getting-started">Getting Started</a> ·
  <a href="#architecture-and-quantitative-design">Architecture</a> ·
  <a href="#reference">API &amp; Data Reference</a> ·
  <a href="#contributing-and-governance">Contributing</a>
</p>

<br>

# FreightIQ Documentation Hub

Welcome to the central documentation index for **FreightIQ** (`SIH_Freight-Forecasting`), an offline-resilient maritime freight forecasting and bulk vessel-chartering optimization platform for India's East Coast ports.

<details open>
<summary><b>📑 Table of Contents</b></summary>

- [Getting Started](#getting-started)
- [Architecture and Quantitative Design](#architecture-and-quantitative-design)
- [Reference](#reference)
- [Contributing and Governance](#contributing-and-governance)
- [Product Direction](#product-direction)

</details>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/divider-dark.svg">
    <img alt="Section divider" src="assets/divider-light.svg" width="100%">
  </picture>
</p>

## Getting Started

| Document | What it covers | Who it's for |
| :--- | :--- | :--- |
| [README.md](../README.md) | Product overview, key features, one-command setup, usage examples, and configuration | Everyone evaluating or running FreightIQ |
| [DEVELOPMENT.md](../DEVELOPMENT.md) | Local Python 3.11–3.13 & Node setup, SQLite WAL schema, snapshot seeding, `train.py`, and test suites | Developers & contributors |
| [backend/README.md](../backend/README.md) | FastAPI service, offline snapshot guarantee, adapter provenance, and failure behavior | Backend & ML engineers |

<p align="right"><a href="#docs-top">↑ Back to top</a></p>

## Architecture and Quantitative Design

| Document | What it covers | Who it's for |
| :--- | :--- | :--- |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Five-tier architecture diagrams, Log-SARIMAX equations, circularity guard, berth cascade, and CVC/PTC math | Architects, researchers & contributors |
| [VISION.md](../VISION.md) | Problem framing across East Coast Indian ports and core engineering pillars | Stakeholders & contributors |

<p align="right"><a href="#docs-top">↑ Back to top</a></p>

## Reference

| Document | What it covers | Who it's for |
| :--- | :--- | :--- |
| [API.md](API.md) | Complete REST endpoint reference, Pydantic v2 contracts, JSON payloads, and fallback rules | Frontend, API & integration engineers |
| [PROVENANCE.md](../backend/data/ports/PROVENANCE.md) | East Coast port authority sources, tidal draft column semantics, and Visakhapatnam/Haldia caveats | Maritime analysts & data maintainers |

<p align="right"><a href="#docs-top">↑ Back to top</a></p>

## Contributing and Governance

| Document | What it covers | Who it's for |
| :--- | :--- | :--- |
| [CONTRIBUTING.md](../CONTRIBUTING.md) | Branch prefixes, Conventional Commits, architectural invariants, and pre-commit checks | Open-source contributors |
| [CODE_OF_CONDUCT.md](../.github/CODE_OF_CONDUCT.md) | Contributor Covenant v2.1 community standards and enforcement contacts | All community members |
| [SECURITY.md](../SECURITY.md) | Supported versions, security controls, private vulnerability reporting, and response SLAs | Security researchers & operators |
| [SUPPORT.md](../SUPPORT.md) | Support channels, issue labels, and troubleshooting FAQs | Operators & new contributors |

<p align="right"><a href="#docs-top">↑ Back to top</a></p>

## Product Direction

| Document | What it covers | Who it's for |
| :--- | :--- | :--- |
| [ROADMAP.md](../ROADMAP.md) | Short-, medium-, and long-term engineering and modeling milestones | Contributors & planners |
| [CHANGELOG.md](../CHANGELOG.md) | Versioned release history following Keep a Changelog and SemVer | Operators & maintainers |

<p align="right"><a href="#docs-top">↑ Back to top</a></p>
