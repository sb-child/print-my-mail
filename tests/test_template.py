from __future__ import annotations

import io
import shutil
import subprocess
import tarfile
from datetime import datetime
from importlib import resources
from pathlib import Path

import pytest

from print_my_mail import (
    GitHubItem,
    GitHubNotification,
    GitHubWorkflow,
    make_github_tar,
    make_mail_tar,
)


def _main_typ(tar: bytes) -> str:
    with tarfile.open(fileobj=io.BytesIO(tar)) as archive:
        return archive.extractfile("main.typ").read().decode()  # type: ignore[union-attr]


def test_mail_tar_contains_assets_and_rendered_values() -> None:
    tar = make_mail_tar(
        recp="a@example.com",
        sender="b@example.com",
        t=datetime(2026, 11, 2, 12, 34, 56),
        title='标题 "quoted"',
        sender_name="发件人",
        content="正文\\内容",
    )
    with tarfile.open(fileobj=io.BytesIO(tar)) as archive:
        names = set(archive.getnames())
    assert {"main.typ", "common.typ", "mail-dot.svg"} <= names
    text = _main_typ(tar)
    assert "2026/11/02 12:34:56" in text
    assert '标题 \\"quoted\\"' in text
    assert "正文\\\\内容" in text


def test_github_tar_contains_assets_and_items() -> None:
    tar = make_github_tar(
        datetime(2026, 11, 2),
        [
            GitHubItem(
                GitHubNotification("a/b", 1, "标题", "release", label="v1.2.3"),
                content="第一条摘要",
            ),
            GitHubItem(GitHubNotification("c/d", 2, "合并", "pr-merged")),
            GitHubItem(
                GitHubNotification("e/f", 3, "CI 失败", "workflow", label="failure"),
                content="工作流摘要",
                workflow=GitHubWorkflow(
                    app="GitHub Actions",
                    branch="main",
                    status="completed",
                    conclusion="failure",
                    sha="abcdef1234567890",
                    check_runs_url="https://api.github.com/check-runs",
                ),
            ),
        ],
    )
    with tarfile.open(fileobj=io.BytesIO(tar)) as archive:
        names = set(archive.getnames())
    assert {
        "main.typ",
        "common.typ",
        "github.svg",
        "issue.svg",
        "pr-merged.svg",
        "action.svg",
    } <= names
    text = _main_typ(tar)
    assert "#for entry in items" in text
    assert "a/b" in text
    assert "第一条摘要" in text
    assert "v1.2.3" in text
    assert "pr-merged" in text
    assert "workflow" in text
    assert "conclusion" in text
    assert "abcdef1234567890" in text


def test_github_tar_rejects_unknown_kind() -> None:
    with pytest.raises(ValueError):
        make_github_tar(
            datetime.now(),
            [GitHubNotification("a/b", 1, "标题", "unknown")],  # type: ignore[arg-type]
        )


@pytest.mark.skipif(shutil.which("typst") is None, reason="未安装 typst")
def test_source_templates_compile(tmp_path: Path) -> None:
    template_dir = resources.files("print_my_mail.templates")
    for name in ("mail.typ", "github.typ"):
        result = subprocess.run(
            [
                "typst",
                "compile",
                str(template_dir / name),
                str(tmp_path / f"{name}.pdf"),
            ],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stderr


@pytest.mark.skipif(shutil.which("typst") is None, reason="未安装 typst")
def test_rendered_templates_compile(tmp_path: Path) -> None:
    tars = {
        "mail": make_mail_tar(
            recp="a@example.com",
            sender="b@example.com",
            t=datetime(2026, 11, 2, 12, 34, 56),
            title="标题",
            sender_name="发件人",
            content="正文\n第二行",
        ),
        "github": make_github_tar(
            datetime(2026, 11, 2),
            [
                GitHubItem(
                    GitHubNotification("a/b", 1, "标题", "issue"),
                    content="摘要",
                ),
                GitHubItem(GitHubNotification("c/d", 2, "合并", "pr-merged")),
                GitHubItem(
                    GitHubNotification("e/f", 3, "CI 失败", "workflow"),
                    workflow=GitHubWorkflow(
                        app="GitHub Actions",
                        branch="main",
                        status="completed",
                        conclusion="failure",
                        sha="abcdef1234567890",
                    ),
                ),
            ],
        ),
    }

    for name, tar in tars.items():
        directory = tmp_path / name
        directory.mkdir()
        with tarfile.open(fileobj=io.BytesIO(tar)) as archive:
            archive.extractall(directory, filter="data")
        result = subprocess.run(
            [
                "typst",
                "compile",
                str(directory / "main.typ"),
                str(directory / "out.pdf"),
            ],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stderr
