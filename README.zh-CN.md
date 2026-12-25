# ImmortalWrt-Actions

[English](README.md) | [简体中文](README.zh-CN.md)

[![许可证](https://img.shields.io/github/license/tesssar/ImmortalWrt-Actions)](LICENSE)
[![最新 Release](https://img.shields.io/github/v/release/tesssar/ImmortalWrt-Actions)](https://github.com/tesssar/ImmortalWrt-Actions/releases)
[![触发方式: 手动](https://img.shields.io/badge/触发-手动运行-9f9f9f.svg)](.github/workflows/build-immortalwrt-ib.yml)

基于 ImmortalWrt 官方预编译素材的 GitHub Actions 分钟级客制化出包模板：**不编译源码、不重编内核**。自定义 **rootfs 分区大小** 与 **LAN 初始网络配置**；`official` 分支还补齐 **LuCI 中文语言包**、`bash`、`luci-app-diskman` 以及 **OpenClash（nftables 模式）所需的 TPROXY 内核模块**，与全源码构建对齐。

- **官方支持设备**（如 NanoPi R2S）：官方 ImageBuilder 直出 `sysupgrade` 固件。
- **ophub 支持但官方不支持的盒子**（如 s905l3a 系列）：官方通用 `armsr/armv8` rootfs + [ophub/amlogic-s9xxx-openwrt](https://github.com/ophub/amlogic-s9xxx-openwrt) 打包为 `.img.gz`。

全源码编译（约 73 分钟）仍由 [tesssar/ImmortalWrt-Builder](https://github.com/tesssar/ImmortalWrt-Builder) 承担，本仓库与之独立、互不改动。

## 目录

- [使用方法](#使用方法)
- [官方设备如何填写 `image_url`](#官方设备如何填写-image_url)
- [附加软件包（仅 official）](#附加软件包仅-official)
- [分区大小、板型与内核（ophub）](#分区大小板型与内核ophub)
- [网络注入](#网络注入)
- [产物与保留策略](#产物与保留策略)
- [鉴权与公开性](#鉴权与公开性)
- [仓库结构](#仓库结构)
- [参考与许可](#参考与许可)

## 使用方法

进入 **Actions → build-immortalwrt-ib → Run workflow**，填写 9 个选项：

| 选项 | 说明 |
| --- | --- |
| `version` | `latest`（自动解析最新稳定 tag）或固定 tag；列表内版本均已配置 ophub 内核映射，`latest` 解析出的版本也须有映射 |
| `device_type` | `official`（官方支持设备） / `ophub`（ophub 打包的盒子） |
| `image_url` | 仅 `official` 填写，见[官方设备如何填写 `image_url`](#官方设备如何填写-image_url) |
| `ophub_board` | 仅 `ophub` 填写，ophub `model_database.conf` 的 BOARD 列（当前 workflow 列出 259 个板型） |
| `rootfs_size` | rootfs 分区大小，单位 MB：`1024` / `2048` / `4096` / `custom`，下限 1024（ophub 硬性要求） |
| `custom_rootfs_size` | 仅 `custom` 填写，整数 1024–16384 MB |
| `network_settings` | LAN 口 DHCP 服务器模式：`dhcp`（主路由，LAN 提供 DHCP）/ `static`（旁路由，LAN 关闭 DHCP）；两种模式下 LAN 均为静态 IP，默认 `dhcp` |
| `ipaddr` | LAN 管理 IP，两种模式均生效，默认 `192.168.1.1` |
| `gateway` | 默认网关（旁路由填主路由 IP），两种模式均生效，默认 `192.168.1.1` |

完成后固件同时上传为 Artifact 与 Release，自动保留最近 8 个 Release（Artifact 遵循 GitHub 默认保留期）。

### 官方设备如何填写 `image_url`

到 [ImmortalWrt 固件选择器](https://firmware-selector.immortalwrt.org/) 搜索设备并选中，在「下载映像」中**右键任意镜像文件复制链接地址**，整条粘贴进 `image_url`（`ext4` / `squashfs` / `initramfs` / `bin` 均可）；也兼容固件选择器分享链接（`?version=...&target=...&id=...`）。

工作流按同版本 `profiles.json` 的镜像文件名反查 `target/subtarget/profile`，并下载对应官方 ImageBuilder。链接版本与 `version` 不一致、或文件名不在索引中时会在出包前报错。例如 R2S：

```text
https://downloads.immortalwrt.org/releases/25.12.2/targets/rockchip/armv8/immortalwrt-25.12.2-rockchip-armv8-friendlyarm_nanopi-r2s-ext4-sysupgrade.img.gz
```

若 `profiles.json` 中该设备包含 `file_size_limits`（固定闪存分区），工作流会发出警告并跳过 `ROOTFS_PARTSIZE`，沿用设备默认分区大小。

### 附加软件包（仅 official）

在官方 ImageBuilder 默认包基础上增加的模块（修改 [`.github/workflows/build-immortalwrt-ib.yml`](.github/workflows/build-immortalwrt-ib.yml) 中 `Download official ImageBuilder and build firmware` 步骤的 `EXTRA_PACKAGES` 数组：行首加 `#` 注释掉不需要的，或新增一行）：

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

`kmod-nf-tproxy` 与 `kmod-nft-tproxy` 是 OpenClash（nftables 模式）所需的 TPROXY 内核模块；不预装 OpenClash 本体，需要 TUN / fullcone NAT 可再加 `kmod-tun`、`kmod-nft-fullcone`。

ophub 分支使用官方 `armsr/armv8` 通用 rootfs（全源码编译产物），已自带全部中文语言包，不受上述列表影响；由于打包时会替换内核模块，事后从官方源安装 `kmod-*` 易因内核版本不匹配失败，需要 OpenClash 建议优先使用 official 分支。

### 分区大小、板型与内核（ophub）

- **素材**：官方 `https://downloads.immortalwrt.org/releases/<ver>/targets/armsr/armv8/` 下的通用 rootfs（工作流自动发现，优先 `*-generic-targz-rootfs.tar.gz`，回退 `*-rootfs.tar.gz`）。
- **大小语义**：`rootfs_size` 指 **rootfs 分区大小**，不是整盘大小。ophub 要求 `boot >= 256`、`root >= 1024`（默认 boot=384、root=1536），最终镜像为 `skip + boot + root` MiB，因此填 `2048` 得到的是 rootfs 分区 2048 MiB，而非整盘 2048 MiB。official 分支的 `ROOTFS_PARTSIZE` 与之对齐，故两分支统一下限 1024 MB；boot 固定 384 MiB 不暴露。
- **内核对齐**：ophub 默认 `auto_kernel=true` 会选最新内核（可能与官方不同主线），且 ophub `remake` 的 `-k` 只接受精确版本号（传 `6.12.y` 会 404）。本工作流按 `version` 锁定主线并自动取 ophub `kernel_stable` 该主线最新精确补丁版，`auto_kernel=false`：

  | `version` | 内核主线 |
  | --- | --- |
  | `v25.12.*` | `6.12.x` |
  | `v24.10.*` | `6.6.x` |

  ophub 打包时会清空官方 rootfs 的 `/lib/modules` 并换上同包内核模块，故镜像自洽；但后续从官方源安装 `kmod-*` 会因 `kernel (= ...)` 依赖不匹配而失败。新增 ImmortalWrt 版本时须同步更新 workflow 中的内核映射表。
- **扩展板型**：需在 `.github/workflows/build-immortalwrt-ib.yml` 的 `ophub_board.options` 中添加 ophub `model_database.conf` 里对应的 BOARD 值。

### 网络注入

两分支共用同一套运行时生成的最小 `uci-defaults/99-lan-init`（不引入 iStoreOS 的 `99-custom.sh` 或品牌内容）。LAN 口始终为静态 IP：`network.lan.proto=static`、`ipaddr`、`netmask=255.255.255.0`、`gateway`、`dns=223.5.5.5`；`network_settings` 只决定 LAN 是否作为 DHCP 服务器：

- `dhcp`（主路由）：保持 `dhcp.lan` 默认开启（删除可能存在的 `ignore`，地址池 `start=100 / limit=150` 自动跟随 LAN 同网段）
- `static`（旁路由）：`dhcp.lan.ignore=1`、`dhcpv6=disabled`、`ra=disabled`，关闭 LAN 的 DHCP / DHCPv6 / RA，由主路由统一分配地址

无论哪种模式，WAN 口永久关闭 DHCP **服务器**（`dhcp.wan.ignore=1`，`dhcp.wan6` 的 `ignore` / `dhcpv6` / `ra` 一并关闭）；WAN 作为 DHCP **客户端**从上级拿地址不受影响。

ophub 分支不传 `openwrt_ip`，网络配置完全由上述脚本控制，避免网关无法设置。

## 产物与保留策略

每次运行将 `firmware/` 目录上传为 Artifact，并生成包含设备、ImmortalWrt 版本、rootfs 大小、ophub 内核、LAN 模式、管理 IP / 网关 / DNS、附加包与构建时间的 Release 说明后发布为 Release。清理步骤按发布时间保留最近 8 个非草稿 Release，并删除更早的 Release 及其 tag；Artifact 按仓库的 GitHub Actions 保留期过期。

## 鉴权与公开性

顶层 `permissions: contents: write`，Release 创建与旧 Release 清理均使用内置 `GITHUB_TOKEN`，**无需任何 PAT 或 Secret**。若 fork 后发布报 403，请在 `Settings → Actions → General → Workflow permissions` 开启读写权限。

仓库为 Public，运行记录、日志、Artifact 与 Release 均公开可见。

## 仓库结构

```text
.
├── .github/workflows/build-immortalwrt-ib.yml   # 手动触发的构建工作流
├── scripts/parse-image-url.py                   # 从映像链接反查 target/subtarget/profile
├── LICENSE                                      # MIT License
├── README.md                                    # 英文文档
└── README.zh-CN.md                              # 简体中文文档
```

## 参考与许可

编排思路参考 [tesssar/iStoreOS-Actions](https://github.com/tesssar/iStoreOS-Actions)（GPL-2.0），打包调用 [ophub/amlogic-s9xxx-openwrt](https://github.com/ophub/amlogic-s9xxx-openwrt)（GPL-2.0），素材来自 [ImmortalWrt](https://github.com/immortalwrt/immortalwrt)。本仓库自身的工作流、脚本与文档采用 [MIT License](LICENSE)；产出的固件遵循 ImmortalWrt 及其所含软件包的原有许可证。
