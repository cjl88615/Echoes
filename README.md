<div align="center">

# IT · 安卓网络工具箱

**把连通性检查、网络诊断、远程维护和局域网共享，装进一部 Android 手机。**

基于 [Echoes](https://github.com/SinaXhpm/Echoes) 的 Android 专用分支 · 简体中文 / English · MIT 开源

[![Android 构建](https://github.com/cjl88615/Echoes/actions/workflows/android.yml/badge.svg)](https://github.com/cjl88615/Echoes/actions/workflows/android.yml)
![Android 6.0+](https://img.shields.io/badge/Android-6.0%2B-3DDC84?logo=android&logoColor=white)
[![MIT License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[获取安装包](#获取安装包) · [界面预览](#界面预览) · [功能一览](#功能一览) · [快速上手](#快速上手) · [构建开发](#构建开发)

</div>

## 这个分支做什么

IT 只交付 **Android 应用**，面向日常网络排障和运维。首次打开默认简体中文，可以在“关于”中即时切换 English，并保存选择。

- **一站式诊断：** Ping / TCP Ping、路由追踪、MTR、DNS、端口扫描、TLS、HTTP、测速与全球节点检测。
- **手机运维：** SSH / SFTP、Socket、服务监控、Cloudflare、Hetzner Cloud 与 Telegram Bot。
- **局域网工具：** 文件共享、聊天、Webhook 接收和 SOCKS / HTTP 代理。
- **本地工作区：** 字符串处理、加密笔记、输入历史与密码加密备份。
- **独立应用身份：** 包名 `com.cjl88615.it`，可以与上游 Echoes 共存；更新检查仅指向这个 fork。

仓库中的共享 C# 工程和 Linux 测试用于验证网络引擎与界面，**不生成 Windows、macOS、Linux 或 iOS 产品**。内部 `Echoes` 命名空间、资源地址与备份扩展名保留，用于维持代码和数据兼容。

## 界面预览

下图来自本仓库真实 `MobileShellView` 与 Avalonia 控件的隔离渲染，展示中文界面和手机布局；**不是 Android 真机截图**。系统状态栏、键盘、字体回退和触摸体验仍需在手机上验证。图中输入为演示内容，不代表已经执行了对应联网检查。

<table>
  <tr>
    <td align="center"><img src="docs/images/home-zh.png" width="290" alt="IT 中文工具导航，按诊断、网页与 API、服务与连接、工作区分组"><br><strong>工具导航</strong><br>按任务查找工具</td>
    <td align="center"><img src="docs/images/ping-zh.png" width="290" alt="Ping 中文界面，包含主机、模式、开始按钮和实时统计区域"><br><strong>Ping / TCP Ping</strong><br>检查连通性与延迟</td>
  </tr>
  <tr>
    <td align="center"><img src="docs/images/monitor-zh.png" width="290" alt="监控中文界面，包含监控目标和在线状态统计"><br><strong>服务监控</strong><br>集中查看目标状态</td>
    <td align="center"><img src="docs/images/settings-zh.png" width="290" alt="关于 IT 页面，包含语言选择、版本、更新和开源许可"><br><strong>语言与关于</strong><br>中英切换、版本与许可</td>
  </tr>
</table>

## 获取安装包

### 设备要求

| 项目 | 要求 |
| --- | --- |
| Android 版本 | Android 6.0 / API 23 及以上；项目目标 SDK 为 36 |
| 处理器 | ARM64（`arm64-v8a`）或 ARMv7（`armeabi-v7a`） |
| 应用身份 | 名称 **IT**；包名 `com.cjl88615.it` |
| 权限 | 网络、可选通知及任务运行所需的后台能力，见[权限与隐私](#权限与隐私) |
| x86 / x86_64 模拟器 | 当前发行配置不包含这些 ABI，不能直接使用通用 ARM 安装包 |

### 从 GitHub 下载

1. 先查看本 fork 的 [Releases](https://github.com/cjl88615/Echoes/releases)。如果没有正式发行，进入 [Android 构建记录](https://github.com/cjl88615/Echoes/actions/workflows/android.yml)。
2. 打开对应提交的 **成功**构建，在页面底部 **Artifacts** 下载 `IT-Android-APK`。GitHub 下载构建产物通常需要登录，产物也有保留期限。
3. 解压后查看文件名和 `build-info.json`。有发行签名的文件为 `IT-<版本>.apk`；`IT-<版本>-unsigned.apk` **未签名，不能直接安装**。
4. 将已签名 APK 传到手机，打开安装。若系统提示，允许当前浏览器或文件管理器“安装未知应用”；完成后可关闭该权限。
5. 可将 APK 的 SHA-256 与同一产物中的 `SHA256SUMS` 对比，确认下载完整。

**升级前先备份：** 同一应用的覆盖升级需要相同包名、相同发行签名和更高的 version code。遇到“签名不一致”时，先核对 APK 来源；不要直接卸载后重装，否则应用私有数据会随卸载删除。这个分支不能覆盖安装成上游 Echoes。

> Actions 成功表示相应构建和检查成功，不等于已经发布 Release，也不等于完成了 Android 真机验收。PR、非默认分支的手动构建或未配置任何发行签名 Secret 的构建会明确提供未签名产物；若只配置了部分签名 Secret，构建会报错提示补齐。

## 功能一览

手机菜单分为四组，共 **22 个导航入口 / 23 个工具模块**：“历史”与“备份”位于同一入口。表格使用工具完整名称；抽屉中的 **DNS** 对应 DNS 与 WHOIS，**扫描器**对应端口扫描。

| 分组 | 工具 | 能做什么 |
| --- | --- | --- |
| 诊断 | **Ping** | ICMP / TCP 连通性、延迟曲线、路由追踪、MTR、网络接口选择 |
| 诊断 | **网络诊断 / Doctor** | 逐层检查 DNS、连接、TLS、HTTP，定位站点打不开的可能原因 |
| 诊断 | **DNS 与 WHOIS** | 常用记录查询、DoH / DoT、解析器比较、邮件域配置与 WHOIS / RDAP |
| 诊断 | **端口扫描 / Port Scanner** | TCP / UDP 扫描、服务识别与结果查看 |
| 诊断 | **全球节点检测 / Check Host** | 从外部节点检查公网目标，使用 check-host.net / Globalping |
| 诊断 | **监控 / Monitor** | 多目标在线状态、响应时间、证书 / 域名到期提示与可选 Telegram 告警 |
| 诊断 | **网络 / Network** | 网络接口、地址与状态；Android 不显示桌面的系统端口、邻居与路由表 |
| 诊断 | **设备 / Device** | 手机硬件、系统、电池及系统允许读取的设备信息 |
| 诊断 | **网络测速 / Speed Test** | 下载、上传及延迟测试，支持多种测速来源 |
| 网页与 API | **cURL** | HTTP 请求、请求头 / 请求体、响应、TLS 信息与请求导入 |
| 网页与 API | **TLS 检查 / TLS Inspector** | 证书链、有效期、协议版本与密码套件检查 |
| 网页与 API | **IP 信息 / IP Info** | 公网 IP、地址归属与 GeoIP 信息；结果由第三方数据源提供 |
| 网页与 API | **Cloudflare** | 账户与站点管理、DNS / DDNS、SSL/TLS、安全与规则 |
| 网页与 API | **Hetzner Cloud** | 项目、服务器、防火墙、DNS 与 DDNS |
| 网页与 API | **Telegram 机器人 / Telegram Bot** | Bot API 调用、消息、上传与更新检查 |
| 服务与连接 | **SSH** | 终端、SFTP 文件管理、端口转发与连接状态 |
| 服务与连接 | **套接字 / Socket** | TCP / UDP 客户端与服务端、WebSocket 调试 |
| 服务与连接 | **网页服务器 / Web Server** | 浏览器文件共享、局域网聊天、Webhook / HTTP 请求接收 |
| 服务与连接 | **代理 / Proxy** | SOCKS / HTTP 代理服务、上游代理、访问限制与代理检测 |
| 工作区 | **字符串实验室 / String Lab** | 编码、哈希、转换、差异比较与生成工具 |
| 工作区 | **笔记 / Notes** | 本地加密笔记 |
| 工作区 | **历史 / History** | 最近输入与常用目标复用 |
| 工作区 | **备份 / Backup** | 导出、导入密码加密的 `.echoesbak` 文件 |

**Android 范围：** 不提供桌面的 Wi-Fi 信道分析器、系统端口 / 邻居 / 路由表，也不通过系统级抓包读取其他应用的流量；MAC、网关、DNS 服务器等字段可能因 Android 限制显示为 `—`。保留一个共享界面不代表所有桌面平台能力都能在手机使用。参见[使用指南中的功能边界](docs/USER_GUIDE.md#android-功能边界)。

## 快速上手

### 1. 检查手机到某台设备是否通畅

打开 **Ping**，在“主机 / Host”输入目标 IP 或域名，选择模式后点击“开始 / Start”。例如 `192.168.1.1` 只是网关地址示例，请替换成当前网络的实际目标。

- **Ping：** 看丢包率和往返时间；图表用于观察延迟波动。
- **TCP：** 填写具体服务端口，例如 HTTPS 的 `443` 或 SSH 的 `22`。目标屏蔽 ICMP 时，可以用 TCP 检查服务端口。
- **Traceroute / MTR：** 看沿途节点；中间某一跳不应答，不能单独证明终点不可达。

结束后点击“停止 / Stop”，避免持续探测。

### 2. 网站打不开

先用 **网络诊断 / Doctor** 检查目标，再根据结果进入 **DNS 与 WHOIS**、**TLS 检查**或 **cURL**。只需了解“手机这里能不能访问”，就使用本机诊断；要比较其他地区能否访问公网服务，再用 **全球节点检测**。

### 3. 临时监控一台服务

打开 **监控 / Monitor**，添加 `host`、`host:port` 或 URL，在设置中选择适用的检查和间隔，再开始监控。仅在需要时开启“随 IT 启动”或“开机启动”。长时间监控需要允许系统后台运行，并会消耗电量和流量。

### 4. 在手机和电脑之间传文件

两台设备接入可互通的局域网，打开 **网页服务器 → 共享与聊天**，保留 HTTPS 和 PIN，点击“开始共享”，再在另一台设备打开链接或扫描页面显示的二维码。用“添加文件”选择要共享的内容；用完点击“停止”。**链接 / 二维码可能包含访问 PIN，单文件直达链接则无需再输入 PIN，请只交给接收者。**

[查看完整使用指南 →](docs/USER_GUIDE.md)

## 权限与隐私

应用不要求本项目账户。设置、历史、笔记和凭据存放在应用私有目录；敏感项目按对应功能加密，普通设置和部分历史并非全部加密。Android 自动备份与设备迁移的数据提取已禁用，迁移配置请使用应用自己的加密备份。

以下为项目 Android 清单声明的权限，最终安装包还应结合合并后的清单检查：

| 权限 | 用途 / 触发方式 |
| --- | --- |
| `INTERNET` | 向所选主机、API 和查询服务发送网络请求 |
| `ACCESS_NETWORK_STATE` | 判断网络状态，等待联网和处理网络变化 |
| `POST_NOTIFICATIONS` | 在支持的 Android 版本显示后台任务通知；由系统提示授权 |
| `FOREGROUND_SERVICE`、`FOREGROUND_SERVICE_SPECIAL_USE` | 为用户启动的监控、共享、代理、会话等持续任务运行前台服务 |
| `WAKE_LOCK` | 活跃任务需要时保持 CPU 工作，任务结束后释放 |
| `RECEIVE_BOOT_COMPLETED` | 用户开启“开机启动”后恢复监控；接收器默认关闭 |

项目清单没有声明联系人、短信、通话记录、定位、相机、麦克风或“所有文件访问”权限。文件由系统文件选择器授权，页面生成的二维码由**另一台设备**扫描。

**联网范围要区分：** DNS / IP / WHOIS / 全球节点检测 / 测速会使用相应第三方服务；Cloudflare、Hetzner 和 Telegram 会使用您配置的账户或 Token；更新检查访问本 fork 的 GitHub Release。全球节点检测会把待测目标发送给检测服务，不能用它验证仅在自己局域网中可达的地址。详见 [PRIVACY.md](PRIVACY.md)。

## 构建开发

### 环境

- .NET **10.0.404 SDK** 与 **Android workload**；`global.json` 允许同一功能带的后续补丁。
- **JDK 21**、Android SDK **36** 和相应 Build Tools。
- 跑共享测试另需 .NET **8 runtime**；静态检查需要 Python 3 与 PyYAML。
- Linux 构建使用 UTF-8 区域设置，例如 `LANG=C.UTF-8`、`LC_ALL=C.UTF-8`。

```bash
git clone https://github.com/cjl88615/Echoes.git
cd Echoes

dotnet workload install android
dotnet build Echoes.Android/Echoes.Android.csproj \
  -c Release -f net10.0-android -r android-arm64 \
  -p:AndroidPackageFormats=apk \
  -p:AndroidBuildApplicationPackage=true \
  -p:EmbedAssembliesIntoApk=true
```

ARM64 + ARMv7 由项目的 `RuntimeIdentifiers` 配置，最终产物的 ABI 由构建检查确认；不要仅凭命令中的 `-r` 推断包内架构。构建所得未签名包需要发行签名后才能分发安装。

### 验证入口

```bash
dotnet build Echoes.Tests/Echoes.Tests.csproj -c Release
dotnet Echoes.Tests/bin/Release/net8.0/Echoes.Tests.dll
python3 scripts/test_localization.py
python3 Echoes.Android/tools/verify_platform.py
python3 tools/IT.UiChecks/run.py
python3 -m unittest discover -s scripts/tests -v
```

已有测试保留各自的断言和平台条件。局域网主动测试仅在显式设置 `ECHOES_TESTS_LAN=1` 时运行；Linux 抓包测试可能需要相应权限。不要为追求全部绿色而改写跳过条件。共享控件测试和截图不替代 Android 设备测试。

### 代码结构

| 路径 | 职责 |
| --- | --- |
| `Echoes.Android/` | 唯一应用入口、Android 清单、生命周期、后台服务和原生图标 |
| `Views/`、`ViewModels/` | Avalonia 界面与工具状态；Android 使用 `MobileShellView` |
| `Helpers/` | 网络协议、任务调度、存储、加密、本地化与平台适配 |
| `Assets/Localization/` | 中英界面资源和离线法律声明 |
| `Echoes.csproj`、`Echoes.Tests/` | 共享测试库与回归测试，前者不是桌面应用 |
| `tools/IT.UiChecks/` | 真实控件、语言切换及持久化检查 |
| `scripts/` | 本地化检查、APK 产物检查与签名工具 |
| `.github/workflows/` | 共享测试、Android 构建和产物上传 |
| `global.json`、`Directory.Packages.props` | 固定 SDK 选择策略，集中管理 NuGet 依赖版本 |
| `docs/` | 使用、开发文档和界面图片 |

[详细开发 / 签名指南 →](docs/DEVELOPMENT.md) · [项目交接与本轮验证记录 →](HANDOVER.md)

## 常见问题

| 现象 | 先检查什么 |
| --- | --- |
| APK 无法安装 | 是否下载了 `-unsigned.apk`；Android 是否 ≥ 6.0；设备 ABI 是否匹配；现有安装的签名是否一致 |
| Ping 无响应，但网站能打开 | 目标可能屏蔽 ICMP。改用 TCP 模式测试实际服务端口 |
| 监控显示离线，但 TCP 可连 | 检查是否同时启用了目标不支持的 Ping / HTTP 检查；全部适用检查通过才算在线 |
| 锁屏后监控中断 | 检查通知、系统电池优化和厂商后台限制；先在前台验证，再在手机上测试锁屏行为 |
| 文件共享的链接打不开 | 是否使用了手机的局域网地址，是否同网且互通，是否存在访客网络 / AP 隔离；`127.0.0.1` 只能本机访问 |
| 共享页面提示证书警告 | 默认使用手机本机生成的证书。核对地址与设备，只在确认是自己开启的共享页面时继续 |
| 更新检查提示暂无版本 | 仓库可能还没有正式 Release；Actions 产物不会自动成为 Release |
| 有些结果仍是英文 | 界面支持中英切换；协议响应、系统错误、用户输入以及部分高级动态诊断保留原文 |
| 网络信息显示 `—` | Android 没有向普通应用提供该字段，不能据此认定网络故障 |
| 备份恢复后某些功能未自动开启 | 导入会关闭代理、跳过 TLS 验证、自动启动及告警等设置；检查配置后自行启用 |

更多排查步骤见[完整指南](docs/USER_GUIDE.md#常见问题与排查)。提交问题时附上版本、Android 版本、复现步骤和“关于 → 复制信息”，并自行删去日志中的地址、Token、Cookie 等敏感内容。仓库维护者需要先在 GitHub Settings 中启用 Issues，才能使用应用内“报告问题”入口。

## 许可与致谢

IT 衍生自 [SinaXhpm/Echoes](https://github.com/SinaXhpm/Echoes)，感谢上游作者与贡献者的网络工具实现。本项目继续使用 **MIT 许可证**，原始版权声明完整保留于 [LICENSE](LICENSE)。依赖的归属与许可见 [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md)，应用“关于 → 开源许可”可离线查看。

修改应用名称和平台范围不会改变上游版权或第三方许可。
