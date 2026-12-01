---
task: H2-ros2-landscape
agent: "08"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# How ROS 2 software is built, shipped and checked, and where RobotTrust fits

Agent 08 (Robotics Engineer). Draft for review by Agent 06. Written 2026-12-01.

## Sources and how they were retrieved

The rendered pages on docs.ros.org returned an "Access Denied" bot-challenge page (Anubis) to the fetch tool. So I read the **official ROS 2 documentation source** instead: a shallow clone of `github.com/ros2/ros2_documentation`, branch `rolling`, commit `808589b40e0faaf820d3bdc00d1581b40621b26c` (2026-12-01). That repository is the source of docs.ros.org. Citations of the form [Dn] point to files at that commit. The rendered URLs will differ, because the docs were reorganised. Old paths such as `Tutorials/.../Colcon-Tutorial` now live under `ROS-Framework/...` and `Developer-Tools/...`.

| Ref | Source (retrieved 2026-12-01) |
|---|---|
| D1 | https://github.com/ros2/ros2_documentation/blob/808589b40e0faaf820d3bdc00d1581b40621b26c/source/ROS-Framework/client-libraries/Working-with-Client-Libraries/Colcon-Tutorial.rst |
| D2 | https://github.com/ros2/ros2_documentation/blob/808589b40e0faaf820d3bdc00d1581b40621b26c/source/Developer-Tools/Build/Releasing/Releasing-a-Package.rst |
| D3 | https://github.com/ros2/ros2_documentation/blob/808589b40e0faaf820d3bdc00d1581b40621b26c/source/Developer-Tools/Build/Releasing/First-Time-Release.rst |
| D4 | https://github.com/ros2/ros2_documentation/blob/808589b40e0faaf820d3bdc00d1581b40621b26c/source/Developer-Tools/Build/Releasing/Release-Team-Repository.rst |
| D5 | https://github.com/ros2/ros2_documentation/blob/808589b40e0faaf820d3bdc00d1581b40621b26c/source/Get-Started/Installation/Ubuntu-Install-Debs.rst (and `_Apt-Repositories.rst` in the same folder) |
| D6 | https://github.com/ros2/ros2_documentation/blob/808589b40e0faaf820d3bdc00d1581b40621b26c/source/Developer-Tools/Launch/Security/About-Security.rst |
| D7 | https://github.com/ros2/ros2_documentation/blob/808589b40e0faaf820d3bdc00d1581b40621b26c/source/Developer-Tools/Build/Deployment-Guidelines/Deployment-Guidelines.rst |
| D8 | https://github.com/ros2/ros2_documentation/blob/808589b40e0faaf820d3bdc00d1581b40621b26c/source/ROS-Framework/client-libraries/Working-with-Client-Libraries/Writing-A-Simple-Cpp-Service-And-Client.rst (plus `Creating-Your-First-ROS2-Package.rst`, `Using-Parameters-In-A-Class-CPP.rst` in the same folder) |
| W1 | https://discourse.openrobotics.org/t/ros-signing-key-migration-guide/43937 (Open Robotics, dated 2025-05-26) |
| W2 | https://micro.ros.org/docs/concepts/build_system |
| W3 | https://www.docker.com/blog/retiring-docker-content-trust/ |
| W4 | https://hub.docker.com/_/ros |
| W5 | https://manpages.debian.org/bookworm/apt/apt-secure.8.en.html |
| W6 | https://rauc.readthedocs.io/en/latest/basic.html |
| W7 | https://rauc.readthedocs.io/en/latest/advanced.html |
| W8 | https://www.omg.org/spec/DDS-SECURITY/ |

Not retrieved (blocked or not attempted): rendered docs.ros.org pages, wiki.debian.org/SecureApt (blocked by a JavaScript challenge), the ros_buildfarm repository and documentation, the full OMG DDS Security PDF, Mender/SWUpdate/vendor OTA docs, and any robot vendor's release documentation. Claims that would need these sources are marked **UNVERIFIED**.

## 1. Build output: the colcon install space

