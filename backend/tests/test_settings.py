from tests.conftest import make_test_settings


def test_test_settings_ignore_a_developer_env_file_and_exported_keys(tmp_path, monkeypatch):
    # A developer's backend/.env (or shell) with real Langfuse keys turned tracing
    # on in tests: they sent traces and hung in langfuse_client.shutdown().
    (tmp_path / ".env").write_text(
        "LANGFUSE_PUBLIC_KEY=pk-lf-real\nLANGFUSE_SECRET_KEY=sk-lf-real\n"
        "OPENROUTER_API_KEY=sk-or-real\n"
    )
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk-lf-exported")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-lf-exported")

    settings = make_test_settings(tmp_path)

    assert settings.langfuse_public_key == ""
    assert settings.langfuse_secret_key == ""
    assert settings.openrouter_api_key == ""
