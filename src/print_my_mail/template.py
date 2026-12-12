"""Typst 模板渲染和 tar 打包。

- 模板从包内 `templates/` 读取，安装后也能使用；
- 邮件和 GitHub 的时间统一按 UTC+8 输出；
- 模板里的动态字段写成 `"{{key}}"`，必须独占一个 Typst 字符串字面量；
- `templates/common.typ` 放公共函数，`mail.typ` / `github.typ` 是入口模板；
- 入口模板带示例默认值，可以直接 `typst compile` 预览；
- GitHub 通知列表以 JSON 注入，布局全部在 `github.typ` 里编辑。

模板目录::

    templates/
      common.typ      # 公共函数
      mail.typ        # 邮件入口
      github.typ      # GitHub 通知入口
      *.svg

直接预览模板::

    typst compile src/print_my_mail/templates/mail.typ /tmp/mail.pdf
    typst compile src/print_my_mail/templates/github.typ /tmp/github.pdf

生成 tar 包::

    from print_my_mail import (
        GitHubItem,
        GitHubNotification,
        make_github_tar,
        make_mail_tar,
    )
    from print_my_mail.timeutil import now

    mail_tar = make_mail_tar(
        recp="me@example.com",
        sender="sender@example.com",
        t=now(),
        title="邮件标题",
        sender_name="发件人",
        content="正文",
    )
    github_tar = make_github_tar(
        now(),
        [GitHubItem(GitHubNotification("owner/repo", 1, "标题", "issue"))],
    )

`GitHubItem` 的上下文字段：`reason`、`updated_at`、`url`、
`latest_comment_url`、`body`、`latest_comment_body`、`comments`、`content`、
`workflow`。
`comments` 是完整的评论列表（作者 + 正文），通常由 GitHub 抓取后交给
`PostProcessor` 作为上下文；`content` 默认空，通常由 `PostProcessor`
填写后打印在通知下面。
"""

from __future__ import annotations

import io
import json
import re
import tarfile
from dataclasses import dataclass
from datetime import datetime
from importlib import resources
from importlib.resources.abc import Traversable
from typing import Iterable, Literal

from .timeutil import to_utc8

_TEMPLATE_NAME = "main.typ"
_TEMPLATE_SOURCES = {"mail": "mail.typ", "github": "github.typ"}
_PLACEHOLDER_RE = re.compile(r'"\{\{(\w+)\}\}"')

GitHubKind = Literal[
    "issue",
    "closed-issue",
    "pr",
    "pr-merged",
    "pr-closed",
    "release",
    "commit",
    "workflow",
    "notification",
]
_GITHUB_KINDS: tuple[GitHubKind, ...] = (
    "issue",
    "closed-issue",
    "pr",
    "pr-merged",
    "pr-closed",
    "release",
    "commit",
    "workflow",
    "notification",
)


@dataclass(frozen=True)
class GitHubNotification:
    """
    一条 GitHub 通知。

    `kind` 取值:
    - `issue`: 打开的 issue
    - `closed-issue`: 已关闭的 issue
    - `pr`: 打开的 PR
    - `pr-merged`: 已合并的 PR
    - `pr-closed`: 已关闭但未合并的 PR
    - `release`: Release
    - `commit`: Commit
    - `workflow`: GitHub Actions 等工作流（CheckSuite）
    - `notification`: 其他类型的 GitHub 通知
    """

    repo: str
    id: int
    title: str
    kind: GitHubKind
    label: str = ""


@dataclass(frozen=True)
class GitHubComment:
    """一条 GitHub 评论及其作者。"""

    author: str
    body: str = ""
    created_at: str = ""


@dataclass(frozen=True)
class GitHubWorkflow:
    """一次 GitHub Actions 工作流运行（CheckSuite）的元数据。"""

    app: str = ""
    branch: str = ""
    status: str = ""
    conclusion: str = ""
    sha: str = ""
    check_runs_url: str = ""


@dataclass(frozen=True)
class GitHubItem:
    """一条 GitHub 通知及打印/后处理上下文。

    字段：

    - `notification`：仓库、编号、标题、类型；
    - `reason`：GitHub 的通知原因，比如 `mention`、`review_requested`；
    - `updated_at`：UTC+8 时间；
    - `url`：通知对应资源的 API 地址；
    - `latest_comment_url`：最新评论的 API 地址；
    - `body`：Issue / PR / Release 等资源正文；
    - `latest_comment_body`：最新评论正文；
    - `comments`：完整的评论列表，包含作者、正文和 UTC+8 时间；
    - `content`：打印在通知下面的文本，默认空，通常由后处理器填写；
    - `workflow`：工作流通知的运行信息，非 workflow 通知为 `None`。
    """

    notification: GitHubNotification
    reason: str = ""
    updated_at: str = ""
    url: str = ""
    latest_comment_url: str = ""
    body: str = ""
    latest_comment_body: str = ""
    comments: tuple[GitHubComment, ...] = ()
    content: str = ""
    workflow: GitHubWorkflow | None = None


