# Band Transcribe · 乐队扒谱

把一份录音整理成乐队排练用谱的 Codex Skill。

每位乐手都能在自己的谱上看到 **和弦与级数、领唱简谱、歌词和演奏声部**。排练时可以直接报小节号，跟着录音时间找到同一处。

## 安装

把下面这句话发给 Codex。

> 请用 skill-installer 安装 https://github.com/SII-HeroZhang/band-transcribe/tree/main/skills/band-transcribe

安装后重启 Codex，上传录音即可使用。

```text
$band-transcribe 按我们乐队的编制扒这首歌，尽量还原原录音。
```

## 排练包

| 文件 | 用途 |
| --- | --- |
| Guitar Pro 总谱 | 编辑声部，核对速度、分唱和段落 |
| 独立 PDF 分谱 ZIP | 每人一份，另附合唱对照谱 |
| PDF 合订本 | 从目录和书签跳到指定声部 |
| 和弦与简谱速查 | 快速跟唱、记和弦、找入口 |

默认编制为两把电吉他、一把木吉他、贝斯、两个键盘、架子鼓和两男一女三位主唱。可以直接指定自己的乐队，也可以只修一轨。

> 只校对第二段主歌的贝斯。保留其他声部，标出听不清的地方。

> 用已有总谱做三份带词人声谱，叠唱分行，再给一份合唱对照。

## 工作方式

先校准时间和拍号，再分层听写，最后回读总谱并检查打印效果。混音中难以辨认的声部会标注不确定性。三个本地脚本分别辅助分析音频、转换与检查 GP、合订 PDF。听辨和排版本身由 Codex 按工作流程完成。

[查看技能](skills/band-transcribe/SKILL.md) · [分谱版式](skills/band-transcribe/references/parts.md) · [工具与依赖](skills/band-transcribe/references/tools.md)