- colcon builds from the source space and creates `build`, `install` and `log` directories next to `src` [D1]. *(established)*
- "By default each package will be installed into a separate subdirectory" of `install` (the isolated layout). `--merge-install` combines everything into one prefix and is the recommended choice on Windows because of path-length limits [D1]. *(established)*
- `--symlink-install` makes installed files symlinks back into the source space, so that Python and other non-compiled files can be edited in place [D1]. *(established)* **RobotTrust consequence:** a symlinked install space has no fixed bytes of its own. A manifest tool must either refuse symlinks or resolve them under a stated policy. *(assumption: this is a design implication, not a documented fact)*
- colcon generates setup scripts in `install` (`setup.bash`, `setup.bat`, `setup.ps1`, ...), which users source to add packages to their paths [D1]. *(established)* These scripts are executable shell code that changes `PATH` and library paths, so they are integrity-relevant artifacts too. *(assumption)*
- The CMake tutorials install C++ node executables to `DESTINATION lib/${PROJECT_NAME}` and config and launch files to `DESTINATION share/${PROJECT_NAME}` [D8]. The Python package template registers a marker under `share/ament_index/resource_index/packages` [D8]. *(established)*
- UNVERIFIED: that colcon writes `install/.colcon_install_layout` and `share/colcon-core/packages/<pkg>` dependency files. This comes from my working knowledge of colcon-core, not from a retrieved source. The fixture includes both, labelled as simplified.

## 2. Distribution channels

### 2a. Debian packages via bloom, rosdistro and the buildfarm

- Releasing a package "makes your package available on the public ROS 2 buildfarm", so that it can be installed with `apt` on the supported Linux platforms (REP 2000). The package also gets API docs and an index.ros.org entry [D2]. *(established)*
- A first release sets up a **release repository** (separate from the source repository, which is "a requirement for making a release in ROS 2") that "stores files generated from the release process, for the ROS buildfarm to use" [D4]. Release repositories are recommended to live in the `ros2-gbp` GitHub organization, and they **must** live there for Rolling [D4]. *(established)*
- `bloom-release --new-track --rosdistro <DISTRO> --track <DISTRO> <repo>` prepares the release, and "Bloom will automatically create a pull request for you against rosdistro" [D3]. *(established)*
- New repositories need a reviewed `source` entry in `ros/rosdistro` (naming conventions under REP 144) [D4]. After that, the package "will be released into the ROS ecosystem on the next distro synchronization" [D2]. *(established)*
- UNVERIFIED: the internals of the buildfarm, such as Jenkins jobs, the `ros_buildfarm` scripts, the staging/testing → main "sync" promotion, sync cadence, and whether builds are reproducible or produce provenance. Verifying them needs the ros_buildfarm documentation and the REP that describes the build farm.

**Trust chain as documented:** maintainer's GitHub account → release repo in `ros2-gbp` → rosdistro PR, merged by reviewers → buildfarm build → apt repository. The documents I read describe authorization through **GitHub team membership and PR review** (D3, D4). I found no mention of developer-signed tags or of signed build provenance in the retrieved pages. *(observed in D2–D4; "absence" only means it is absent from these pages)*

### 2b. Installing from the ROS apt repository

- Users install the `ros2-apt-source` package, which "provide[s] keys and apt source configuration" for the ROS repositories [D5]. *(established)*
- The documented bootstrap resolves the **latest GitHub release** of `ros-infrastructure/ros-apt-source` with `curl`, downloads the `.deb` over HTTPS and installs it with `sudo dpkg -i` [D5]. *(observed in D5)* **Trust consequence:** the first trust root comes from HTTPS plus GitHub release integrity (trust on first use). No fingerprint check appears in that step. *(assumption about the security property, derived from the observed commands)*
- Open Robotics describes the apt-source packages as providing "both the signing key and the repository configuration". The keyring is installed at `/usr/share/keyrings/ros2-archive-keyring.gpg`, and the packages exist so that keys can be rotated "without breaking ROS users". The trigger was a signing-key expiry on 2025-06-01 [W1]. *(established)* Earlier key-expiry incidents are recorded in Discourse threads I found but did not read (UNVERIFIED in detail).
- Debian's apt-secure model: the archive key signs `Release`/`InRelease`. `Release` holds checksums of the `Packages` files, which hold checksums of each `.deb`. "apt-secure does not review signatures at a package level." It protects against network MITM and compromised mirrors. It does **not** protect against compromise of the master server or of the Release-signing key [W5]. *(established, for Debian apt in general)*
- Inference: ROS debs are therefore authenticated as "served by the archive that holds the ROS repository key". Per-package publisher authenticity (that *this maintainer* released *these bytes*) is not expressed. *(assumption, combining W1 and W5. UNVERIFIED whether ROS debs carry any per-package signature)*

