"""The setup log the installer keeps a copy of its run in."""

from neutrino_hub.cli.reporter import InstallReporter


def test_the_setup_log_is_written_and_truncated(tmp_path):
    path = tmp_path / "setup.log"
    path.write_text("the run before\n")

    reporter = InstallReporter(total_step_count=1, log_path=path)
    reporter.note("this run")

    assert "the run before" not in path.read_text()
    assert "this run" in path.read_text()


def test_a_link_in_place_of_the_setup_log_is_not_followed(tmp_path):
    outside = tmp_path / "outside"
    outside.write_text("not the log\n")
    path = tmp_path / "setup.log"
    path.symlink_to(outside)

    reporter = InstallReporter(total_step_count=1, log_path=path)
    reporter.note("this run")

    assert outside.read_text() == "not the log\n"
