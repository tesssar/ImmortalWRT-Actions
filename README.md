# ImmortalWRT-Actions

基于 ImmortalWrt 官方预编译素材的 GitHub Actions 分钟级客制化出包模板。只自定义 **rootfs 分区大小**、**LAN 初始网络配置**，并在 official 分支补齐 **LuCI 中文语言包**、预装 `bash` 与 `luci-app-diskman`（与全源码构建对齐）以及 **OpenClash 所需的 TPROXY 内核模块**；不编译源码、不改内核。

- 官方支持设备（如 NanoPi R2S）：官方 ImageBuilder 直出 sysupgrade 固件。
- ophub 支持但官方不支持的盒子（如 s905l3a 系列）：官方通用 `armsr/armv8` rootfs + [ophub/amlogic-s9xxx-openwrt](https://github.com/ophub/amlogic-s9xxx-openwrt) 打包 `.img.gz`。

全源码编译（约 73 分钟）仍由 [tesssar/ImmortalWrt-Builder](https://github.com/tesssar/ImmortalWrt-Builder) 承担，本仓库与之独立、互不改动。

## 使用

进入 **Actions → build-immortalwrt-ib → Run workflow**，填写 9 个选项：

| 选项 | 说明 |
| --- | --- |
| `version` | `latest`（自动解析最新稳定 tag）或固定 tag；列表内版本均已配置 ophub 内核映射 |
| `device_type` | `official`（官方支持设备） / `ophub`（ophub 盒子） |
| `image_url` | 仅 `official` 填写，见下方「官方设备怎么填」 |
| `ophub_board` | 仅 `ophub` 填写，ophub `model_database.conf` 的 BOARD 列（当前列出 s905l3 系列） |
| `rootfs_size` | `1024` / `2048` / `4096` / `custom`，单位 MB，下限 1024（ophub 硬性要求） |
| `custom_rootfs_size` | 仅 `custom` 填写，整数 1024–16384 |
| `network_settings` | LAN 口 DHCP：`dhcp`（主路由，LAN 提供 DHCP）/ `static`（旁路由，LAN 静态 IP 且关闭 DHCP），默认 `dhcp` |
| `ipaddr` | LAN 管理 IP，两种模式均生效，默认 `192.168.1.1` |
| `gateway` | 默认网关（旁路由填主路由 IP），两种模式均生效，默认 `192.168.1.1` |

完成后固件同时上传为 Artifact 与 Release，自动保留最近 8 个 Release。

### 官方设备怎么填

到 [ImmortalWrt 固件选择器](https://firmware-selector.immortalwrt.org/) 搜索设备并选中，在「下载映像」中**右键任意镜像文件复制链接地址**，整条粘贴进 `image_url`（ext4 / squashfs / initramfs / bin 均可），也兼容固件选择器分享链接（`?version=...&target=...&id=...`）。

工作流按同版本 `profiles.json` 的镜像文件名反查 `target/subtarget/profile`，并下载对应官方 ImageBuilder。链接版本与 `version` 不一致、或文件名不在索引中时会在出包前报错。例如 R2S：

```
https://downloads.immortalwrt.org/releases/25.12.2/targets/rockchip/armv8/immortalwrt-25.12.2-rockchip-armv8-friendlyarm_nanopi-r2s-ext4-sysupgrade.img.gz
```

### 默认包补充（official 分支）

官方 ImageBuilder 的 `make image` 不读取 `.config` 中已选中的 `CONFIG_PACKAGE_*=y`，只安装 `DEFAULT_PACKAGES` 及其依赖链；默认仅经 `default-settings-chn` 带入 `luci-i18n-base-zh-cn`，于是「软件」等菜单会显示英文 `Software`（缺 `luci-i18n-package-manager-zh-cn`），防火墙、CPU 频率、系统升级页面同理。工作流在 `make image` 中通过 `PACKAGES` 补齐：

- 中文语言包（对齐官方固件默认包）：`luci-i18n-package-manager-zh-cn`（Software → 软件包）、`luci-i18n-firewall-zh-cn`、`luci-i18n-cpufreq-zh-cn`、`luci-i18n-attendedsysupgrade-zh-cn`
- 常用工具（与 [ImmortalWrt-Builder](https://github.com/tesssar/ImmortalWrt-Builder) 的 `scripts/default-packages.sh` 一致）：`bash`、`luci-app-diskman` 及其语言包 `luci-i18n-diskman-zh-cn`
- **OpenClash TPROXY 内核模块**（`TPROXY_PACKAGES` 变量，方便整组删减）：
  - `kmod-nf-tproxy`：提供 `nf_tproxy_ipv4` / `nf_tproxy_ipv6`，是 `kmod-nft-tproxy` 的**必需依赖**
  - `kmod-nft-tproxy`：提供 `nft_tproxy`，OpenClash nftables 模式必需（否则报 `【nft_tproxy】模块未找到，如遇到异常请检查您的固件依赖！`）

> **为什么两个一起预装**：本仓库走 nftables，不预装 iptables 兼容模式的 TPROXY 模块。但只装 `kmod-nft-tproxy` 会缺少 `nf_tproxy_ipv4/ipv6` 符号而加载失败（`Unknown symbol nf_tproxy_laddr4` 等），OpenClash 仍会报「模块未找到」。两个包均为小体积内核模块，刷机后即可直接安装 OpenClash，无需再补依赖；本仓库**不预装 OpenClash 本体及其核心**，请按 OpenClash 官方方式另行安装。若还需 TUN 模式或 fullcone NAT，可自行在 `PACKAGES` 中追加 `kmod-tun`、`kmod-nft-fullcone`。

**如何删减**：语言包、`bash`、`luci-app-diskman` 与 TPROXY 模块全部集中定义在 [.github/workflows/build-immortalwrt-ib.yml（L514–L527）](https://github.com/tesssar/ImmortalWRT-Actions/blob/main/.github/workflows/build-immortalwrt-ib.yml#L514-L527) 的「下载官方 ImageBuilder 并生成固件」步骤中，按需修改即可：

- 不想要 OpenClash TPROXY 模块：将 `TPROXY_PACKAGES="kmod-nf-tproxy kmod-nft-tproxy"` 改为 `TPROXY_PACKAGES=""`（Release 说明同步显示 `OpenClash TPROXY 模块: 无`）
- 不想要中文语言包、`bash` 或 `luci-app-diskman`：从 `PACKAGES=` 行中删掉对应的 `luci-i18n-*-zh-cn`、`bash`、`luci-app-diskman` 等包名
- 全部附加包都不想要：清空 `TPROXY_PACKAGES` 并移除 `PACKAGES=` 参数，只保留官方 `DEFAULT_PACKAGES`

反之，若删减后要用 OpenClash，请先 `apk add kmod-nf-tproxy kmod-nft-tproxy`。

ophub 分支使用官方 `armsr/armv8` 通用 rootfs（全源码编译产物），已自带全部中文语言包，且不额外预装上述工具与 TPROXY 模块，不受影响；由于打包时会替换内核模块，事后从官方源安装 `kmod-*` 易因内核版本不匹配失败，需要 OpenClash 建议优先使用 official 分支。

### ophub 设备与大小、内核约定

- 素材：官方 `https://downloads.immortalwrt.org/releases/<ver>/targets/armsr/armv8/` 下的通用 rootfs（工作流自动发现，优先 `*-generic-targz-rootfs.tar.gz`，回退 `*-rootfs.tar.gz`；25.12.2 实测自带 LuCI 与中文语言包）。
- **大小语义**：`rootfs_size` 指 rootfs 分区大小。ophub 要求 `boot >= 256`、`root >= 1024`（默认 boot=384、root=1536），最终镜像为 `skip + boot + root` MiB，因此填 `2048` 得到的是 rootfs 分区 2048 MiB，而非整盘 2048 MiB。官方分支的 `ROOTFS_PARTSIZE` 与之对齐，故两分支统一下限 1024 MB；boot 固定 384 不暴露。
- **内核对齐**：ophub 默认 `auto_kernel=true` 会选最新内核（可能与官方不同主线），且 ophub `remake` 的 `-k` 只接受精确版本号（传 `6.12.y` 会 404）。本工作流按 `version` 锁定主线并自动取 ophub `kernel_stable` 该主线最新精确补丁版，`auto_kernel=false`：`v25.12.x` → `6.12.x`（官方 6.12.103，当前 ophub 6.12.123），`v24.10.x` → `6.6.x`（当前 6.6.166）。ophub 打包时会清空官方 rootfs 的 `/lib/modules` 并换上同包内核模块，故镜像自洽；但后续从官方源安装 `kmod-*` 包会因 `kernel (= 6.12.103~...)` 依赖不匹配而失败。新增版本时须同步更新 workflow 中的内核映射表。
- **扩展板型**：需在 `.github/workflows/build-immortalwrt-ib.yml` 的 `ophub_board.options` 中添加 ophub `model_database.conf` 里对应的 BOARD 值。

### 网络注入

两分支共用同一套运行时生成的最小 `uci-defaults/99-lan-init`（不引入 iStoreOS 的 `99-custom.sh` 或品牌内容）。LAN 口始终为静态 IP：`network.lan.proto=static`、`ipaddr`、`netmask=255.255.255.0`、`gateway`、`dns=223.5.5.5`；`network_settings` 只决定 LAN 是否作为 DHCP 服务器：

- `dhcp`（主路由）：保持 `dhcp.lan` 默认开启（删除可能存在的 `ignore`，地址池 `start=100 / limit=150` 自动跟随 LAN 同网段）
- `static`（旁路由）：`dhcp.lan.ignore=1`、`dhcpv6=disabled`、`ra=disabled`，关闭 LAN 的 DHCP / DHCPv6 / RA，由主路由统一分配地址

无论哪种模式，WAN 口永久关闭 DHCP 服务器（`dhcp.wan.ignore=1`，`dhcp.wan6` 的 `ignore` / `dhcpv6` / `ra` 一并关闭）；WAN 作为 DHCP 客户端从上级拿地址不受影响。

ophub 分支不传 `openwrt_ip`，网络配置完全由上述脚本控制，避免网关无法设置。

## 鉴权与公开性

顶层 `permissions: contents: write`，Release 创建与旧 Release 清理均使用内置 `GITHUB_TOKEN`，**无需任何 PAT 或 Secret**。若 fork 后发布报 403，请在 `Settings → Actions → General → Workflow permissions` 开启读写权限。

仓库为 Public，运行记录、日志、Artifact 与 Release 均公开可见。

## 参考与许可

编排思路参考 [tesssar/iStoreOS-Actions](https://github.com/tesssar/iStoreOS-Actions)（GPL-2.0），打包调用 [ophub/amlogic-s9xxx-openwrt](https://github.com/ophub/amlogic-s9xxx-openwrt)（GPL-2.0），素材来自 [ImmortalWrt](https://github.com/immortalwrt/immortalwrt)。本仓库自身的工作流、脚本与文档采用 [MIT License](LICENSE)；产出的固件遵循 ImmortalWrt 及其所含软件包的原有许可证。
