# IT Android 开发与发行

[返回 README](../README.md) · [使用指南](USER_GUIDE.md) · [历史交接记录](../HANDOVER.md)

本仓库只维护 Android 产品。共享库、Linux 上执行的网络测试和 headless UI 工具是验证设施，不能作为其他平台的发行入口。内部程序集仍为 `Echoes`，这样已有 `avares://Echoes/...` 资源地址及持久化格式可以继续使用。

## 工程关系

```mermaid
flowchart TD
    A["Android Application / MainActivity"] --> B["App + MobileShellView"]
    B --> C["工具 Views / ViewModels"]
    C --> D["网络与存储 Helpers"]
    C --> E["BackgroundGuard"]
    E --> F["Android 前台服务与唤醒锁"]
    T["共享测试库"] --> C
    T --> D
    U["回归测试 / UI 检查"] --> T
```

| 文件 / 目录 | 维护要点 |
| --- | --- |
| `Echoes.Android/Echoes.Android.csproj` | Android 应用、SDK、包名、版本、ABI、共享源码和资源引用 |
| `Echoes.csproj` | `net8.0` 测试共享库，`IsPackable=false`、`IsPublishable=false` |
| `Echoes.sln` | Android 与共享测试工程的解决方案；打开它需要 Android workload |
| `global.json` | SDK 10.0.404，`rollForward=latestPatch`，不选择预览版 |
| `Directory.Packages.props` | NuGet 版本的统一来源；修改前检查 Android 与测试工程兼容性 |
| `Views/MobileShellView.axaml*` | 手机抽屉、返回操作、键盘空间与主题 |
| `Views/ToolViews.cs` | 按需创建工具页面，避免启动时构造全部工具 |
| `Helpers/LocalizationService.cs` | 中英资源加载和即时切换 |
| `Assets/Localization/ui.json` | 双语键；不要把服务器响应和用户数据当 UI 文案翻译 |
| `Echoes.Android/KeepAliveService.cs` | 前台通知、任务停止与唤醒锁释放 |
| `Echoes.Android/BootReceiver.cs` | 用户主动开启后的开机监控恢复 |
| `.github/workflows/` | 自动验证、Android 构建、可选发行签名及产物上传 |

新增工具或调整布局时，应同时检查手机导航、延迟加载、语言资源及窄屏表现。修改后台逻辑时，应检查任务重叠、立即取消、异常路径和停止后的资源释放。

## 准备构建环境

### 必需组件

| 组件 | 当前要求 |
| --- | --- |
| .NET SDK | 10.0.404，用于 `net10.0-android`；`global.json` 允许同功能带的后续补丁 |
| Android workload | `dotnet workload install android` |
| Java | JDK 21 |
| Android SDK | API 36、对应 Build Tools 与 platform-tools |
| 共享测试运行时 | .NET 8；CI 还使用 .NET 10 复跑 |
| 静态检查 | Python 3；`verify_platform.py` 另需 PyYAML |

可以在 Linux、Windows 或 macOS 主机上准备 Android 开发环境；这些是开发主机，不是本项目的产品目标。

安装 Android SDK 后设置 `ANDROID_HOME`，并让 `JAVA_HOME` 指向 JDK 21。例如 Bash 环境：

```bash
export ANDROID_HOME="$HOME/Android/Sdk"
export JAVA_HOME="/path/to/jdk-21"
export PATH="$JAVA_HOME/bin:$ANDROID_HOME/platform-tools:$PATH"
export LANG=C.UTF-8
export LC_ALL=C.UTF-8

dotnet --info
java -version
dotnet workload install android
```

请将示例路径替换成实际位置。不要为了构建覆盖系统已有的 `HOME` 或其他基础环境变量。

