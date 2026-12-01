# 手机 UI 验证与文档截图

该工具引用真实共享项目和编译后的 XAML，检查手机抽屉、工具页面、语言资源与输入保持。它不是 Android 应用入口。

## 运行

在 Linux 上安装 `global.json` 指定的 .NET SDK，并执行：

```sh
python3 tools/IT.UiChecks/run.py
# 同时更新 README 的真实控件渲染图
python3 tools/IT.UiChecks/run.py --screenshots docs/images
```

`dotnet` 默认从 PATH 寻找，也可通过 `IT_DOTNET` 指定绝对路径。网络隔离始终启用：普通用户优先使用 `unshare -Urn`；允许无密码 sudo 的 CI 可使用 `sudo -n unshare -n`；root 使用 `unshare -n`。无法创建隔离环境时直接报错，不会联网运行界面检查。

## 覆盖与产物

- 三个独立进程验证中文默认值、英文重启恢复、中文重启恢复。
- 23 个工具视图及关于页的真实控件、中英资源、输入与 ViewModel 保持、初始页头和离线许可。
- `--screenshots` 使用独立空配置和 Skia 渲染器生成四张手机布局 PNG；不启动网络工具，不伪造诊断结果。
- 每轮在忽略的 `evidence/<UTC时间>/` 记录源码哈希、构建日志、各阶段结果与汇总。运行前后校验源码未变。
- 隔离配置与本地测试密钥仅属于临时证据目录；GitHub Actions 上传时排除 `isolated-profile*` 目录。

## 验证边界

初始化使用真实 `App.Initialize`，但不执行应用启动服务；更新检查保持等待状态，避免自动请求。测试数据与用户配置隔离，网络由命名空间阻断。

截图展示的是共享 Avalonia UI 的手机布局，不能替代 Android 原生字体、系统栏、触摸、IME、开机广播与后台服务的真机验收。截图中的运行平台信息如实显示渲染环境。

历史逐次输出不继续提交源码，旧记录保留在 Git 历史；当前验证结果以根目录 `HANDOVER.md` 和对应 Actions 运行记录为准。
