import pytest

from specto.cli import main


def run(capsys, argv):
    try:
        code = main(argv)
    except SystemExit as e:
        code = e.code
    out = capsys.readouterr()
    return code, out.out, out.err


def test_help_exits_cleanly_and_names_the_tool(capsys):
    code, out, _ = run(capsys, ["--help"])
    assert code == 0
    assert "specto" in out


def test_an_option_before_a_command_is_refused_and_nothing_runs(capsys):
    code, out, err = run(capsys, ["--nope"])
    assert code == 2
    assert out == ""
    assert "error" in err.lower()


def test_no_command_is_refused_with_a_usage_message(capsys):
    code, _, err = run(capsys, [])
    assert code == 2
    assert "usage" in err.lower()


def test_an_unknown_command_is_refused(capsys):
    code, _, err = run(capsys, ["bogus"])
    assert code == 2
    assert "bogus" in err


@pytest.mark.parametrize("command", ["export", "load", "answers", "redact", "restore", "status", "requests", "resolve"])
def test_a_missing_output_folder_is_a_plain_message(capsys, tmp_path, command):
    missing = tmp_path / "no-such-run"
    code, out, err = run(capsys, [command, str(missing)])
    assert code == 2
    assert f"specto: {missing} is not a folder" in err
    assert "Traceback" not in err


@pytest.mark.parametrize("flag,value", [("--frames-per-call", "0"), ("--max-frames", "0"), ("--sample-fps", "0"), ("--hash-distance", "-1")])
def test_a_number_below_its_minimum_is_refused_before_anything_runs(capsys, tmp_path, flag, value):
    code, out, err = run(capsys, ["run", str(tmp_path / "missing.mp4"), "--fake", flag, value])
    assert code == 2
    assert f"specto: {flag} must be at least" in err


def test_requests_refuses_zero_frames_per_call(capsys, tmp_path):
    code, _, err = run(capsys, ["requests", str(tmp_path), "--frames-per-call", "0"])
    assert code == 2
    assert "specto: --frames-per-call must be at least 1" in err
