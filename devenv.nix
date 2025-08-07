{
  ...
}:
{
  languages = {
    python = {
      enable = true;
      uv = {
        enable = true;
        sync = {
          enable = true;
          allExtras = true;
          allGroups = true;
        };
      };
    };
  };

  enterShell = ''
    export UV_PYTHON=$(pwd)/.devenv/state/venv/bin/python
    source .devenv/state/venv/bin/activate
    uv pip install -r pyproject.toml --all-extras --quiet
  '';

}
