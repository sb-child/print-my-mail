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
