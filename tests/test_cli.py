import subprocess
import sys
from pathlib import Path

import pytest

from testcase_generator import __version__
from testcase_generator.cli import main

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "examples" / "spec_sample.md"
EXPECTED = ROOT / "tests" / "fixtures" / "spec_sample_expected.md"

# 書式違反を含む仕様メモ（AC-012）。行番号は1始まり。
#  5: 解釈できない制約語、6: 全角コロンなし、8: 未知の節、「## 処理ルール」の欠落
VIOLATION_SPEC = """\
# 仕様メモ：会員登録

## 入力項目と制約
- 名前：必須、最大20文字
- メールアドレス：必須、メール形式、最大100文字s
- 住所 必須

## 備考
- この節は読まない

## 例外・エラー
- 名前未入力 → 「名前を入力してください」
"""


def write_violation_spec(tmp_path: Path) -> Path:
    path = tmp_path / "spec.md"
    path.write_text(VIOLATION_SPEC, encoding="utf-8")
    return path


def test_golden_sample_matches_expected_file(capsys):
    assert main([str(SAMPLE)]) == 0
    captured = capsys.readouterr()
    assert captured.out == EXPECTED.read_text(encoding="utf-8")
    assert captured.err == ""


def test_golden_sample_via_module_execution():
    completed = subprocess.run(
        [sys.executable, "-m", "testcase_generator", str(SAMPLE)],
        capture_output=True,
        check=False,
        cwd=ROOT,
    )
    assert completed.returncode == 0
    assert completed.stdout == EXPECTED.read_bytes()
    assert completed.stderr == b""


@pytest.mark.parametrize("use_violation", [False, True])
def test_output_is_deterministic(capsys, tmp_path, use_violation):
    path = write_violation_spec(tmp_path) if use_violation else SAMPLE
    outputs = []
    for _ in range(3):
        assert main([str(path)]) == 0
        outputs.append(capsys.readouterr().out)
    assert outputs[0] == outputs[1] == outputs[2]


def test_lenient_on_format_violations(capsys, tmp_path):
    assert main([str(write_violation_spec(tmp_path))]) == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    issues = captured.out.split("**要確認事項**\n", 1)[1]
    assert issues == (
        "- 解釈できない制約語（5行目）：メールアドレスの「最大100文字s」\n"
        "- 書式に合わない行（6行目）：- 住所 必須\n"
        "- 解釈しない節（8行目）：## 備考\n"
        "- 見出し・節がない：## 処理ルール\n"
    )
    assert "| 名前 = 未入力 | 「名前を入力してください」が表示される |" in captured.out
    assert "メールアドレス = @ を含まない値" in captured.out
    assert "住所" not in captured.out.split("**要確認事項**")[0]


def assert_read_error(capsys, path: str) -> None:
    assert main([path]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"error: 仕様メモを読み込めません: {path}\n"
    assert "Traceback" not in captured.err


def test_missing_file_is_read_error(capsys, tmp_path):
    assert_read_error(capsys, str(tmp_path / "nothing.md"))


def test_non_utf8_file_is_read_error(capsys, tmp_path):
    path = tmp_path / "sjis.md"
    path.write_bytes("# 仕様メモ：ログイン\n".encode("shift_jis"))
    assert_read_error(capsys, str(path))


def test_directory_is_read_error(capsys, tmp_path):
    assert_read_error(capsys, str(tmp_path))


def test_no_arguments_exits_with_code_2(capsys):
    with pytest.raises(SystemExit) as exc:
        main([])
    assert exc.value.code == 2
    assert "usage:" in capsys.readouterr().err


def test_version_option(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_version_is_0_2_0(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert capsys.readouterr().out == "testcase-generator 0.2.0\n"


def test_help_mentions_review_draft(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--help"])
    assert exc.value.code == 0
    out = capsys.readouterr().out
    assert "レビュー前提の下書き" in out
    assert "spec" in out
