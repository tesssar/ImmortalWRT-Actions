# ImmortalWrt-Actions

[English](README.md) | [简体中文](README.zh-CN.md)

[![License](https://img.shields.io/github/license/tesssar/ImmortalWrt-Actions)](LICENSE)
[![Latest Release](https://img.shields.io/github/v/release/tesssar/ImmortalWrt-Actions)](https://github.com/tesssar/ImmortalWrt-Actions/releases)
[![Trigger: manual dispatch](https://img.shields.io/badge/trigger-manual%20dispatch-9f9f9f.svg)](.github/workflows/build-immortalwrt-ib.yml)

A GitHub Actions template that builds customized ImmortalWrt firmware in minutes from official prebuilt artifacts — **no source compilation and no kernel rebuild**. It customizes the **rootfs partition size** and **initial LAN network configuration**; on the `official` path it also adds **LuCI Chinese (zh-cn) language packs**, `bash`, `luci-app-diskman`, and **TPROXY kernel modules for OpenClash (nftables mode)** to align with full-source builds.

- **Officially supported devices** (e.g. NanoPi R2S): official ImageBuilder produces `sysupgrade` firmware directly.
- **ophub-supported boxes without official support** (e.g. s905l3a series): official generic `armsr/armv8` rootfs repackaged with [ophub/amlogic-s9xxx-openwrt](https://github.com/ophub/amlogic-s9xxx-openwrt) into `.img.gz`.

Full source builds (~73 minutes) remain in [tesssar/ImmortalWrt-Builder](https://github.com/tesssar/ImmortalWrt-Builder). The two repositories are independent.

## Contents

- [Usage](#usage)
- [Getting `image_url`](#getting-image_url)
- [Extra Packages (`official` only)](#extra-packages-official-only)
- [Partition Size, Boards and Kernel (`ophub`)](#partition-size-boards-and-kernel-ophub)
- [Network Injection](#network-injection)
- [Outputs and Retention](#outputs-and-retention)
- [Permissions and Visibility](#permissions-and-visibility)
- [Repository Layout](#repository-layout)
- [Credits and License](#credits-and-license)

## Usage

Go to **Actions → build-immortalwrt-ib → Run workflow** and fill in the 9 inputs:

| Input | Description |
| --- | --- |
| `version` | `latest` (auto-resolves the newest stable tag) or a pinned tag. Listed versions all have ophub kernel mappings; `latest` must also resolve to a version with a mapping. |
| `device_type` | `official` (officially supported device) / `ophub` (ophub-repacked box) |
| `image_url` | `official` only — see [Getting `image_url`](#getting-image_url) |
| `ophub_board` | `ophub` only — a `BOARD` value from ophub's `model_database.conf` (259 board IDs are currently listed in the workflow's `ophub_board.options`) |
| `rootfs_size` | rootfs partition size in MB: `1024` / `2048` / `4096` / `custom`; minimum 1024 MB (ophub requirement) |
| `custom_rootfs_size` | `custom` only — integer 1024–16384 MB |
| `network_settings` | LAN DHCP server mode: `dhcp` (primary router, LAN serves DHCP) / `static` (bypass gateway, LAN DHCP disabled). LAN has a static IP in **both** modes. Default `dhcp`. |
| `ipaddr` | LAN management IP (applies in both modes), default `192.168.1.1` |
| `gateway` | Default gateway (for bypass mode, set this to the primary router's IP), default `192.168.1.1` |

The resulting firmware is uploaded both as a workflow Artifact and as a GitHub Release. The 8 most recent Releases are kept automatically (Artifacts follow GitHub's default retention period).

### Getting `image_url`

Open the [ImmortalWrt Firmware Selector](https://firmware-selector.immortalwrt.org/), search for your device and select it. Under **Download Firmware**, **right-click any image file and copy the link address**, then paste the whole URL into `image_url` (`ext4` / `squashfs` / `initramfs` / `bin` are all accepted). Firmware Selector share links (`?version=...&target=...&id=...`) are also supported.

The workflow resolves `target/subtarget/profile` by matching the image filename against `profiles.json` of the same version, then downloads the corresponding official ImageBuilder. A version mismatch between the link and `version`, or a filename missing from the index, fails before the build starts. Example for NanoPi R2S:

```text
https://downloads.immortalwrt.org/releases/25.12.2/targets/rockchip/armv8/immortalwrt-25.12.2-rockchip-armv8-friendlyarm_nanopi-r2s-ext4-sysupgrade.img.gz
```

On devices whose `profiles.json` entry contains `file_size_limits` (fixed flash layout), `ROOTFS_PARTSIZE` is skipped with a warning and the device's default partition layout is kept.

### Extra Packages (`official` only)

The `official` path adds the following packages on top of the official ImageBuilder defaults. To customize, edit the `EXTRA_PACKAGES` array in [`build-immortalwrt-ib.yml`](.github/workflows/build-immortalwrt-ib.yml) (step "Download official ImageBuilder and build firmware"): prefix a line with `#` to disable it, or add a new line.

```bash
luci-i18n-package-manager-zh-cn
luci-i18n-firewall-zh-cn
luci-i18n-cpufreq-zh-cn
luci-i18n-attendedsysupgrade-zh-cn
luci-i18n-diskman-zh-cn
bash
luci-app-diskman
kmod-nf-tproxy
kmod-nft-tproxy
```

`kmod-nf-tproxy` and `kmod-nft-tproxy` are the TPROXY kernel modules needed by OpenClash (nftables mode). OpenClash itself is **not** preinstalled; add `kmod-tun` and `kmod-nft-fullcone` if you also need TUN mode or fullcone NAT.

The `ophub` path uses the official `armsr/armv8` generic rootfs (a full-source build artifact), which already includes all Chinese language packs and is not affected by this list. Because ophub replaces kernel modules during repackaging, installing `kmod-*` from the official repository afterwards tends to fail due to kernel version mismatch; use the `official` path if you need OpenClash.

### Partition Size, Boards and Kernel (`ophub`)

- **Base image**: official generic rootfs from `https://downloads.immortalwrt.org/releases/<ver>/targets/armsr/armv8/` (auto-discovered; prefers `*-generic-targz-rootfs.tar.gz`, falls back to `*-rootfs.tar.gz`).
- **Size semantics**: `rootfs_size` is the **rootfs partition size**, not the total image size. ophub requires `boot >= 256` and `root >= 1024` MiB (defaults: boot=384, root=1536), and the final image is `skip + boot + root` MiB — so `2048` yields a 2048 MiB rootfs partition. `ROOTFS_PARTSIZE` on the `official` path matches this convention, hence the shared 1024 MB minimum; boot size is fixed at 384 MiB and not exposed.
- **Kernel alignment**: ophub's `auto_kernel=true` would pick the newest kernel, possibly from a different upstream branch, and ophub's `remake -k` only accepts an exact version (a wildcard such as `6.12.y` returns 404). The workflow locks the branch by `version` and resolves the newest exact patch release from ophub `kernel_stable` assets at runtime, with `auto_kernel=false`:

  | `version` | Kernel line |
  | --- | --- |
  | `v25.12.*` | `6.12.x` |
  | `v24.10.*` | `6.6.x` |

  ophub clears `/lib/modules` in the official rootfs and injects matching kernel modules, so the shipped image is self-consistent. However, later installing `kmod-*` from the official repository will fail on the `kernel (= ...)` dependency mismatch. When adding a new ImmortalWrt release, update the kernel mapping in the workflow accordingly.
- **Adding boards**: add the corresponding `BOARD` value from ophub's `model_database.conf` to `ophub_board.options` in `.github/workflows/build-immortalwrt-ib.yml`.

### Network Injection

Both paths share the same minimal runtime-generated `uci-defaults/99-lan-init` (no iStoreOS `99-custom.sh` or branding). LAN is always a static IP: `network.lan.proto=static`, `ipaddr`, `netmask=255.255.255.0`, `gateway`, `dns=223.5.5.5`. `network_settings` only controls whether LAN acts as a DHCP server:

- `dhcp` (primary router): keep `dhcp.lan` enabled (remove any `ignore`; the default pool `start=100 / limit=150` follows the LAN subnet automatically).
- `static` (bypass gateway): set `dhcp.lan.ignore=1`, `dhcpv6=disabled`, `ra=disabled`, disabling LAN DHCP / DHCPv6 / RA so the primary router assigns addresses.

In both modes the WAN DHCP **server** is permanently disabled (`dhcp.wan.ignore=1`, plus `ignore` / `dhcpv6` / `ra` disabled on `dhcp.wan6`); WAN as a DHCP **client** is unaffected.

The `ophub` path does not pass `openwrt_ip`, so network settings are controlled entirely by this script and the gateway can be set reliably.

## Outputs and Retention

Each run uploads the `firmware/` directory as an Artifact and publishes its contents as a GitHub Release with a generated release note (device, ImmortalWrt version, rootfs size, kernel for `ophub`, LAN mode, IP/gateway/DNS, extra packages, build time). The cleanup step keeps the 8 most recent non-draft Releases by publish time and deletes older Releases together with their tags. Artifacts expire according to the repository's GitHub Actions artifact retention setting.

## Permissions and Visibility

Top-level `permissions: contents: write` is used; Release creation and cleanup both rely on the built-in `GITHUB_TOKEN` — **no PAT or Secret is required**. If publishing fails with 403 after forking, enable read/write permissions under **Settings → Actions → General → Workflow permissions**.

The repository is Public: run history, logs, Artifacts and Releases are publicly visible.

## Repository Layout

```text
.
├── .github/workflows/build-immortalwrt-ib.yml   # Manual dispatch workflow
├── scripts/parse-image-url.py                   # Resolve target/subtarget/profile from an image URL
├── LICENSE                                      # MIT License
├── README.md                                    # English documentation
└── README.zh-CN.md                              # Simplified Chinese documentation
```

## Credits and License

Orchestration inspired by [tesssar/iStoreOS-Actions](https://github.com/tesssar/iStoreOS-Actions) (GPL-2.0); repackaging uses [ophub/amlogic-s9xxx-openwrt](https://github.com/ophub/amlogic-s9xxx-openwrt) (GPL-2.0); base artifacts come from [ImmortalWrt](https://github.com/immortalwrt/immortalwrt). The workflow, scripts and documentation in this repository are licensed under [MIT License](LICENSE). Built firmware remains subject to the licenses of ImmortalWrt and its included packages.