Android SDK 可通过 Android Studio 的 SDK Manager 安装；命令行工具的配置与许可说明见 [Android 官方 sdkmanager 文档](https://developer.android.com/tools/sdkmanager)。.NET Android 环境说明见 [dotnet/android](https://github.com/dotnet/android)。

### 获取源码

```bash
git clone https://github.com/cjl88615/Echoes.git
cd Echoes
```

建议使用本机可执行的磁盘目录编译。若源码位于网络盘或 `noexec` 挂载点，可将中间目录通过 `BaseIntermediateOutputPath` 指向本机独立缓存；不同项目和配置应分开目录，避免相互覆盖。

Linux 上包含中文的路径需要 UTF-8 区域设置，否则 Java / D8 可能遇到路径编码异常。修改区域设置后重新验证实际打包结果，不能仅根据环境命令成功就认为构建已修复。

## 本地构建

### Release APK

```bash
dotnet build Echoes.Android/Echoes.Android.csproj \
  -c Release -f net10.0-android -r android-arm64 \
  -p:AndroidPackageFormats=apk \
  -p:AndroidBuildApplicationPackage=true \
  -p:EmbedAssembliesIntoApk=true
```

默认未签名包路径：

```text
Echoes.Android/bin/Release/net10.0-android/android-arm64/com.cjl88615.it.apk
```

收集并验证未签名产物：

```bash
python3 scripts/android_artifacts.py \
  --input Echoes.Android/bin/Release/net10.0-android/android-arm64/com.cjl88615.it.apk \
  --output artifacts --unsigned
```

脚本从项目读取版本，核对实际 APK 的包名、版本、最低 / 目标 SDK、ABI，生成 `build-info.json` 与 `SHA256SUMS`，并复制许可文件。SDK 路径来自 `ANDROID_HOME` / `ANDROID_SDK_ROOT`，也可通过 `--sdk` 指定。

以实际构建日志与产物检查结果为准。`RuntimeIdentifiers` 配置包含 `android-arm64;android-arm`，最终包必须读取 ABI 后确认；不要只根据文件夹名或 `-r android-arm64` 推断它只有一个架构。

Release 配置保留上游的启动 AOT profile。它用于选择提前编译的方法，不是这个分支实测的启动性能报告。修改 Avalonia 大版本或启动路径后，应在 Android 设备重新测量，再决定是否重新录制 profile。

### Debug 与设备调试

```bash
dotnet build Echoes.Android/Echoes.Android.csproj \
  -c Debug -f net10.0-android -r android-arm64 \
  -p:AndroidBuildApplicationPackage=true
adb devices
```

设备安装和调试请使用本机开发环境生成的调试签名包。调试签名与发行签名不同；不要用调试包覆盖已有发行安装来测试升级。当前发行 ABI 不包含 x86 / x86_64，选择模拟器时需匹配架构，或单独为调试配置相应 RID。

## 回归与界面检查

### 共享 C# 测试

```bash
dotnet build Echoes.Tests/Echoes.Tests.csproj -c Release
dotnet Echoes.Tests/bin/Release/net8.0/Echoes.Tests.dll
```

测试项目为可执行测试入口。CI 在 .NET 8 和 .NET 10 上执行，并保留原有具备权限时的 Linux 抓包测试。部分检查涉及回环服务器、DNS 或真实网络，失败时先区分代码错误与运行环境限制。

主动局域网相关测试需要明确启用：

```bash
ECHOES_TESTS_LAN=1 dotnet Echoes.Tests/bin/Release/net8.0/Echoes.Tests.dll
```

只在适合执行这些测试的网络运行。保留原始测试的断言与能力检查；不要通过删除断言或伪造结果消除失败。

### 静态约束检查

```bash
python3 -m venv .venv-checks
.venv-checks/bin/pip install pyyaml
.venv-checks/bin/python Echoes.Android/tools/verify_platform.py
python3 scripts/test_localization.py
python3 -m unittest discover -s scripts/tests -v
```

平台检查覆盖 Android 产品范围、清单、许可、工程与平台约束；本地化检查覆盖界面资源引用和中英键的一致性；`scripts/tests` 验证构建产物与签名辅助脚本的关键边界。这些检查不等于 APK 已安装，也不代替协议功能的运行测试。

Windows 主机可使用虚拟环境中对应的 `Scripts/python.exe` 与 `Scripts/pip.exe`。

### 真实 Avalonia 控件检查

```bash
python3 tools/IT.UiChecks/run.py
# 同时生成 README 的四张真实界面渲染图
python3 tools/IT.UiChecks/run.py --screenshots docs/images
```

工具在 Linux 网络命名空间隔离下使用项目实际 XAML、嵌入资源和独立配置，验证语言切换、已有输入保留、工具页面、页头、离线许可与跨进程持久化。隔离配置是测试内部数据，不应上传或提交；CI 产物排除了所有 `isolated-profile*` 目录。

README 的 UI 图为共享界面渲染，不能标注为真机截图。更新界面后应同步刷新图片，检查中文字体、裁切、文字溢出和显示状态；不要用设计稿冒充应用运行结果。

## APK 签名

### 既有发行密钥

本项目已使用独立包身份。后续覆盖升级必须延续同一发行密钥，不能每次构建重新生成一个密钥。

本地签名脚本读取以下环境变量：

| 环境变量 | 含义 |
| --- | --- |
| `ANDROID_HOME` / `ANDROID_SDK_ROOT` | 含 Build Tools 的 Android SDK 路径 |
| `IT_KEYSTORE_PATH` | 发行 keystore 文件路径 |
| `IT_KEYSTORE_PASSWORD` | keystore 与私钥密码，脚本通过环境变量交给 `apksigner` |
| `IT_KEY_ALIAS` | 密钥别名 |

在自己受保护的环境中配置这些值，不要把实际密码粘贴进 README、工单或脚本。环境准备好后运行：

```bash
python3 scripts/sign_apk.py \
  --input Echoes.Android/bin/Release/net10.0-android/android-arm64/com.cjl88615.it.apk \
  --output artifacts/IT-1.0.1.apk
```

脚本执行 zipalign、签名与签名校验，输出 APK、签名报告及 SHA-256 文件。保留 v1 签名以支持最低 API 23，并启用 v2 / v3；实际结果以报告为准。当前使用 `zipalign -P 16` 进行原生库条目的 ZIP 对齐，但这不等于所有原生 ELF 或 16 KiB 页设备已经完成兼容验收。

签名后再次收集检查，去掉 `--unsigned`：

```bash
python3 scripts/android_artifacts.py \
  --input artifacts/IT-1.0.1.apk \
  --output artifacts
```

该步骤同时核验签名与对齐，并更新最终产物元数据和哈希。Android 官方说明见 [应用签名](https://developer.android.com/studio/publish/app-signing) 与 [apksigner](https://developer.android.com/tools/apksigner)。

### GitHub Actions Secrets

在本仓库 `Settings → Secrets and variables → Actions` 配置：

| Repository Secret | 内容 |
| --- | --- |
| `IT_ANDROID_KEYSTORE` | 既有发行 keystore 的 Base64 内容 |
| `IT_ANDROID_KEYSTORE_PASSWORD` | 发行 keystore 密码 |
| `IT_ANDROID_KEY_ALIAS` | 发行密钥别名 |

不把 keystore 放进源码或构建产物，不在日志输出密码。工作流只在默认分支受信任的 push / 手动构建且签名配置完整时使用这些 Secret。三项全部没有配置时可以完成未签名构建；只配置部分时会明确失败，提示补齐。PR 和非默认分支手动构建始终不取得发行签名密钥。

## CI 和产物

主工作流为 [android.yml](../.github/workflows/android.yml)，先调用 [tests.yml](../.github/workflows/tests.yml) 完成回归，再执行 Android Release 构建。

| 触发场景 | 主要结果 |
| --- | --- |
| 默认分支推送 | 回归 + APK 构建；签名配置完整时使用既有发行身份 |
| Pull Request | 回归 + 未签名 APK，不向 PR 提供发行 Secret |
| 手动 `workflow_dispatch` | 默认分支按签名配置处理；其他分支只生成未签名包 |

`IT-Android-APK` 产物保存 APK、许可文件、构建信息与哈希。应同时检查构建信息中的包名、显示版本、version code、最低 / 目标 SDK、ABI 和签名状态。

- **有签名：** `IT-<版本>.apk`。
- **未签名：** `IT-<版本>-unsigned.apk`，附明确说明，不能当可安装发行包分发。
- **`build-info.json`：** 构建出的包元数据。
- **`SHA256SUMS`：** 用于文件完整性核对，不单独证明来源可信。

工作流不会自动创建公开 Release。发布前，应确认发行身份、版本号、实际设备测试结果及更新说明；公开 Release 的 APK 应来自确认过的提交和构建。

## 版本与兼容性

当前维护版本为 **1.0.1**，Android version code 为 **2**，包名保持 `com.cjl88615.it`。

版本主配置位于 `Echoes.Android/Echoes.Android.csproj` 的 `ApplicationDisplayVersion` / `ApplicationVersion`，需要同步 `Properties/AndroidManifest.xml` 的 `versionName` / `versionCode` 及共享 `Echoes.csproj` 的 `Version`；平台静态检查会验证这几处配置一致，产物脚本再核对实际 APK 与项目声明。

每次可安装升级都要增加 version code，并同步显示版本及相应文档。不要因内部程序集名仍叫 `Echoes` 就重命名资源地址或改变备份格式；也不要把共享库误改回可发布的桌面应用。

保留原 MIT [LICENSE](../LICENSE) 的版权与文本，第三方声明随应用离线资源和产物一起交付。对外宣传、应用名称和独立更新链接可以改变，法律归属不能删除。

## 设备验收建议

在准备公开分发时，按本次改动范围完成实际设备检查并记录结果：

| 场景 | 要观察的行为 |
| --- | --- |
| 首次启动与窄屏 | 默认中文、页头、菜单、图标和中文字体可读 |
| 语言切换与重启 | 中文 / English 即时变化，输入保留，重新打开仍是保存的语言 |
| 键盘与返回 | 输入框不被键盘遮挡，返回先关闭最上层浮层 |
| Ping / TCP | 正常目标与不通目标有明确结果，可停止 |
| 重叠后台任务 | 停止其中一项后其他任务继续，全部结束后释放前台服务与唤醒锁 |
| 监控自动启动 | 已开启 / 未开启、无目标、断网等待、取消等路径正确 |
| Android 6–10 | 系统栏图标在当前主题下清楚可见，安装签名兼容 |
| 文件共享与系统选择器 | 选择、发送、接收、保存及停止共享正常 |
| 发行覆盖升级 | 旧版配置保留、签名相同、version code 提升 |

只有实际执行过的项目才记录为通过。构建成功、静态检查、共享 UI 检查和真机行为是不同证据，交接时应分别列明。
