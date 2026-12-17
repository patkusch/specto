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


def test_a_recording_that_is_missing_or_unreadable_is_a_plain_message(capsys, tmp_path):
    empty = tmp_path / "shots"
    empty.mkdir()
    not_video = tmp_path / "notes.mp4"
    not_video.write_text("not a video")
    for source, said in ((tmp_path / "missing.mp4", "does not exist"), (empty, "no screenshots"), (not_video, "could not read")):
        code, _, err = run(capsys, ["run", str(source), "--fake", "--out", str(tmp_path / "out")])
        assert code == 2, source
        assert said in err
        assert "Traceback" not in err


def test_score_with_a_missing_or_wrong_answer_key_is_a_plain_message(capsys, tmp_path):
    import shutil
    from pathlib import Path
    shutil.copy(Path(__file__).resolve().parent.parent / "examples" / "onboarding" / "reference" / "analysis.json", tmp_path)
    wrong = tmp_path / "wrong.json"
    wrong.write_text('{"title": "x"}')
    for key, said in ((tmp_path / "missing.json", "could not read the answer key"), (wrong, "unknown categories")):
        code, _, err = run(capsys, ["score", str(tmp_path), str(key)])
        assert code == 2
        assert said in err
        assert "Traceback" not in err


def test_score_refuses_a_min_that_no_recall_can_reach(capsys, tmp_path):
    code, _, err = run(capsys, ["score", str(tmp_path), str(tmp_path / "k.json"), "--min", "2"])
    assert code == 2
    assert "--min is a share between 0 and 1" in err


def test_merge_refuses_the_same_run_twice_and_its_own_output_folder(capsys, tmp_path):
    a = tmp_path / "a"
    a.mkdir()
    code, _, err = run(capsys, ["merge", str(a), str(tmp_path / "." / "a"), "--out", str(tmp_path / "m")])
    assert code == 2
    assert "is listed twice" in err
    code, _, err = run(capsys, ["merge", str(a), "--out", str(a)])
    assert code == 2
    assert "is also a source" in err
    assert "Traceback" not in err


def test_live_replay_from_a_missing_folder_or_with_no_wait_is_refused(capsys, tmp_path):
    code, _, err = run(capsys, ["live", "--replay", str(tmp_path / "missing"), "--out", str(tmp_path / "o"), "--fake"])
    assert code == 2
    assert "is not a folder" in err
    for flag in ("--every", "--interval", "--audio-chunk"):
        code, _, err = run(capsys, ["live", "--replay", str(tmp_path), "--out", str(tmp_path / "o"), "--fake", flag, "0"])
        assert code == 2, flag
        assert f"specto: {flag} must be more than 0 seconds" in err
