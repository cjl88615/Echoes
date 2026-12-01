# IT · 安卓网络工具箱

IT 是仅面向 Android 的开源网络诊断工具，提供 **简体中文 / English** 可选界面，首次启动默认中文。

## 使用

1. 安装本项目构建的 `IT-1.0.0.apk`。系统要求 Android 6.0（API 23）及以上；当前通用安装包包含 ARM64（arm64-v8a）和 ARMv7（armeabi-v7a），不包含 x86 模拟器架构。
2. 点击左上角菜单选择工具。在“关于”中点击 **简体中文** 或 **English**，立即切换并保存选择。
3. 测试普通连通性时选择 Ping；需要检查具体服务时选择 TCP 模式并填写端口。目标被禁 Ping 时，TCP 端口仍可能正常。

这是独立包 `com.cjl88615.it`，不会覆盖上游应用。后续升级必须使用相同包名、相同发行签名及更高的 version code。

## 功能

- Ping / TCP Ping、延迟曲线、路由追踪与 MTR。
- DNS、IP 信息、TLS 证书、HTTP 请求、端口扫描及网络诊断。
- SSH / SFTP、TCP / UDP / WebSocket 测试。
- 服务监控、通知、文件共享、代理、历史与加密备份。
- 保留 Android 支持的原有工具；移除 Windows、macOS、Linux 和 iOS 产品入口及其发布工作流。

中文覆盖导航、按钮、静态说明、提示及 Ping 的关键状态。协议名、服务器返回内容、原始系统错误和用户输入不作翻译；少量高级工具的动态诊断信息仍可能为英文。

## 构建

需要 .NET 10 SDK、Android workload、JDK 21 和 Android SDK 36。

```sh
dotnet workload install android
dotnet build Echoes.Android/Echoes.Android.csproj -c Release -f net10.0-android -r android-arm64 -p:AndroidPackageFormats=apk -p:AndroidBuildApplicationPackage=true -p:EmbedAssembliesIntoApk=true
```

Linux 下包含中文的项目路径必须使用 UTF-8 区域设置（例如 `LANG=C.UTF-8 LC_ALL=C.UTF-8`），否则 Java/D8 可能报 `InvalidPathException`。使用网络盘开发时，应把 `BaseIntermediateOutputPath` 指到本机可执行的构建缓存目录，源码与最终 APK 保留在工作区。这里的 `-r android-arm64` 还用于避免宿主 Linux 被误选为 Android Mono 运行时；项目保留 ARM64 / ARM 配置。

本仓库的 GitHub Actions 自动执行回归测试和 Android Release 构建。可信分支推送或手动构建可以使用仓库加密的发行签名；外部 PR 不提供签名秘密，只构建未签名包。Actions 构建产物不是自动公开发布的 Release。

## 验证

```sh
dotnet build Echoes.Tests/Echoes.Tests.csproj -c Release
dotnet Echoes.Tests/bin/Release/net8.0/Echoes.Tests.dll
python3 scripts/test_localization.py
python3 Echoes.Android/tools/verify_platform.py
python3 tools/IT.UiChecks/run.py
```

既有测试保留原目的与判据；局域网扫描类测试仅在显式设置 `ECHOES_TESTS_LAN=1` 时运行。UI 验证使用真实 Avalonia 控件、嵌入资源和隔离配置，检查语言切换、输入保留、菜单及跨进程持久化，**不等同于 Android 真机、字体和触摸验收**。准确结果与已知边界见 [HANDOVER.md](HANDOVER.md)。

## 隐私与安全

诊断会向您选择的目标或相关查询服务发请求。局域网扫描仅用于您有权限管理的网络。不要把含账号、Token 或敏感目标的日志公开上传。

详见 [隐私说明](PRIVACY.md)。签名密钥、密码和个人配置不进入源码仓库。

## 开源许可

IT 是在 MIT 授权的 Echoes 代码基础上定制的 Android 衍生版本。原始版权及许可完整保留于 [LICENSE](LICENSE)，应用“关于 → 开源许可”可离线查看。依赖归属见 [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md)。软件改名不改变原有版权和依赖许可。
