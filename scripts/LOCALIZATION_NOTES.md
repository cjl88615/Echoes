# IT 中英界面集成说明

## 已实现

- “关于 → 语言 / Language → 简体中文 / English”。首次默认中文；`app.language` 经原 ProfileService 保存并同步 Flush，启动创建视图前恢复。
- 29 个共享 XAML 的显式 DynamicResource 保持原界面和 ViewModel；切换不重建工具、清空输入或取消任务。
- 手机菜单、页头、按钮、静态帮助和 Ping / TCP Ping 关键状态均使用选定语言。首次 Ping 页头空值已修复；历史日志、原始响应、协议和用户数据不全局翻译。
- 日常手机 UI 使用 IT；命名空间、资源程序集和内部数据格式保留 Echoes。原 MIT 与第三方声明可离线展开。
- 源码、问题、隐私及更新链接使用 `cjl88615/Echoes`；更新结果须满足该 fork 的 HTTPS GitHub releases 路径校验。

## 当前覆盖与真实验证

- 1707 个键、2410 处 XAML 引用；2254 处引用有不同于英文的中文值，156 处为保留的技术名称、单位、示例和符号。二轮补译 646 条为增量，并非中文总数。
- `scripts/localization-coverage.json` 由静态检查生成，包含逐项清单；`translation-audit.json` 保留补译审计。静态提取不是每个动态运行分支的完整遍历。
- `python3 scripts/test_localization.py` 验证 XML、键解析、双语非空、数字占位符、原 MIT 字节、22 个导航标签、lazy-host 数量、启动/持久化及 fork 更新边界。
- 真正 Avalonia 控件检查为 `tools/IT.UiChecks/run.py`：124 PASS / 0 FAIL，三个独立进程，覆盖首次默认、切换输入保持和中英重启恢复，以及离线许可。
- 原 734 项 C# 回归零失败，按既有规则跳过 2 项局域网扫描；没有删断言或增设 skip。

## 仍有边界

部分高级工具的动态诊断/验证状态、custom-drawn 控件及原始系统错误可能仍为英文。未有 Android 真机或模拟器运行记录，不能把共享控件 headless 通过当成中文字体、触摸、窄屏、IME 或安卓后台验收。

Android 工程已链接共享 Helpers/ViewModels/Assets，资源程序集仍为 Echoes；Linux 中文路径构建要使用 UTF-8 区域设置，网络盘中间 obj 应放可执行缓存。APK 构建、签名、远端提交/CI、恢复方式的最新记录统一见根 `HANDOVER.md`；旧工作段状态不再作为当前交付结论。

## 复验与恢复

```sh
python3 scripts/test_localization.py
python3 scripts/test_localization.py --write-evidence
python3 tools/IT.UiChecks/run.py
```

只在明确需要刷新证据时使用 `--write-evidence`。隔离 UI 配置不提交、不随 CI 证据上传。回退应对 IT 定制提交执行 `git revert` 并复跑检查，不重写共享历史；手机应用数据不由源码回退恢复。