def make_mail_tar(
    recp: str, sender: str, t: datetime, title: str, sender_name: str, content: str
) -> bytes:
    """
    通过模板 `templates/mail.typ` 制作邮件 tar 包。
    """
    rendered = _render(
        "mail",
        {
            "recp": recp,
            "sender": sender,
            "time": to_utc8(t).strftime("%Y/%m/%d %H:%M:%S"),
            "title": title,
            "sender_name": sender_name,
            "content": content,
        },
    )
    return _make_tar(rendered)


def make_github_tar(
    t: datetime,
    items: Iterable[GitHubItem | GitHubNotification],
) -> bytes:
    """
    通过模板 `templates/github.typ` 制作 GitHub 通知 tar 包。
    """
    rendered = _render(
        "github",
        {
            "time": to_utc8(t).strftime("%Y/%m/%d %H:%M:%S"),
            "items": _github_items(items),
        },
    )
    return _make_tar(rendered)


def _render(source_name: str, values: dict[str, str]) -> str:
    """严格替换入口模板里的 `"{{key}}"` 占位符。"""
    template_dir = _template_dir()
    source = _TEMPLATE_SOURCES[source_name]
    template = (template_dir / source).read_text(encoding="utf-8")

    matches = list(_PLACEHOLDER_RE.finditer(template))
    if template.count("{{") != len(matches):
        raise ValueError(
            f'模板 {source} 中存在未写成 "{{{{key}}}}" 的占位符'
        )
    for match in matches:
        key = match.group(1)
        if key not in values:
            raise ValueError(f"模板 {source} 缺少变量: {key}")

    return _PLACEHOLDER_RE.sub(
        lambda match: _typst_string(values[match.group(1)]),
        template,
    )


def _make_tar(rendered: str) -> bytes:
    """把渲染后的入口模板、`common.typ` 和图片打成 tar。"""
    template_dir = _template_dir()
    files: dict[str, bytes] = {_TEMPLATE_NAME: rendered.encode("utf-8")}
    for path in sorted(template_dir.iterdir(), key=lambda item: item.name):
        if not path.is_file():
            continue
        if path.name in _TEMPLATE_SOURCES.values() or path.name.endswith(
            (".py", ".pyc")
        ):
            continue
        files[path.name] = path.read_bytes()

    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w", format=tarfile.PAX_FORMAT) as tar:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            info.mode = 0o644
            info.mtime = 0
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            tar.addfile(info, io.BytesIO(data))

    return buffer.getvalue()


def _github_items(
    entries: Iterable[GitHubItem | GitHubNotification],
) -> str:
    """把通知列表序列化成 JSON，交给 `github.typ` 循环渲染。"""
    data = []
    for entry in entries:
        item = entry if isinstance(entry, GitHubItem) else GitHubItem(entry)
        notification = item.notification
        kind = notification.kind
        if kind not in _GITHUB_KINDS:
            raise ValueError(f"未知的 GitHub 通知类型: {kind}")
        workflow = None
        if item.workflow is not None:
            workflow = {
                "app": item.workflow.app,
                "branch": item.workflow.branch,
                "status": item.workflow.status,
                "conclusion": item.workflow.conclusion,
                "sha": item.workflow.sha,
                "check_runs_url": item.workflow.check_runs_url,
            }
        data.append(
            {
                "repo": notification.repo,
                "id": int(notification.id),
                "title": notification.title,
                "kind": kind,
                "label": notification.label,
                "content": item.content,
                "workflow": workflow,
            }
        )
    return json.dumps(data, ensure_ascii=False)


def _typst_string(text: str) -> str:
    """把文本转成带引号的 Typst 字符串字面量。"""
    return '"' + _escape_typst_string(text) + '"'


def _escape_typst_string(text: str) -> str:
    """按 Typst 字符串字面量规则转义特殊字符。"""
    out = []
    for char in text:
        if char == "\\":
            out.append("\\\\")
        elif char == '"':
            out.append('\\"')
        elif char == "\n":
            out.append("\\n")
        elif char == "\r":
            out.append("\\r")
        elif char == "\t":
            out.append("\\t")
        elif ord(char) < 0x20:
            out.append(f"\\u{{{ord(char):X}}}")
        else:
            out.append(char)
    return "".join(out)


def _template_dir() -> Traversable:
    template_dir = resources.files("print_my_mail.templates")
    for name in ("common.typ", *_TEMPLATE_SOURCES.values()):
        if not (template_dir / name).is_file():
            raise FileNotFoundError(f"找不到模板: {name}")
    return template_dir
