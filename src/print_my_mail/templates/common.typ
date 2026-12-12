// 所有模板共用的工具。
//
// 动态字段在模板里写成 "{{key}}"，渲染时整段字符串字面量会被替换。
// `temp` / `json-or` 让模板在没有渲染时也能直接 `typst compile`，
// 预览时显示调用处传入的示例值。

#let is-placeholder(x) = {
  if type(x) != str {
    return false
  }
  x.match(regex("^\\{\\{[a-z0-9_]+\\}\\}$")) != none
}

#let temp(x: "{{}}", def: "") = {
  if is-placeholder(x) { def } else { x }
}

#let json-or(x: "{{}}", def: none) = {
  if is-placeholder(x) { def } else { json(bytes(x)) }
}

#let wrap(x) = {
  x.codepoints().join(sym.zws)
}

#let status-text(s) = {
  if s == "success" { "成功" }
  else if s == "failure" { "失败" }
  else if s == "cancelled" { "已取消" }
  else if s == "skipped" { "已跳过" }
  else if s == "timed_out" { "超时" }
  else if s == "action_required" { "需要处理" }
  else if s == "neutral" { "中性" }
  else if s == "startup_failure" { "启动失败" }
  else if s == "stale" { "过期" }
  else if s == "queued" { "排队中" }
  else if s == "in_progress" { "进行中" }
  else if s == "waiting" { "等待中" }
  else if s == "requested" { "已请求" }
  else if s == "pending" { "等待中" }
  else { s }
}
