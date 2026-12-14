#let head_width = sys.inputs.at("head_width", default: 48.576mm)
#set page(width: head_width, height: auto, margin: (top: 1mm, bottom: 1mm, left: 0.2mm, right: 0mm))
#set text(font: "LXGW WenKai GB", size: 8pt)
#import "common.typ"

// 下面的示例值只用于直接 `typst compile` 预览，渲染时会被实际数据替换。
#let _recp = common.temp(x: "{{recp}}", def: "me@example.com")
#let _sender = common.temp(x: "{{sender}}", def: "sender@example.eeeeeeeeeeeeeeeeeeeeeeeeeecom")
#let _time = common.temp(x: "{{time}}", def: "2026/01/01 00:00:00")
#let _title = common.temp(x: "{{title}}", def: "示例邮件标题")
#let _sender_name = common.temp(x: "{{sender_name}}", def: "发件人")
#let _content = common.temp(x: "{{content}}", def: "示例正文\n第二行")

// ---

= #box(image("mail-dot.svg", width: 14pt), baseline: 3pt) 新邮件

#v(-2pt)
#box(fill: rgb("#cccccc"), width: 100%, inset: 2pt)[
  #text(_title, weight: "bold")
  #v(-5pt)
  #align(right)[
    -- #text(_sender_name, size: 7pt)
  ]
]
#v(-8pt)

#text(
  _content,
  weight: "bold",
  size: 6pt,
)

// ---

#v(-4pt)
#align(left)[
  #set text(size: 6pt, weight: "bold")
  #set par(leading: 0.3em)
  #table(
    columns: 2,
    inset: 2pt,
    stroke: (thickness: 0pt),
    [收件], [#text(common.wrap(_recp))],
    [发件], [#text(common.wrap(_sender))],
  )
]
#v(-8pt)
#align(center)[
  #box(image("time.svg", width: 6pt), baseline: 1pt)
  #text(common.wrap(_time), size: 6pt, weight: "bold")
]
#v(-4pt)

#line(length: 100%, stroke: (dash: ("dot", 3pt, 3pt, 3pt), cap: "round", thickness: 0.8pt))
