# xprinter-tools

```text
xprinter [全局选项] <命令> ...
```

- 命令全局统一；型号用 **`--model`**，省略则 **USB 自动识别**
- 型号以插件形式注册，向 `status` 贡献字段

`104.0 mm` 是 T461 **打印头最大打印宽度**（规格书），不是传感器读到的纸宽。

```bash
xprinter status
xprinter status -q              # 有可用型号则退出码 0，否则 1
xprinter list                   # 列出 USB 设备（TAB 分隔）
xprinter media -h
xprinter media width
xprinter print --test --width 104
```