### 2c. Container images

- `ros` is a Docker Official Image maintained by the Open Source Robotics Foundation. Its tags combine distro, variant (`ros-core` = "minimal ROS install", `ros-base`, `perception`) and sometimes Ubuntu codename, e.g. `jazzy-ros-base-noble` [W4]. *(established)* The page lists image digests but says nothing about signatures or attestations [W4]. *(observed)*
- Docker is retiring Docker Content Trust (Notary v1). Fewer than 0.05% of Docker Hub pulls used it. DOI signing certificates began expiring on 2025-08-08, and with `DOCKER_CONTENT_TRUST=1` set, DOI pulls "will start to fail". Docker points to Sigstore or Notation and says a replacement DOI signing solution will come, without naming it or giving a date [W3]. *(established)*
- The ROS security deployment tutorial builds a custom image `FROM ros:<DISTRO>` and runs devices as Compose services [D7]. *(established)* This is a common pattern: a robot image is an OS layer, plus ROS debs, plus a colcon install space copied in. *(assumption: typical practice, not measured)*
- UNVERIFIED: whether the DOI `ros` images currently carry Sigstore/Notation signatures or BuildKit provenance/SBOM attestations. To verify, inspect with `docker buildx imagetools inspect --format '{{json .Provenance}}' ros:jazzy` or `cosign verify`. That is a check against a public registry, so the founder should confirm it is in scope.

### 2d. Microcontroller firmware: micro-ROS

- micro-ROS firmware is built with the `micro_ros_setup` ROS 2 package: `create_firmware_ws.sh [RTOS] [BOARD]`, `configure_firmware.sh`, `build_firmware.sh`, `flash_firmware.sh`. It can also generate a static library (`.a` plus headers) for external toolchains [W2]. Zephyr is named as one RTOS [W2]. *(established)*
- The build-system page does not mention signing or secure boot [W2]. *(observed)* Firmware authenticity is therefore left to the MCU vendor's bootloader or secure-boot chain (for example MCUboot on Zephyr). *(UNVERIFIED: MCUboot docs not retrieved)*

### 2e. OTA update of the robot computer

- ROS 2 docs do not define an OTA mechanism. None of the retrieved ROS pages describe one. *(observed, within D1–D8)* Fleets use generic embedded-Linux updaters, container pulls or vendor agents. *(assumption)*
- Example, RAUC: signing a bundle "is mandatory". Signatures are CMS (OpenSSL), checked against an on-device keyring of trust-anchor certificates. Installs go to inactive redundant (A/B) slots, with `mark-good`/`mark-bad` boot confirmation. The `verity` format checks data via dm-verity as it is read [W6, W7]. *(established)*
- The RAUC pages I read do not describe anti-downgrade (rollback) protection for validly signed older bundles [W6, W7]. *(observed absence in those pages, not a claim that RAUC lacks it)* This matches the RT-E001 test 10 limitation.
- UNVERIFIED: Mender, SWUpdate, Uptane/TUF and vendor fleet tools (e.g. AWS IoT Greengrass). Not retrieved.

## 3. Existing integrity and authenticity mechanisms, by charter category

