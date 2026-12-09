from pithos_mcp import _provision_succeeded


def test_success_line():
    assert _provision_succeeded(["[*] Cloning x", "[OK] x should be on the tailnet.", "", "[OK] All done."])


def test_onboot_warning_is_not_failure():
    lines = ["[*] Cloning x", "[!] onboot DISABLED - this container will NOT start when the host starts",
             "[OK] x should be on the tailnet.", "[OK] All done."]
    assert _provision_succeeded(lines)


def test_clone_failure():
    assert not _provision_succeeded(["[*] Cloning x", "ERROR: storage missing", "[!] Clone failed (exit 1)"])


def test_validation_failure():
    assert not _provision_succeeded(["[!] Invalid hostname."])
