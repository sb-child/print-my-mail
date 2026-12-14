#let head_width = sys.inputs.at("head_width", default: 48.576mm)
#set page(width: head_width, height: auto, margin: (top: 1mm, bottom: 1mm, left: 0.2mm, right: 0mm))
#set text(font: "LXGW WenKai GB", size: 8pt)
#import "common.typ"

// 下面的示例值只用于直接 `typst compile` 预览，渲染时会被实际数据替换。
#let _time = common.temp(x: "{{time}}", def: "2026/01/01 00:00:00")
#let demo-items = (
  (
    repo: "owner/repo",
    id: 1,
    title: "示例通wwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwww知",
    kind: "issue",
    label: "",
    content: "示例摘要",
    workflow: none,
  ),
  (
    repo: "ssss/repsssssssssssseeeeeeeeeeeesssssso",
    id: 2,
    title: "示例通知",
    kind: "closed-issue",
    label: "",
    content: "示例2摘要示例2摘要示例2摘要示例2摘要示例2摘要示例2摘要示例2摘要示例2摘要示例2摘要示例2摘要示例2摘要示例2摘要示例2摘要示例2摘要示例2摘要示例2摘要22222222222222222222",
    workflow: none,
  ),
  (
    repo: "owner/repo",
    id: 2222222,
    title: "CI workflow run failed for main branch",
    kind: "workflow",
    label: "failure",
    content: "示例工作流摘要",
    workflow: (
      app: "GitHub Actions",
      branch: "main",
      status: "completed",
      conclusion: "failure",
      sha: "1234567890abcdef1234567890abcdef12345678",
      check_runs_url: "",
    ),
  ),
)
#let items = common.json-or(x: "{{items}}", def: demo-items)

#let workflow-detail(w) = {
  let parts = ()
  if w.branch != "" { parts.push(w.branch) }
  if w.sha != "" { parts.push(w.sha.slice(0, 7)) }
  parts.join(" · ")
}

#let t(repo: str, id: int, title: str, kind: str, label: str) = {
  let closed = kind == "closed-issue" or kind == "pr-merged" or kind == "pr-closed"
  let icon = if kind == "issue" {
    box(image("issue.svg", width: 8pt), baseline: 2pt)
  } else if kind == "closed-issue" {
    box(image("issue-closed.svg", width: 8pt), baseline: 2pt)
  } else if kind == "pr" {
    box(image("pr.svg", width: 8pt), baseline: 2pt)
  } else if kind == "pr-merged" {
    box(image("pr-merged.svg", width: 8pt), baseline: 2pt)
  } else if kind == "pr-closed" {
    box(image("pr-closed.svg", width: 8pt), baseline: 2pt)
  } else if kind == "release" {
    box(image("tag.svg", width: 8pt), baseline: 2pt)
  } else if kind == "commit" {
    box(image("commit.svg", width: 8pt), baseline: 2pt)
  } else if kind == "workflow" {
    box(image("action.svg", width: 8pt), baseline: 2pt)
  } else if kind == "notification" {
    box(image("bell-dot.svg", width: 8pt), baseline: 2pt)
  } else {
    panic("unknown kind: " + kind)
  }

  set par(leading: 0.3em)
  let txt(x) = if closed {
    strike(text(common.wrap(x), size: 6pt, weight: "bold"))
  } else {
    text(common.wrap(x), size: 6pt, weight: "bold")
  }

  let raw_right_text = if label != "" { label } else { "#" + str(id) }
  let right_text = if kind == "workflow" {
    common.status-text(raw_right_text)
  } else {
    raw_right_text
  }
  align(right)[#txt(right_text)]
  v(-14pt)
  [
    #icon #txt(repo)
    #v(-7pt)
    #txt(title)
  ]
}

#let card(
  repo: str,
  id: int,
  title: str,
  kind: str,
  label: str,
  content: str,
  workflow: none,
) = {
  let detail = if workflow != none { workflow-detail(workflow) } else { "" }
  [
    #v(-6pt)
    #box(fill: rgb("#cccccc"), width: 100%, inset: 2pt)[
      #t(repo: repo, id: id, title: title, kind: kind, label: label)
      #if detail != "" [
        #v(-4pt)
        #text(size: 5.5pt, weight: "bold")[#detail]
      ]
    ]
    #v(-4pt)
    #text(
      weight: "light",
      size: 6pt,
    )[#content]
    #v(-5pt)
    #align(center)[#line(length: 80%, stroke: (thickness: 0.6pt))]
  ]
}

// ---

= #box(image("github.svg", width: 14pt), baseline: 3pt) GitHub 通知

#v(4pt)

#for entry in items {
  card(..entry)
}

// ---

#v(-4pt)
#align(center)[
  #box(image("time.svg", width: 6pt), baseline: 1pt)
  #text(common.wrap(_time), size: 6pt, weight: "bold")
]
#v(-4pt)

#line(length: 100%, stroke: (dash: ("dot", 3pt, 3pt, 3pt), cap: "round", thickness: 0.8pt))