| Mechanism | What it authenticates | Category | Gap relevant to RobotTrust |
|---|---|---|---|
| apt `InRelease` signature [W5] | the archive's package index → `.deb` digests | C2/C3 (archive-level) | No per-publisher or per-package signature. Doesn't cover colcon install spaces built from source. Key compromise is out of scope [W5] |
| ros2-apt-source keyring [D5, W1] | which archive key the host trusts | trust-root distribution | Bootstrapped over HTTPS from GitHub "latest" with no pinned fingerprint [D5] |
| Docker DCT / Notary v1 [W3] | image tag → digest | C2/C3 | Being retired. Replacement for DOI unnamed [W3] |
| Image digests (`sha256:`) [W4] | content addressing | C2 | Integrity only. Says nothing about who published |
| RAUC bundle signature [W6, W7] | update bundle → signer cert chain | C2/C3 | Covers whole images. No anti-downgrade found in pages read |
| SROS2 / DDS Security [D6, W8] | **participants and messages at runtime** (identity certs, signed governance/permissions) | C1, C7 (communication auth/authz) | **Not software-artifact integrity.** Off by default. Permissive by default (see §4) |
| micro-ROS build tools [W2] | none documented | — | Firmware authenticity left to vendor bootloader (UNVERIFIED) |

## 4. SROS2 / DDS Security: what it does and does not do

- ROS 2 security secures communication between nodes through middleware security plugins. It provides encryption, participant authentication, message integrity and domain-wide access control [D6]. The plugins come from the OMG DDS Security specification [D6]. Its current version is 1.2, published February 2026, and it defines a security model and a Service Plugin Interface architecture with built-in plugin implementations [W8]. *(established)*
- An **enclave** holds one policy and is defined by six files: `identity_ca.cert.pem`, `cert.pem` and `key.pem` (identity), and `permissions_ca.cert.pem`, `governance.p7s` and `permissions.p7s` (permissions, signed by the Permissions CA) [D6]. *(established)*
- **Defaults matter:** security is enabled only with `ROS_SECURITY_ENABLE=true`. Security "has been turned off by default". Unless `ROS_SECURITY_STRATEGY=Enforce` is set, "an improperly configured participant will still launch successfully but without security features" [D6]. *(established)*
- The deployment guide recommends deploying only the minimum enclave material each device needs [D7]. *(established)*
- **Limits relevant to RobotTrust (my inference):** SROS2 proves that a process holding an enclave key may publish or subscribe on certain topics. It does not prove which binary, launch file or parameter set that process is running. A modified `base_controller_node` that is given the legitimate enclave key participates normally. So SROS2 belongs to C1/C7 (identity, authorization of communication). It is **not** C2/C3 (artifact integrity, release authenticity) and not C4/C5 (attestation, runtime integrity). Also, the enclave private keys (`key.pem`) and signed policy files are themselves deployable artifacts that need integrity protection and a credential lifecycle (C6). *(hypothesis, for Agent 06 to review)*

## 5. Trust gaps where RobotTrust v0.1 could matter

Each item is a **hypothesis** about where a signed release manifest adds something. None has been tested against a real deployment.

1. **Source-built install spaces have no signature at all.** Many robot deployments ship a colcon `install/` tree, through a container layer, a tarball or rsync, not debs. The apt signature does not cover it. (Prevalence: UNVERIFIED, needs practitioner interviews.)
2. **Config and launch files are safety-relevant and unprotected by type.** Parameter YAML (velocity limits, detection thresholds) and launch files change behaviour without changing binaries. A manifest that covers `share/<pkg>/config/*.yaml` detects their modification. It says nothing about whether the values are *safe* (C8).
3. **Per-publisher authenticity across organizational boundaries.** An integrator receiving a vendor's install space or firmware has, at best, archive-level or registry-level trust. A manifest signed by the vendor's key gives "these bytes came from that vendor" (C3), assuming an out-of-band trust root (RT-H001).
4. **Firmware is a separate trust domain.** MCU firmware built with micro-ROS tooling has no documented signing step [W2]. A release manifest can include the `.bin` digest. Whether the MCU *boots* only that image is a secure-boot question (C4), which a manifest does not answer.
5. **Freshness and rollback.** In the sources read, neither apt archive-level signing (beyond Release metadata, UNVERIFIED) nor the RAUC pages describe protection against installing an older validly signed release. RobotTrust v0.1 also lacks it, by design (RT-E001 test 10).
6. **Trust-root bootstrap** is the weak point in every channel above: the HTTPS/GitHub `.deb` for apt, certificates cached by the Docker client [W3], and RAUC keyrings that need updating to rotate [W7]. RobotTrust inherits the same problem and must not claim to solve it.

## Claims and evidence

| # | Claim | Label | Evidence |
|---|---|---|---|
| 1 | colcon creates build/install/log. Isolated per-package install is the default. `--merge-install` and `--symlink-install` exist | established | D1 |
| 2 | ROS CMake packages install executables to `lib/<pkg>` and data to `share/<pkg>` | established | D8 |
| 3 | `.colcon_install_layout` and `share/colcon-core/packages/<pkg>` are created by colcon | UNVERIFIED | working knowledge only |
| 4 | Releases flow bloom → release repo (ros2-gbp) → rosdistro PR → buildfarm → apt on distro sync | established | D2, D3, D4 |
| 5 | Retrieved release docs describe GitHub team and PR-review authorization, and no signed tags or provenance | observed | D2–D4 (absence limited to these pages) |
| 6 | Buildfarm internals, sync cadence, reproducibility | UNVERIFIED | ros_buildfarm docs not retrieved |
| 7 | ros2-apt-source is bootstrapped via curl of GitHub latest release + `dpkg -i` | observed | D5 |
| 8 | apt-source packages carry the signing key. Key rotated around 2025-06-01 | established | W1 |
| 9 | apt verifies a signed Release, not per-package signatures, and does not resist key or master compromise | established | W5 |
| 10 | ROS debs carry no per-package publisher signature | assumption / UNVERIFIED | inferred from W1+W5 |
| 11 | `ros` DOI maintained by OSRF. Hub page shows digests, no signature info | established / observed | W4 |
| 12 | Docker Content Trust is being retired. DOI cert expiry from 2025-08-08 | established | W3 |
| 13 | Current signing or attestation status of `ros` images | UNVERIFIED | needs registry inspection |
| 14 | micro-ROS build/flash workflow via micro_ros_setup, and no signing in that page | established / observed | W2 |
| 15 | RAUC: mandatory CMS signatures, keyring trust anchors, A/B slots, dm-verity format | established | W6, W7 |
| 16 | No anti-downgrade described in the RAUC pages read | observed | W6, W7 |
| 17 | SROS2: six-file enclaves, off by default, permissive unless `Enforce` | established | D6 |
| 18 | DDS Security v1.2 (Feb 2026) defines the SPI-based security model | established | W8 |
| 19 | SROS2 authenticates communication, not artifact integrity or runtime state | hypothesis | reasoning from D6 |
| 20 | Source-built install spaces are commonly shipped to robots | assumption / UNVERIFIED | needs practitioner evidence |
| 21 | Gaps 1–6 in §5 are where a signed manifest adds value | hypothesis | to be tested by RT-E001 and interviews |

None of the mechanisms above (apt signing, DCT, Sigstore, RAUC, DDS Security, SHA-256, Ed25519) is a KAV contribution.

## Open questions for the founder

1. docs.ros.org blocked automated fetch, so I cited the docs **source** at a pinned commit. Is that acceptable citation practice for the lab, or should a human re-check the rendered pages?
2. Is inspecting public registry metadata for `ros:*` images (signatures, provenance) in scope under AGENTS.md §4 ("no testing of third-party systems")? It is a read-only query, but I did not do it without your approval.
3. Your prior RobotTrust work on your machine: did it assume an install-space layout or a firmware format the fixture should match?
4. Should RobotTrust v0.1 refuse symlinks in a release tree (relevant to `--symlink-install`), or record them?
5. Do you have access to practitioners who can say how they actually ship to robots (debs vs install-space tarballs vs images)? Gap 1 depends on it.
